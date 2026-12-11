from contextlib import asynccontextmanager
import json
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from app.approval_queue import decide_proposal, list_proposals_for_trainer
from app.auth import get_current_user, require_trainer, verify_client_access
from app.db import ensure_seeded_db, get_connection
from app.llm import FakeLLM
from app.models import ChatRequest, ChatResponse, ProposalActionResponse
from app.router import route_client_message
from data.seed_fake_data import build_fake_dataset


@asynccontextmanager
async def lifespan(application: FastAPI):
    ensure_seeded_db(build_fake_dataset())
    yield


app = FastAPI(title="MIRA Dashfit Prototype", lifespan=lifespan)
app.state.llm = FakeLLM()

_DEMO_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>MIRA — Dashfit Prototype</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 760px; margin: 2rem auto; padding: 0 1rem; color: #111; }
    h1 { margin-bottom: 0.25rem; }
    .sub { color: #555; margin-top: 0; margin-bottom: 1.5rem; }
    .card { border: 1px solid #ddd; border-radius: 8px; padding: 1rem; margin-bottom: 1rem; }
    label { font-weight: 600; display: block; margin-bottom: 0.4rem; }
    select, input, button { font: inherit; padding: 0.5rem 0.65rem; border-radius: 6px; border: 1px solid #bbb; }
    .row { display: flex; gap: 0.5rem; }
    .row input { flex: 1; }
    button { background: #111; color: #fff; border-color: #111; cursor: pointer; }
    button.reject { background: #fff; color: #b00020; border-color: #b00020; }
    button.approve { background: #136f3a; border-color: #136f3a; }
    .badge { display: inline-block; padding: 0.15rem 0.5rem; border-radius: 999px; font-size: 0.8rem; background: #eee; margin-right: 0.4rem; }
    .flag { color: #b00020; font-weight: 600; font-size: 0.85rem; }
    .prop { border-top: 1px solid #eee; padding: 0.75rem 0; display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
    .prop:first-child { border-top: none; }
    .hidden { display: none; }
    pre { background: #f7f7f7; padding: 0.75rem; border-radius: 6px; white-space: pre-wrap; }
  </style>
</head>
<body>
  <h1>MIRA — Dashfit Prototype</h1>
  <p class="sub">Fake-data sandbox for three-tier routing and trainer approvals.</p>

  <div class="card">
    <label for="userSelect">Active Demo User</label>
    <select id="userSelect">
      <option value="tok_client_1" data-role="client">Client 1 — Jordan Lee (has logs + pending proposal)</option>
      <option value="tok_client_2" data-role="client">Client 2 — Casey Kim (no logs)</option>
      <option value="tok_trainer_1" data-role="trainer">Trainer 1 — Alex Rivera (manages Client 1 &amp; 2)</option>
      <option value="tok_trainer_2" data-role="trainer">Trainer 2 — Samira Patel (manages Client 3 &amp; 4)</option>
    </select>
  </div>

  <div class="card">
    <label for="chatInput">Message MIRA (<code>POST /chat</code>)</label>
    <div class="row">
      <input id="chatInput" type="text" placeholder="e.g. What is my workout plan? / Reduce leg volume tomorrow / My shoulder hurts" />
      <button id="sendBtn" type="button">Send</button>
    </div>
    <div id="chatResult" style="margin-top: 0.9rem;"></div>
  </div>

  <div id="trainerCard" class="card hidden">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <label style="margin:0;">Trainer Approval Queue (<code>GET /trainer/approvals</code>)</label>
      <button id="refreshBtn" type="button">Refresh</button>
    </div>
    <div id="queueList" style="margin-top: 0.75rem;"></div>
  </div>

  <script>
    const userSelect = document.getElementById("userSelect");
    const chatInput = document.getElementById("chatInput");
    const sendBtn = document.getElementById("sendBtn");
    const chatResult = document.getElementById("chatResult");
    const trainerCard = document.getElementById("trainerCard");
    const queueList = document.getElementById("queueList");
    const refreshBtn = document.getElementById("refreshBtn");

    function currentToken() {
      return userSelect.value;
    }

    function currentRole() {
      return userSelect.options[userSelect.selectedIndex].dataset.role;
    }

    function syncRoleView() {
      chatResult.innerHTML = "";
      if (currentRole() === "trainer") {
        trainerCard.classList.remove("hidden");
        loadApprovals();
      } else {
        trainerCard.classList.add("hidden");
      }
    }

    async function sendChat() {
      const message = chatInput.value.trim();
      if (!message) return;
      const res = await fetch("/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": "Bearer " + currentToken()
        },
        body: JSON.stringify({ message })
      });
      const data = await res.json();
      if (!res.ok) {
        chatResult.innerHTML = "<pre>Error " + res.status + ": " + JSON.stringify(data) + "</pre>";
        return;
      }
      const propTag = data.proposal_id ? '<span class="badge">proposal_id: ' + data.proposal_id + '</span>' : "";
      chatResult.innerHTML =
        '<div><span class="badge">Tier ' + data.tier + '</span>' + propTag + '</div>' +
        '<p style="margin:0.5rem 0 0;">' + escapeHtml(data.reply) + '</p>';
      if (currentRole() === "trainer") {
        loadApprovals();
      }
    }

    async function loadApprovals() {
      const res = await fetch("/trainer/approvals", {
        headers: { "Authorization": "Bearer " + currentToken() }
      });
      const items = await res.json();
      if (!res.ok) {
        queueList.innerHTML = "<p>Failed to load queue.</p>";
        return;
      }
      if (!items.length) {
        queueList.innerHTML = "<p>No proposals assigned to this trainer.</p>";
        return;
      }
      queueList.innerHTML = items.map(p => {
        const flagHtml = p.flag ? '<div class="flag">Flag: ' + escapeHtml(p.flag) + '</div>' : "";
        const actions = p.status === "pending"
          ? '<button class="approve" onclick="decideProposal(\\'' + p.id + '\\', \\'approve\\')">Approve</button> ' +
            '<button class="reject" onclick="decideProposal(\\'' + p.id + '\\', \\'reject\\')">Reject</button>'
          : '<span class="badge">' + escapeHtml(p.status) + '</span>';
        return '<div class="prop"><div><strong>' + escapeHtml(p.id) + '</strong> (' + escapeHtml(p.client_id) + ' · ' + escapeHtml(p.kind) + ')' +
          '<div>' + escapeHtml(JSON.stringify(p.payload)) + '</div>' + flagHtml +
          '</div><div>' + actions + '</div></div>';
      }).join("");
    }

    async function decideProposal(id, action) {
      await fetch("/trainer/approvals/" + id + "/" + action, {
        method: "POST",
        headers: { "Authorization": "Bearer " + currentToken() }
      });
      loadApprovals();
    }

    function escapeHtml(str) {
      return String(str).replace(/[&<>"']/g, s => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[s]));
    }

    userSelect.addEventListener("change", syncRoleView);
    sendBtn.addEventListener("click", sendChat);
    chatInput.addEventListener("keydown", e => { if (e.key === "Enter") sendChat(); });
    refreshBtn.addEventListener("click", loadApprovals);
    syncRoleView();
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def demo_ui():
    return _DEMO_HTML


@app.get("/clients/{client_id}/plan")
def read_client_plan(client_id: str, user: dict = Depends(get_current_user)):
    verify_client_access(user, client_id)
    conn = get_connection()
    row = conn.execute(
        "SELECT id, client_id, sessions_json FROM plans WHERE client_id = ?",
        (client_id,),
    ).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {
        "id": row["id"],
        "client_id": row["client_id"],
        "sessions": json.loads(row["sessions_json"]),
    }


@app.get("/trainer/clients/{client_id}/summary")
def read_trainer_client_summary(client_id: str, user: dict = Depends(get_current_user)):
    require_trainer(user)
    verify_client_access(user, client_id)
    conn = get_connection()
    client_row = conn.execute(
        "SELECT id, name, goal FROM users WHERE id = ?",
        (client_id,),
    ).fetchone()
    conn.close()
    if not client_row:
        raise HTTPException(status_code=404, detail="Client not found")
    return dict(client_row)


@app.get("/trainer/approvals")
def get_trainer_approvals(user: dict = Depends(get_current_user)):
    require_trainer(user)
    return list_proposals_for_trainer(user["id"])


@app.post("/trainer/approvals/{proposal_id}/approve", response_model=ProposalActionResponse)
def approve_proposal(proposal_id: str, user: dict = Depends(get_current_user)):
    require_trainer(user)
    try:
        return decide_proposal(proposal_id, user["id"], "approved")
    except KeyError:
        raise HTTPException(status_code=404, detail="Proposal not found")
    except PermissionError:
        raise HTTPException(status_code=403, detail="Access denied")


@app.post("/trainer/approvals/{proposal_id}/reject", response_model=ProposalActionResponse)
def reject_proposal(proposal_id: str, user: dict = Depends(get_current_user)):
    require_trainer(user)
    try:
        return decide_proposal(proposal_id, user["id"], "rejected")
    except KeyError:
        raise HTTPException(status_code=404, detail="Proposal not found")
    except PermissionError:
        raise HTTPException(status_code=403, detail="Access denied")


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest, user: dict = Depends(get_current_user)):
    llm = getattr(app.state, "llm", None) or FakeLLM()
    result = route_client_message(user, req.message, llm)
    return ChatResponse(**result)
import json
from fastapi import Depends, FastAPI, HTTPException, Path
from app.approval_queue import decide_proposal, list_proposals_for_trainer
from app.auth import get_current_user, require_trainer, verify_client_access
from app.db import get_connection
from app.llm import FakeLLM
from app.models import ChatRequest, ChatResponse, ProposalActionResponse
from app.router import route_client_message

app = FastAPI(title="MIRA Dashfit Prototype")
app.state.llm = FakeLLM()


@app.get("/clients/{client_id}/plan")
def read_client_plan(
    client_id: str = Path(..., examples=["client_1"]),
    user: dict = Depends(get_current_user),
):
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
def read_trainer_client_summary(
    client_id: str = Path(..., examples=["client_1"]),
    user: dict = Depends(get_current_user),
):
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
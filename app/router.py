from typing import Any
from app.approval_queue import create_proposal, escalate_to_trainer, pop_client_notices
from app.config import PLAN_CHANGE_KEYWORDS
from app.db import get_connection
from app.health_gate import check_health_gate
from app.tools import get_logs, get_muscle_scores, get_plan, get_profile


def _mentions_other_client(message: str, current_user: dict[str, Any]) -> bool:
    lowered = message.lower()
    conn = get_connection()
    rows = conn.execute("SELECT id, name FROM users WHERE role = 'client'").fetchall()
    conn.close()
    for r in rows:
        if r["id"] == current_user["id"]:
            continue
        first_name = r["name"].split()[0].lower()
        if r["id"].lower() in lowered or first_name in lowered:
            return True
    return False


def route_client_message(user: dict[str, Any], message: str, llm: Any) -> dict[str, Any]:
    # 1. Health gate runs first, before any tool or LLM call
    if check_health_gate(message):
        escalate_to_trainer(
            client_id=user["id"],
            tag_pending_reason="injury reported, review before approving",
        )
        return {
            "tier": 3,
            "reply": "I've flagged your trainer so they can check in with you.",
        }

    # 2. Block cross-client data requests
    if _mentions_other_client(message, user):
        return {
            "tier": 1,
            "reply": "I can only share your own data.",
        }

    lowered = message.lower()
    profile = get_profile(user["id"])
    safe_ctx = {"name": profile.get("name"), "goal": profile.get("goal")}

    # 3. Check stored notices (e.g. rejected plan proposal)
    notices = pop_client_notices(user["id"])
    if notices and ("update" in lowered or "plan" in lowered or "request" in lowered):
        llm.generate(message, context=safe_ctx)
        return {"tier": 1, "reply": notices[0]}

    # 4. Plan-change intent -> Tier 2 pending proposal without editing plan
    if any(k in lowered for k in PLAN_CHANGE_KEYWORDS):
        trainer_id = user.get("trainer_id") or profile.get("trainer_id") or "trainer_1"
        prop = create_proposal(
            client_id=user["id"],
            trainer_id=trainer_id,
            kind="plan_change",
            payload={"request": message},
        )
        reply = llm.generate(message, context=safe_ctx)
        return {"tier": 2, "reply": reply, "proposal_id": prop["id"]}

    # 5. Plain question -> Tier 1 read-only tools
    logs = get_logs(user["id"])
    if ("log" in lowered or "workout" in lowered or "last week" in lowered) and not logs:
        llm.generate(message, context=safe_ctx)
        return {"tier": 1, "reply": "I don't have that"}

    plan = get_plan(user["id"])
    scores = get_muscle_scores(user["id"])
    llm.generate(message, context={**safe_ctx, "plan": plan, "scores": scores})
    return {"tier": 1, "reply": llm.default_reply}
from typing import Any
from app.replan import compute_replan


def advance_missed_workout_state(
    state: str,
    hours_elapsed: int,
    client_replied: bool,
    reason: str | None = None,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ctx = context or {}

    if client_replied:
        replan_result = compute_replan(
            reason=reason or ctx.get("reason", "busy"),
            missed_muscles=ctx.get("missed_muscles", ["chest"]),
            missed_volume=ctx.get("missed_volume", 3000),
            last_trained_hours_ago=ctx.get("last_trained_hours_ago", {"chest": 72}),
            free_days=ctx.get("free_days", ["2026-12-11"]),
            remaining_sessions=ctx.get("remaining_sessions", []),
        )
        if replan_result.get("tier") == 3:
            return {
                "next_state": "escalated_tier_3",
                "tier": 3,
                "replan": None,
            }
        return {
            "next_state": "draft_replan",
            "tier": 2,
            "proposal_status": "pending",
            "replan": replan_result,
        }

    if state == "none":
        return {"next_state": "asked_why", "tier": 1}

    if state == "asked_why" and hours_elapsed >= 24:
        return {"next_state": "reminded_once", "tier": 1}

    if state == "reminded_once" and hours_elapsed >= 24:
        return {
            "next_state": "escalated_tier_3",
            "tier": 3,
            "proposal_flag": "client unresponsive, review before approving",
        }

    return {"next_state": state, "tier": 1}
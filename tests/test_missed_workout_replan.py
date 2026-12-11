from app.missed_workout import advance_missed_workout_state
from app.replan import compute_replan


def test_replan_shifts_when_muscles_rested_48h():
    result = compute_replan(
        reason="busy",
        missed_muscles=["chest"],
        missed_volume=4000,
        last_trained_hours_ago={"chest": 72},
        free_days=["2026-12-11"],
        remaining_sessions=[],
    )
    assert result["action"] == "shift"
    assert result["target_date"] == "2026-12-11"


def test_replan_merges_capped_at_plus_20_percent():
    result = compute_replan(
        reason="tired",
        missed_muscles=["chest"],
        missed_volume=1000,
        last_trained_hours_ago={"chest": 24},
        free_days=[],
        remaining_sessions=[{"date": "2026-12-11", "volume": 4000}],
    )
    assert result["action"] == "merge"
    assert result["merged_sessions"][0]["volume"] <= 4800


def test_replan_drops_when_no_shift_or_merge_capacity():
    result = compute_replan(
        reason="busy",
        missed_muscles=["legs"],
        missed_volume=5000,
        last_trained_hours_ago={"legs": 12},
        free_days=[],
        remaining_sessions=[],
    )
    assert result["action"] == "drop"
    assert "score_effect" in result


def test_replan_other_reason_goes_to_tier_3():
    result = compute_replan(
        reason="travel_stress",
        missed_muscles=["chest"],
        missed_volume=4000,
        last_trained_hours_ago={"chest": 72},
        free_days=["2026-12-11"],
        remaining_sessions=[],
    )
    assert result["tier"] == 3


def test_missed_workout_ask_why_reminder_then_escalate():
    s1 = advance_missed_workout_state(state="none", hours_elapsed=0, client_replied=False)
    assert s1["next_state"] == "asked_why"

    s2 = advance_missed_workout_state(state="asked_why", hours_elapsed=24, client_replied=False)
    assert s2["next_state"] == "reminded_once"

    s3 = advance_missed_workout_state(state="reminded_once", hours_elapsed=24, client_replied=False)
    assert s3["next_state"] == "escalated_tier_3"
    assert s3["proposal_flag"] == "client unresponsive, review before approving"


def test_client_reply_to_missed_workout_produces_replan_draft():
    s = advance_missed_workout_state(
        state="asked_why",
        hours_elapsed=2,
        client_replied=True,
        reason="busy",
    )
    assert s["next_state"] == "draft_replan"
    assert s["proposal_status"] == "pending"
    assert s["replan"] is not None
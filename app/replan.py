from typing import Any


def compute_replan(
    reason: str,
    missed_muscles: list[str],
    missed_volume: int,
    last_trained_hours_ago: dict[str, int],
    free_days: list[str],
    remaining_sessions: list[dict[str, Any]],
) -> dict[str, Any]:
    normalized = (reason or "").strip().lower()
    if normalized not in ("busy", "tired"):
        return {"tier": 3, "reason": normalized, "action": "escalate"}

    can_shift = bool(free_days) and all(
        last_trained_hours_ago.get(m, 999) >= 48 for m in missed_muscles
    )
    if can_shift:
        return {
            "tier": 2,
            "action": "shift",
            "target_date": free_days[0],
            "muscles": missed_muscles,
            "volume": missed_volume,
        }

    if remaining_sessions:
        merged = []
        cap_per_session = int(missed_volume / len(remaining_sessions))
        for idx, sess in enumerate(remaining_sessions):
            base_vol = int(sess.get("volume", 0))
            max_allowed = int(base_vol * 1.20)
            add_vol = min(cap_per_session, max(0, max_allowed - base_vol)) if idx == 0 else 0
            merged.append({**sess, "volume": base_vol + add_vol})
        return {
            "tier": 2,
            "action": "merge",
            "merged_sessions": merged,
        }

    return {
        "tier": 2,
        "action": "drop",
        "dropped_muscles": missed_muscles,
        "score_effect": f"Potential temporary dip on {', '.join(missed_muscles)}",
    }
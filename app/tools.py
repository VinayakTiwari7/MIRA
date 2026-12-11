import json
from typing import Any
from app.db import get_connection


def get_plan(client_id: str) -> dict[str, Any]:
    conn = get_connection()
    row = conn.execute(
        "SELECT sessions_json FROM plans WHERE client_id = ?",
        (client_id,),
    ).fetchone()
    conn.close()
    if not row:
        return {"sessions": []}
    sessions = json.loads(row["sessions_json"])
    return {
        "sessions": [
            {
                "dates": s.get("date"),
                "workouts": s.get("muscles", []),
                "sets/reps": s.get("sets_reps", "3x10"),
            }
            for s in sessions
        ]
    }


def get_muscle_scores(client_id: str) -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT muscle, score, weekly_volume FROM muscle_scores WHERE client_id = ?",
        (client_id,),
    ).fetchall()
    conn.close()
    return [
        {
            "muscle": r["muscle"],
            "score": r["score"],
            "weekly_volume": r["weekly_volume"],
        }
        for r in rows
    ]


def get_profile(client_id: str) -> dict[str, Any]:
    conn = get_connection()
    row = conn.execute(
        "SELECT name, goal, trainer_id FROM users WHERE id = ? AND role = 'client'",
        (client_id,),
    ).fetchone()
    conn.close()
    if not row:
        return {}
    return {
        "name": row["name"],
        "goal": row["goal"],
        "trainer_id": row["trainer_id"],
    }


def get_diet(client_id: str, is_food_query: bool, passed_health_gate: bool) -> dict[str, Any]:
    if not (is_food_query and passed_health_gate):
        return {}
    conn = get_connection()
    row = conn.execute(
        "SELECT allergies_json FROM users WHERE id = ? AND role = 'client'",
        (client_id,),
    ).fetchone()
    conn.close()
    if not row:
        return {}
    return {"allergies": json.loads(row["allergies_json"] or "[]")}


def get_logs(client_id: str) -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT date, duration_min, muscles_json, volume FROM logs WHERE client_id = ?",
        (client_id,),
    ).fetchall()
    conn.close()
    return [
        {
            "date": r["date"],
            "duration_min": r["duration_min"],
            "muscles": json.loads(r["muscles_json"]),
            "volume": r["volume"],
        }
        for r in rows
    ]
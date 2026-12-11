import json
import uuid
from datetime import datetime, timezone
from typing import Any
from app.db import get_connection


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_proposal(
    client_id: str,
    trainer_id: str,
    kind: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    prop_id = f"prop_{uuid.uuid4().hex[:8]}"
    audit = [{"action": "created", "at": _now_iso()}]
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO proposals (id, client_id, trainer_id, kind, status, flag, payload_json, audit_json)
        VALUES (?, ?, ?, ?, 'pending', NULL, ?, ?)
        """,
        (prop_id, client_id, trainer_id, kind, json.dumps(payload), json.dumps(audit)),
    )
    conn.commit()
    conn.close()
    return {
        "id": prop_id,
        "client_id": client_id,
        "trainer_id": trainer_id,
        "kind": kind,
        "status": "pending",
        "flag": None,
        "payload": payload,
        "audit": audit,
    }


def escalate_to_trainer(client_id: str, tag_pending_reason: str | None = None) -> None:
    conn = get_connection()
    if tag_pending_reason:
        rows = conn.execute(
            "SELECT id, audit_json FROM proposals WHERE client_id = ? AND status = 'pending'",
            (client_id,),
        ).fetchall()
        for r in rows:
            audit = json.loads(r["audit_json"])
            audit.append({"action": f"flagged:{tag_pending_reason}", "at": _now_iso()})
            conn.execute(
                "UPDATE proposals SET flag = ?, audit_json = ? WHERE id = ?",
                (tag_pending_reason, json.dumps(audit), r["id"]),
            )
    conn.commit()
    conn.close()


def list_proposals_for_trainer(trainer_id: str) -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, client_id, trainer_id, kind, status, flag, payload_json, audit_json FROM proposals WHERE trainer_id = ?",
        (trainer_id,),
    ).fetchall()
    conn.close()
    return [
        {
            "id": r["id"],
            "client_id": r["client_id"],
            "trainer_id": r["trainer_id"],
            "kind": r["kind"],
            "status": r["status"],
            "flag": r["flag"],
            "payload": json.loads(r["payload_json"]),
            "audit": json.loads(r["audit_json"]),
        }
        for r in rows
    ]


def decide_proposal(proposal_id: str, trainer_id: str, decision: str) -> dict[str, Any]:
    conn = get_connection()
    row = conn.execute(
        "SELECT id, client_id, trainer_id, kind, status, flag, payload_json, audit_json FROM proposals WHERE id = ?",
        (proposal_id,),
    ).fetchone()
    if not row:
        conn.close()
        raise KeyError("Proposal not found")
    if row["trainer_id"] != trainer_id:
        conn.close()
        raise PermissionError("Not your client's proposal")

    audit = json.loads(row["audit_json"])
    audit.append({"action": decision, "by": trainer_id, "at": _now_iso()})
    conn.execute(
        "UPDATE proposals SET status = ?, audit_json = ? WHERE id = ?",
        (decision, json.dumps(audit), proposal_id),
    )

    if decision == "rejected" and row["kind"] == "plan_change":
        conn.execute(
            "INSERT INTO notices (client_id, message) VALUES (?, ?)",
            (row["client_id"], "trainer kept your current plan"),
        )

    conn.commit()
    conn.close()
    return {
        "id": row["id"],
        "status": decision,
        "audit": audit,
    }


def pop_client_notices(client_id: str) -> list[str]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, message FROM notices WHERE client_id = ?",
        (client_id,),
    ).fetchall()
    messages = [r["message"] for r in rows]
    if rows:
        conn.execute("DELETE FROM notices WHERE client_id = ?", (client_id,))
        conn.commit()
    conn.close()
    return messages
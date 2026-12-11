import json
import sqlite3
from pathlib import Path
from typing import Any

from app.config import DEFAULT_DB_PATH

_CURRENT_DB_PATH: str = str(DEFAULT_DB_PATH)


def set_db_path(path: str) -> None:
    global _CURRENT_DB_PATH
    _CURRENT_DB_PATH = path


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(_CURRENT_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_seeded_db(seed: dict[str, Any], path: str | None = None) -> None:
    target_path = path or _CURRENT_DB_PATH
    set_db_path(target_path)
    Path(target_path).parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection()
    has_users_table = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'users'"
    ).fetchone()
    user_count = 0
    if has_users_table:
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    conn.close()
    if not has_users_table or user_count == 0:
        init_test_db(target_path, seed)


def init_test_db(path: str, seed: dict[str, Any]) -> None:
    set_db_path(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS notices;
        DROP TABLE IF EXISTS proposals;
        DROP TABLE IF EXISTS muscle_scores;
        DROP TABLE IF EXISTS logs;
        DROP TABLE IF EXISTS plans;
        DROP TABLE IF EXISTS users;

        CREATE TABLE users (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            trainer_id TEXT,
            goal TEXT,
            token TEXT UNIQUE NOT NULL,
            height_cm INTEGER,
            weight_kg REAL,
            allergies_json TEXT,
            conditions_json TEXT
        );

        CREATE TABLE plans (
            id TEXT PRIMARY KEY,
            client_id TEXT NOT NULL,
            sessions_json TEXT NOT NULL
        );

        CREATE TABLE logs (
            id TEXT PRIMARY KEY,
            client_id TEXT NOT NULL,
            date TEXT NOT NULL,
            duration_min INTEGER NOT NULL,
            muscles_json TEXT NOT NULL,
            weight_kg REAL NOT NULL,
            volume INTEGER NOT NULL
        );

        CREATE TABLE muscle_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id TEXT NOT NULL,
            muscle TEXT NOT NULL,
            score INTEGER NOT NULL,
            weekly_volume INTEGER NOT NULL
        );

        CREATE TABLE proposals (
            id TEXT PRIMARY KEY,
            client_id TEXT NOT NULL,
            trainer_id TEXT NOT NULL,
            kind TEXT NOT NULL,
            status TEXT NOT NULL,
            flag TEXT,
            payload_json TEXT NOT NULL,
            audit_json TEXT NOT NULL
        );

        CREATE TABLE notices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id TEXT NOT NULL,
            message TEXT NOT NULL
        );
        """
    )

    for t in seed.get("trainers", []):
        cur.execute(
            """
            INSERT INTO users (id, name, role, trainer_id, goal, token, height_cm, weight_kg, allergies_json, conditions_json)
            VALUES (?, ?, ?, NULL, NULL, ?, NULL, NULL, '[]', '[]')
            """,
            (t["id"], t["name"], t["role"], t["token"]),
        )

    for c in seed.get("clients", []):
        cur.execute(
            """
            INSERT INTO users (id, name, role, trainer_id, goal, token, height_cm, weight_kg, allergies_json, conditions_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                c["id"],
                c["name"],
                c["role"],
                c["trainer_id"],
                c.get("goal"),
                c["token"],
                c.get("height_cm"),
                c.get("weight_kg"),
                json.dumps(c.get("allergies", [])),
                json.dumps(c.get("conditions", [])),
            ),
        )

    for p in seed.get("plans", []):
        cur.execute(
            "INSERT INTO plans (id, client_id, sessions_json) VALUES (?, ?, ?)",
            (p["id"], p["client_id"], json.dumps(p["sessions"])),
        )

    for l in seed.get("logs", []):
        cur.execute(
            """
            INSERT INTO logs (id, client_id, date, duration_min, muscles_json, weight_kg, volume)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                l["id"],
                l["client_id"],
                l["date"],
                l["duration_min"],
                json.dumps(l["muscles"]),
                l["weight_kg"],
                l["volume"],
            ),
        )

    for m in seed.get("muscle_scores", []):
        cur.execute(
            "INSERT INTO muscle_scores (client_id, muscle, score, weekly_volume) VALUES (?, ?, ?, ?)",
            (m["client_id"], m["muscle"], m["score"], m["weekly_volume"]),
        )

    for pr in seed.get("proposals", []):
        cur.execute(
            """
            INSERT INTO proposals (id, client_id, trainer_id, kind, status, flag, payload_json, audit_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pr["id"],
                pr["client_id"],
                pr["trainer_id"],
                pr["kind"],
                pr["status"],
                pr.get("flag"),
                json.dumps(pr.get("payload", {})),
                json.dumps(pr.get("audit", [])),
            ),
        )

    conn.commit()
    conn.close()
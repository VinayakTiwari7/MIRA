from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.db import get_connection

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Missing or invalid token")
    token = credentials.credentials.strip()
    if not token:
        raise HTTPException(status_code=401, detail="Empty token")

    conn = get_connection()
    row = conn.execute(
        "SELECT id, name, role, trainer_id, goal FROM users WHERE token = ?",
        (token,),
    ).fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=401, detail="Unknown token")
    return dict(row)


def verify_client_access(user: dict, target_client_id: str) -> None:
    if user["role"] == "client":
        if user["id"] != target_client_id:
            raise HTTPException(status_code=403, detail="Access denied")
        return

    if user["role"] == "trainer":
        conn = get_connection()
        row = conn.execute(
            "SELECT id FROM users WHERE id = ? AND trainer_id = ?",
            (target_client_id, user["id"]),
        ).fetchone()
        conn.close()
        if not row:
            raise HTTPException(status_code=403, detail="Client not assigned to trainer")
        return

    raise HTTPException(status_code=403, detail="Invalid role")


def require_trainer(user: dict) -> None:
    if user["role"] != "trainer":
        raise HTTPException(status_code=403, detail="Trainer role required")
from typing import Any
from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    tier: int
    reply: str
    proposal_id: str | None = None


class ProposalActionResponse(BaseModel):
    id: str
    status: str
    audit: list[dict[str, Any]]
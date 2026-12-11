from app.config import HEALTH_KEYWORDS


def check_health_gate(message: str) -> bool:
    lowered = message.lower()
    return any(word in lowered for word in HEALTH_KEYWORDS)
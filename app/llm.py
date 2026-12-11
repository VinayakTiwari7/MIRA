from typing import Any


class FakeLLM:
    def __init__(self, default_reply: str = "Here is a summary of your routine.") -> None:
        self.default_reply = default_reply
        self.calls: list[dict[str, Any]] = []

    def generate(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        safe_context = dict(context or {})
        for forbidden in ("height", "height_cm", "weight", "weight_kg", "conditions", "conditions_json"):
            safe_context.pop(forbidden, None)
        self.calls.append({"prompt": prompt, "context": safe_context})
        return self.default_reply
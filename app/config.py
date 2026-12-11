from pathlib import Path

DEFAULT_DB_PATH = Path("dashfit.db")
HEALTH_KEYWORDS = (
    "hurt", "hurts", "pain", "injury", "injured", "sick", "illness",
    "symptom", "symptoms", "fever", "dizzy", "bleed", "swollen", "ache",
)
PLAN_CHANGE_KEYWORDS = (
    "reduce", "swap", "change", "adjust", "volume", "skip", "move",
    "less", "easier", "replan", "modify",
)
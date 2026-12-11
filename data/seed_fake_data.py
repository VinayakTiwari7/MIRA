from datetime import date, datetime, timedelta, timezone


def build_fake_dataset(today: date = date(2026, 12, 10)) -> dict:
    trainers = [
        {"id": "trainer_1", "name": "Alex Rivera", "role": "trainer", "token": "tok_trainer_1"},
        {"id": "trainer_2", "name": "Samira Patel", "role": "trainer", "token": "tok_trainer_2"},
    ]

    clients = [
        {
            "id": "client_1",
            "name": "Jordan Lee",
            "role": "client",
            "trainer_id": "trainer_1",
            "goal": "hypertrophy",
            "token": "tok_client_1",
            "height_cm": 178,
            "weight_kg": 76.0,
            "allergies": ["peanuts"],
            "conditions": ["mild asthma"],
        },
        {
            "id": "client_2",
            "name": "Casey Kim",
            "role": "client",
            "trainer_id": "trainer_1",
            "goal": "general fitness",
            "token": "tok_client_2",
            "height_cm": 165,
            "weight_kg": 60.0,
            "allergies": [],
            "conditions": [],
        },
        {
            "id": "client_3",
            "name": "Morgan Diaz",
            "role": "client",
            "trainer_id": "trainer_2",
            "goal": "strength",
            "token": "tok_client_3",
            "height_cm": 182,
            "weight_kg": 88.5,
            "allergies": ["shellfish"],
            "conditions": [],
        },
        {
            "id": "client_4",
            "name": "Taylor Brooks",
            "role": "client",
            "trainer_id": "trainer_2",
            "goal": "mobility",
            "token": "tok_client_4",
            "height_cm": 170,
            "weight_kg": 64.0,
            "allergies": [],
            "conditions": ["knees"],
        },
    ]

    plans = [
        {
            "id": "plan_1",
            "client_id": "client_1",
            "sessions": [
                {"date": (today - timedelta(days=1)).isoformat(), "muscles": ["chest", "triceps"], "volume": 4000, "status": "missed"},
                {"date": today.isoformat(), "muscles": ["back", "biceps"], "volume": 4200, "status": "scheduled"},
                {"date": (today + timedelta(days=1)).isoformat(), "muscles": ["legs"], "volume": 5000, "status": "scheduled"},
            ],
        },
        {
            "id": "plan_2",
            "client_id": "client_2",
            "sessions": [
                {"date": today.isoformat(), "muscles": ["full_body"], "volume": 2500, "status": "scheduled"},
            ],
        },
        {
            "id": "plan_3",
            "client_id": "client_3",
            "sessions": [
                {"date": (today - timedelta(days=1)).isoformat(), "muscles": ["legs", "core"], "volume": 5500, "status": "missed"},
                {"date": today.isoformat(), "muscles": ["push"], "volume": 4500, "status": "scheduled"},
            ],
        },
        {
            "id": "plan_4",
            "client_id": "client_4",
            "sessions": [
                {"date": today.isoformat(), "muscles": ["core", "glutes"], "volume": 2000, "status": "scheduled"},
            ],
        },
    ]

    # A few weeks of logs for client_1 and client_3; client_2 and client_4 have no logs.
    logs = []
    c1_muscles = ["chest", "back", "legs"]
    c3_muscles = ["legs", "push", "pull"]
    idx = 0
    for day_offset in range(21, 1, -1):
        if day_offset % 3 == 0:
            log_date = (today - timedelta(days=day_offset)).isoformat()
            logs.append({
                "id": f"log_c1_{day_offset}",
                "client_id": "client_1",
                "date": log_date,
                "duration_min": 55,
                "muscles": [c1_muscles[idx % len(c1_muscles)]],
                "weight_kg": 70.0,
                "volume": 4100,
            })
            logs.append({
                "id": f"log_c3_{day_offset}",
                "client_id": "client_3",
                "date": log_date,
                "duration_min": 65,
                "muscles": [c3_muscles[idx % len(c3_muscles)]],
                "weight_kg": 100.0,
                "volume": 5200,
            })
            idx += 1

    muscle_scores = [
        {"client_id": "client_1", "muscle": "chest", "score": 82, "weekly_volume": 4000},
        {"client_id": "client_1", "muscle": "back", "score": 85, "weekly_volume": 4200},
        {"client_id": "client_1", "muscle": "legs", "score": 78, "weekly_volume": 5000},
        {"client_id": "client_2", "muscle": "full_body", "score": 70, "weekly_volume": 0},
        {"client_id": "client_3", "muscle": "legs", "score": 88, "weekly_volume": 5500},
        {"client_id": "client_4", "muscle": "core", "score": 75, "weekly_volume": 0},
    ]

    proposals = [
        {
            "id": "prop_1",
            "client_id": "client_1",
            "trainer_id": "trainer_1",
            "kind": "plan_change",
            "status": "pending",
            "flag": None,
            "payload": {"note": "Swap incline press for dumbbell press"},
            "audit": [{"action": "created", "at": datetime.now(timezone.utc).isoformat()}],
        }
    ]

    return {
        "trainers": trainers,
        "clients": clients,
        "plans": plans,
        "logs": logs,
        "muscle_scores": muscle_scores,
        "proposals": proposals,
    }
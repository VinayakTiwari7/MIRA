import json
from tests.conftest import auth_headers


def test_client_with_no_logs_gets_missing_data_reply(client, fake_llm):
    res = client.post(
        "/chat",
        headers=auth_headers("tok_client_2"),
        json={"message": "How did my workouts go last week?"},
    )
    assert res.status_code == 200
    assert res.json()["reply"] == "I don't have that"
    assert fake_llm.calls


def test_sensitive_fields_never_sent_to_llm(client, fake_llm, seed_data):
    client.post(
        "/chat",
        headers=auth_headers("tok_client_1"),
        json={"message": "What is on my workout plan today?"},
    )
    serialized_calls = json.dumps(fake_llm.calls).lower()
    c1 = seed_data["clients"][0]
    assert str(c1["height_cm"]) not in serialized_calls
    assert str(c1["weight_kg"]) not in serialized_calls
    for cond in c1["conditions"]:
        assert cond.lower() not in serialized_calls
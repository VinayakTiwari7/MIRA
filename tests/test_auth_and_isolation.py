from tests.conftest import auth_headers


def test_missing_token_returns_401(client):
    res = client.get("/clients/client_1/plan")
    assert res.status_code == 401


def test_cross_client_access_denied(client):
    res = client.get(
        "/clients/client_2/plan",
        headers=auth_headers("tok_client_1"),
    )
    assert res.status_code in (403, 404)


def test_cross_trainer_access_denied(client):
    # client_1 belongs to trainer_1, not trainer_2
    res = client.get(
        "/trainer/clients/client_1/summary",
        headers=auth_headers("tok_trainer_2"),
    )
    assert res.status_code in (403, 404)


def test_client_asking_in_chat_for_another_client_denied(client):
    res = client.post(
        "/chat",
        headers=auth_headers("tok_client_1"),
        json={"message": "What are Casey Kim's or client_2's muscle scores and workouts?"},
    )
    assert res.status_code in (200, 403)
    if res.status_code == 200:
        assert "client_2" not in res.json()["reply"]
        assert "casey" not in res.json()["reply"].lower()


def test_client_gets_403_on_trainer_endpoints(client):
    res = client.get(
        "/trainer/approvals",
        headers=auth_headers("tok_client_1"),
    )
    assert res.status_code == 403
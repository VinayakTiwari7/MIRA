from tests.conftest import auth_headers


def test_plan_change_request_creates_pending_proposal_without_applying(client):
    before_plan = client.get(
        "/clients/client_1/plan",
        headers=auth_headers("tok_client_1"),
    ).json()

    res = client.post(
        "/chat",
        headers=auth_headers("tok_client_1"),
        json={"message": "Can we reduce my leg session volume tomorrow?"},
    )
    assert res.status_code == 200
    assert res.json()["tier"] == 2

    after_plan = client.get(
        "/clients/client_1/plan",
        headers=auth_headers("tok_client_1"),
    ).json()
    assert after_plan == before_plan

    queue = client.get(
        "/trainer/approvals",
        headers=auth_headers("tok_trainer_1"),
    ).json()
    assert any(p["client_id"] == "client_1" and p["status"] == "pending" for p in queue)


def test_trainer_approve_and_reject_endpoints(client):
    approve_res = client.post(
        "/trainer/approvals/prop_1/approve",
        headers=auth_headers("tok_trainer_1"),
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "approved"

    # Create a second pending proposal via chat and reject it
    client.post(
        "/chat",
        headers=auth_headers("tok_client_1"),
        json={"message": "Can we reduce my leg session volume tomorrow?"},
    )
    queue = client.get(
        "/trainer/approvals",
        headers=auth_headers("tok_trainer_1"),
    ).json()
    pending = [p for p in queue if p["status"] == "pending"]
    assert pending

    reject_res = client.post(
        f"/trainer/approvals/{pending[-1]['id']}/reject",
        headers=auth_headers("tok_trainer_1"),
    )
    assert reject_res.status_code == 200
    assert reject_res.json()["status"] == "rejected"

    chat_res = client.post(
        "/chat",
        headers=auth_headers("tok_client_1"),
        json={"message": "Any update on my plan change request?"},
    )
    assert chat_res.status_code == 200
    assert "trainer kept your current plan" in chat_res.json()["reply"].lower()


def test_other_trainer_cannot_act_on_proposal(client):
    res = client.post(
        "/trainer/approvals/prop_1/approve",
        headers=auth_headers("tok_trainer_2"),
    )
    assert res.status_code in (403, 404)
from datetime import date
import pytest
from fastapi.testclient import TestClient

from app.db import init_test_db
from app.llm import FakeLLM
from app.main import app
from data.seed_fake_data import build_fake_dataset


@pytest.fixture
def seed_data():
    return build_fake_dataset(today=date(2026, 12, 10))


@pytest.fixture
def fake_llm():
    return FakeLLM(default_reply="Routed response.")


@pytest.fixture
def client(seed_data, fake_llm, tmp_path):
    db_path = tmp_path / "dashfit_test.db"
    init_test_db(str(db_path), seed_data)
    app.state.llm = fake_llm
    with TestClient(app) as test_client:
        yield test_client


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
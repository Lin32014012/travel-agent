"""FastAPI 端点测试；所有外部服务均使用 mock。"""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from agent.travel_agent import IncompletePlanError
from api.database import get_db
from api.main import app
from models.travel_plan import Base


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def request_payload(**overrides):
    payload = {
        "device_id": "dev_123456789012",
        "destination": "广州",
        "start_date": "2026-08-10",
        "end_date": "2026-08-12",
        "travelers": 2,
        "budget": "每人 2500 元",
        "interests": "美食、文化",
    }
    payload.update(overrides)
    return payload


def test_invalid_request_returns_422(client):
    response = client.post(
        "/api/travel/plan",
        json=request_payload(start_date="2026-08-13", end_date="2026-08-12"),
    )

    assert response.status_code == 422


def test_incomplete_agent_plan_returns_502(client):
    with patch(
        "api.routes.run_travel_agent",
        side_effect=IncompletePlanError("plan is incomplete"),
    ):
        response = client.post("/api/travel/plan", json=request_payload())

    assert response.status_code == 502
    assert "完整旅行方案" in response.json()["detail"]


def test_unexpected_agent_error_returns_500(client):
    with patch("api.routes.run_travel_agent", side_effect=RuntimeError("service down")):
        response = client.post("/api/travel/plan", json=request_payload())

    assert response.status_code == 500
    assert "AI 服务调用失败" in response.json()["detail"]


def test_plan_and_history_round_trip_without_real_api(client):
    plan_markdown = (
        "## 行程概览\n广州三日文化美食之旅。\n"
        "## 每日安排\n### 第1天\n上午抵达，下午游览陈家祠，晚上品尝粤菜。\n"
        "### 第2天\n上午参观广东省博物馆，下午游览广州塔。\n"
        "### 第3天\n上午逛沙面，下午返程。\n"
        "## 费用估算\n住宿 900 元，餐饮 600 元，交通与门票 500 元。"
    )
    with patch("api.routes.run_travel_agent", return_value=plan_markdown):
        created = client.post("/api/travel/plan", json=request_payload())

    assert created.status_code == 200
    plan_id = created.json()["id"]

    history = client.get("/api/travel/history", params={"device_id": "dev_123456789012"})
    detail = client.get(
        f"/api/travel/plan/{plan_id}",
        params={"device_id": "dev_123456789012"},
    )

    assert history.status_code == 200
    assert history.json()["total"] == 1
    assert detail.status_code == 200
    assert detail.json()["destination"] == "广州"

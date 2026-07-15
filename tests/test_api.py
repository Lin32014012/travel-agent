from datetime import date

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from api.routes import delete_plan, get_plan
from api.schemas import PlanRequest
from models.travel_plan import Base, TravelPlan


def make_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def valid_payload(**overrides):
    payload = {
        "device_id": "dev_123456789012",
        "destination": "北京",
        "start_date": "2026-08-10",
        "end_date": "2026-08-12",
        "travelers": 2,
    }
    payload.update(overrides)
    return payload


@pytest.mark.parametrize(
    "payload",
    [
        valid_payload(device_id="short"),
        valid_payload(device_id="invalid device id"),
        valid_payload(destination="   "),
        valid_payload(start_date="bad"),
        valid_payload(start_date="2026-08-13", end_date="2026-08-12"),
        valid_payload(travelers=0),
        valid_payload(travelers=21),
    ],
)
def test_plan_request_rejects_invalid_input(payload):
    with pytest.raises(ValidationError):
        PlanRequest(**payload)


def test_plan_request_parses_dates_and_strips_destination():
    req = PlanRequest(**valid_payload(destination=" 北京 "))

    assert req.destination == "北京"
    assert req.start_date == date(2026, 8, 10)
    assert req.end_date == date(2026, 8, 12)


def test_get_plan_rejects_other_device():
    db = make_session()
    engine = db.get_bind()
    try:
        plan = TravelPlan(
            device_id="dev_owner_1234",
            destination="北京",
            result_markdown="测试方案",
            result_json="{}",
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)

        with pytest.raises(HTTPException) as error:
            get_plan(plan.id, "dev_other_1234", db)

        assert error.value.status_code == 404
    finally:
        db.close()
        engine.dispose()


def test_delete_plan_rejects_other_device():
    db = make_session()
    engine = db.get_bind()
    try:
        plan = TravelPlan(device_id="dev_owner_1234", destination="北京")
        db.add(plan)
        db.commit()
        db.refresh(plan)

        with pytest.raises(HTTPException) as error:
            delete_plan(plan.id, "dev_other_1234", db)

        assert error.value.status_code == 404
        assert db.query(TravelPlan).count() == 1
    finally:
        db.close()
        engine.dispose()

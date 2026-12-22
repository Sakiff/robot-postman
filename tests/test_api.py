"""Integration tests require a migrated, dedicated test database."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import engine, session
from app.main import api


@pytest.fixture
def client():
    assert engine.url.database.endswith("_test"), "Use a dedicated database ending in _test"
    with engine.connect() as connection:
        outer = connection.begin()

        def test_session():
            with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
                yield db

        api.dependency_overrides[session] = test_session
        try:
            connection.execute(text("DELETE FROM orders"))
            with TestClient(api) as test_client:
                yield test_client, connection
        finally:
            api.dependency_overrides.clear()
            outer.rollback()


def test_map_and_health(client):
    http, _ = client
    assert http.get("/health").json() == {"status": "ok"}
    data = http.get("/map").json()
    assert {n["name"] for n in data["nodes"] if n["charger"]} == {"C", "D"}
    assert {"origin": "A", "destination": "D", "cost": 8} in data["roads"]
    assert {"origin": "D", "destination": "A", "cost": 8} in data["roads"]
    assert {"origin": "A", "destination": "B", "cost": 22} in data["roads"]
    assert {"origin": "B", "destination": "A", "cost": 22} in data["roads"]
    assert {"origin": "B", "destination": "C", "cost": 15} in data["roads"]
    assert {"origin": "C", "destination": "B", "cost": 21} in data["roads"]


@pytest.mark.parametrize(
    "start,end,energy,arrival",
    [
        ("B", "C", 15, 0),
        ("B", "D", 18, 0),
        ("C", "A", 0, 10),
        ("D", "A", 0, 12),
    ],
)
def test_return_roads(client, start, end, energy, arrival):
    http, _ = client
    response = http.post("/orders", json={"start": start, "end": end, "energy": energy})
    assert response.status_code == 201
    result = response.json()["result"]
    assert result["route"] == [start, end]
    assert result["stops"][-1]["arrival"] == arrival


def test_return_road_requires_enough_energy(client):
    http, _ = client
    order = http.post("/orders", json={"start": "B", "end": "C", "energy": 14}).json()
    assert order["result"]["route"] == []


def test_empty_map(client):
    http, db = client
    db.execute(text("DELETE FROM roads"))
    db.execute(text("DELETE FROM nodes"))
    assert http.get("/map").json() == {"nodes": [], "roads": []}


def test_create_lookup_and_history(client):
    http, _ = client
    assert http.get("/orders").json() == []
    first = http.post("/orders", json={"start": "A", "end": "B", "energy": 10})
    assert first.status_code == 201
    saved = first.json()
    assert saved["result"]["route"] == ["A", "D", "B"]
    assert http.get(f"/orders/{saved['id']}").json() == saved
    second = http.post("/orders", json={"start": "A", "end": "B", "energy": 0}).json()
    assert http.get(f"/orders/{second['id']}").json()["result"]["route"] == []
    rows = http.get("/orders").json()
    assert [(r["id"], r["found"]) for r in rows] == [(second["id"], False), (saved["id"], True)]


def test_preview_from_s3_to_s2(client):
    http, db = client
    db.execute(text("DELETE FROM roads WHERE destination='D'"))
    db.execute(text("UPDATE roads SET cost=15 WHERE origin='C' AND destination='B'"))
    original = http.post("/orders", json={"start": "A", "end": "B", "energy": 9}).json()
    url = f"/orders/{original['id']}"
    assert original["result"]["route"] == []
    result = http.post(url + "/preview", json={"energy": 10}).json()
    assert result["route"] == ["A", "C", "B"]
    assert http.get(url).json() == original
    assert len(http.get("/orders").json()) == 1


@pytest.mark.parametrize(
    "body,field",
    [
        ({"start": "X", "end": "B", "energy": 5}, "start"),
        ({"start": "A", "end": "X", "energy": 5}, "end"),
        ({"start": "", "end": "B", "energy": 5}, "start"),
        ({"start": "A", "end": "B", "energy": 21}, "energy"),
        ({"start": "A", "end": "B", "energy": -1}, "energy"),
        ({"start": "A", "end": "B"}, "energy"),
    ],
)
def test_invalid_input(client, body, field):
    http, _ = client
    response = http.post("/orders", json=body)
    assert response.status_code == 422
    assert field in response.text
    assert http.get("/orders").json() == []


def test_missing_and_capacity_boundary(client):
    http, _ = client
    assert http.get("/orders/-1").status_code == 404
    assert http.post("/orders/-1/preview", json={"energy": 10}).status_code == 404
    order = http.post("/orders", json={"start": "A", "end": "B", "energy": 20}).json()
    assert order["result"]["route"] == ["A", "D", "B"]
    assert http.post(f"/orders/{order['id']}/preview", json={"energy": 21}).status_code == 422


@pytest.mark.parametrize("start,end,charger", [("A", "B", "D"), ("B", "A", "C")])
def test_full_battery_still_requires_charging_between_a_and_b(client, start, end, charger):
    http, _ = client
    response = http.post("/orders", json={"start": start, "end": end, "energy": 20})
    assert response.status_code == 201
    result = response.json()["result"]
    assert result["route"] == [start, charger, end]
    assert result["charging_stops"] == [charger]

"""GET /events のテスト。

main.py は Workers 専用の `workers` モジュールをimportするため、テストでは使わず、
events_get のルーターだけを載せた小さなFastAPIアプリで確認する。
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import events_get
import store


@pytest.fixture
def client(monkeypatch):
    # テスト間でstoreの中身が影響し合わないよう、毎回コピーを使う
    monkeypatch.setattr(store, "_events", list(store._events))

    app = FastAPI()

    @app.middleware("http")
    async def add_env(request, call_next):
        # 本番では Workers が scope["env"] を入れる。メモリ版のstoreは使わないので None でよい
        request.scope["env"] = None
        return await call_next(request)

    app.include_router(events_get.router)
    return TestClient(app)


def test_empty_returns_empty_list(client, monkeypatch):
    monkeypatch.setattr(store, "_events", [])
    res = client.get("/events")
    assert res.status_code == 200
    assert res.json() == []


def test_returns_all_sorted_by_date_then_start_time(client):
    res = client.get("/events")
    assert res.status_code == 200
    assert [e["id"] for e in res.json()] == [2, 3, 1]  # 12/13, 12/20 9:30, 12/20 13:00


def test_response_shape(client):
    first = client.get("/events").json()[0]
    assert first == {
        "id": 2,
        "title": "新歓イベント準備",
        "date": "2026-12-13",
        "start_time": "10:00:00",
        "end_time": "12:00:00",
    }


def test_filter_from(client):
    res = client.get("/events", params={"from": "2026-12-15"})
    assert [e["id"] for e in res.json()] == [3, 1]


def test_filter_to(client):
    res = client.get("/events", params={"to": "2026-12-15"})
    assert [e["id"] for e in res.json()] == [2]


def test_range_includes_both_ends(client):
    res = client.get("/events", params={"from": "2026-12-20", "to": "2026-12-20"})
    assert [e["id"] for e in res.json()] == [3, 1]


def test_from_after_to_returns_422(client):
    res = client.get("/events", params={"from": "2026-12-31", "to": "2026-12-01"})
    assert res.status_code == 422


def test_invalid_date_returns_422(client):
    res = client.get("/events", params={"from": "not-a-date"})
    assert res.status_code == 422


def test_openapi_documents_from_and_to(client):
    params = client.get("/openapi.json").json()["paths"]["/events"]["get"]["parameters"]
    assert {p["name"] for p in params} == {"from", "to"}
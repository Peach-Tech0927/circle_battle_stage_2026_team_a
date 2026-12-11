"""GET /api/activities のテスト。

main.py は Workers 専用の `workers` モジュールをimportするため、テストでは使わず、
対象ルーターだけを載せた小さなFastAPIアプリで確認する。
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import events_get  # ※ルーターのモジュール名が変わっている場合はここを合わせる
import store


@pytest.fixture
def client(monkeypatch):
    # テスト間でstoreの中身が影響し合わないよう、毎回コピーを使う
    monkeypatch.setattr(store, "_events", list(store._events))
    if hasattr(store, "_notes_by_month"):
        monkeypatch.setattr(store, "_notes_by_month", dict(store._notes_by_month))

    app = FastAPI()

    @app.middleware("http")
    async def add_env(request, call_next):
        # 本番では Workers が scope["env"] を入れる。メモリ版のstoreは使わないので None でよい
        request.scope["env"] = None
        return await call_next(request)

    app.include_router(events_get.router)
    return TestClient(app)


def test_empty_month_returns_200_with_empty_items_and_notes(client, monkeypatch):
    """データがない月を指定した場合、200 で items と notes が空リストになる。"""
    monkeypatch.setattr(store, "_events", [])
    res = client.get("/api/activities", params={"month": "2026-12"})
    assert res.status_code == 200
    body = res.json()
    assert body["items"] == []
    assert body["notes"] == []


def test_returns_month_activities_sorted_by_date_then_start_time(client):
    """予定がある月を指定した場合、200 で日付・開始時刻順に items が返る。"""
    res = client.get("/api/activities", params={"month": "2026-12"})
    assert res.status_code == 200
    body = res.json()
    assert [e["id"] for e in body["items"]] == [2, 3, 1]  # 12/13, 12/20 9:30, 12/20 13:00
    assert isinstance(body["notes"], list)


def test_response_shape_includes_kind_and_location(client):
    """レスポンスの各予定に kind と location が含まれる。"""
    res = client.get("/api/activities", params={"month": "2026-12"})
    assert res.status_code == 200
    first = res.json()["items"][0]
    assert first["id"] == 2
    assert first["title"] == "新歓イベント準備"
    assert first["date"] == "2026-12-13"
    assert first["start_time"] == "10:00:00"
    assert first["end_time"] == "12:00:00"
    assert first["kind"] in ("activity", "event")
    assert "location" in first  # 対面教室ありは "9-405"、未設定は None


@pytest.mark.parametrize("invalid_month", ["2027-13", "2027-1", "2027-00", "not-a-month"])
def test_invalid_month_returns_422(client, invalid_month):
    """不正な形式・存在しない月には 422 を返す。"""
    res = client.get("/api/activities", params={"month": invalid_month})
    assert res.status_code == 422


def test_openapi_documents_month_and_responses(client):
    """OpenAPI 仕様に month パラメータと 200 / 422 レスポンスが定義されている。"""
    openapi = client.get("/openapi.json").json()
    operation = openapi["paths"]["/api/activities"]["get"]

    params = operation["parameters"]
    assert {p["name"] for p in params} == {"month"}

    responses = operation["responses"]
    assert "200" in responses
    assert "422" in responses
"""GET /api/activities (GET担当)。"""

import calendar
import datetime as dt
import re
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

import store

router = APIRouter(tags=["activities"])

_JST = dt.timezone(dt.timedelta(hours=9), name="JST")
_MONTH_PATTERN = re.compile(r"^(?P<year>\d{4})-(?P<month>(?:0[1-9]|1[0-2]))$")


def _parse_and_validate_month(month: str) -> tuple[int, int]:
    """YYYY-MM（JST対象月）を検証し、(year, month) を返す。不正な場合は 422 を送出する。"""
    matched = _MONTH_PATTERN.fullmatch(month)
    if not matched:
        raise HTTPException(
            status_code=422,
            detail="month は YYYY-MM（01〜12）形式で指定してください",
        )
    return int(matched.group("year")), int(matched.group("month"))


def _is_published(item: Any) -> bool:
    """掲載済み判定。未定義の属性/キーがある場合は掲載済み扱いとする。

    ※store / D1 側の掲載済み仕様（published / is_published / status など）に合わせて調整してください。
    """
    if isinstance(item, dict):
        if "published" in item:
            return bool(item["published"])
        if "is_published" in item:
            return bool(item["is_published"])
        if "status" in item:
            return item["status"] == "published"
        return True

    for attr in ("published", "is_published"):
        if hasattr(item, attr):
            return bool(getattr(item, attr))
    if hasattr(item, "status"):
        return getattr(item, "status") == "published"
    return True


def _item_sort_key(item: Any) -> tuple[dt.date, dt.time, int]:
    """日付・開始時刻・IDの昇順ソートキーを返す。"""
    if isinstance(item, dict):
        raw_date = item.get("date")
        raw_start = item.get("start_time") or dt.time.min
        raw_id = item.get("id", 0)
    else:
        raw_date = getattr(item, "date")
        raw_start = getattr(item, "start_time", None) or dt.time.min
        raw_id = getattr(item, "id", 0)

    parsed_date = (
        dt.date.fromisoformat(raw_date) if isinstance(raw_date, str) else raw_date
    )
    parsed_start = (
        dt.time.fromisoformat(raw_start) if isinstance(raw_start, str) else raw_start
    )
    return (parsed_date, parsed_start, int(raw_id))


async def _call_maybe_async(func: Any, *args: Any, **kwargs: Any) -> Any:
    """同期・非同期どちらの store 関数にも対応して呼び出す。"""
    result = func(*args, **kwargs)
    if hasattr(result, "__await__"):
        return await result
    return result


async def _load_month_activities(env: Any, month: str, year: int, mon: int) -> tuple[list[Any], list[Any]]:
    """store 側の実装に合わせて対象月の掲載済み予定と注記を取得する。"""
    # 1. 月次取得の専用関数が store にある場合（関数名は store.py に合わせて調整可能）
    for fn_name in (
        "get_activities_by_month",
        "list_activities_by_month",
        "get_month_activities",
        "list_events_by_month",
    ):
        fn = getattr(store, fn_name, None)
        if callable(fn):
            data = await _call_maybe_async(fn, env, month)
            if isinstance(data, dict):
                items = [x for x in data.get("items", []) if _is_published(x)]
                notes = list(data.get("notes", []))
                return sorted(items, key=_item_sort_key), notes
            items = [x for x in getattr(data, "items", []) if _is_published(x)]
            notes = list(getattr(data, "notes", []))
            return sorted(items, key=_item_sort_key), notes

    # 2. 期間指定の関数が store にある場合
    last_day = calendar.monthrange(year, mon)[1]
    start_date = dt.date(year, mon, 1)
    end_date = dt.date(year, mon, last_day)

    for fn_name in ("list_events", "get_events", "list_activities", "get_activities"):
        fn = getattr(store, fn_name, None)
        if callable(fn):
            raw_items = await _call_maybe_async(fn, env, start_date, end_date)
            items = [x for x in raw_items if _is_published(x)]
            notes_map = getattr(store, "_notes_by_month", {})
            notes = list(notes_map.get(month, [])) if isinstance(notes_map, dict) else []
            return sorted(items, key=_item_sort_key), notes

    # 3. インメモリの _events / _notes_by_month を使う場合
    raw_events = getattr(store, "_events", [])
    month_items: list[Any] = []
    for ev in raw_events:
        if not _is_published(ev):
            continue
        ev_date = ev.get("date") if isinstance(ev, dict) else getattr(ev, "date", None)
        if isinstance(ev_date, str):
            ev_date = dt.date.fromisoformat(ev_date)
        if isinstance(ev_date, dt.date) and ev_date.year == year and ev_date.month == mon:
            month_items.append(ev)

    notes_map = getattr(store, "_notes_by_month", {})
    notes = list(notes_map.get(month, [])) if isinstance(notes_map, dict) else []
    return sorted(month_items, key=_item_sort_key), notes


@router.get(
    "/api/activities",
    summary="月間活動一覧を取得",
    description=(
        "month（YYYY-MM、日本時間）で指定された月の掲載済み予定と注記を返します。"
        "該当する予定や注記がない場合は、それぞれ空配列 [] を返します。"
    ),
)
async def get_activities(
    request: Request,
    month: str = Query(
        ...,
        description="対象月 (YYYY-MM、日本時間)",
        examples=["2026-12"],
    ),
) -> dict[str, Any]:
    year, mon = _parse_and_validate_month(month)
    env = request.scope.get("env")
    items, notes = await _load_month_activities(env, month, year, mon)
    return {
        "month": month,
        "items": items,
        "notes": notes,
    }
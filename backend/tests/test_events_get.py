"""GET /api/activities (GET担当)。"""

import calendar
import datetime as dt
import re

from fastapi import APIRouter, HTTPException, Query, Request

import store
from schemas import Event

router = APIRouter(tags=["activities"])

_MONTH_PATTERN = re.compile(r"^(?P<year>\d{4})-(?P<month>(?:0[1-9]|1[0-2]))$")


def _parse_and_validate_month(month: str) -> tuple[int, int]:
    """YYYY-MM を検証し、(year, month) を返す。不正な場合は 422 を送出する。"""
    matched = _MONTH_PATTERN.fullmatch(month)
    if not matched:
        raise HTTPException(
            status_code=422,
            detail="month は YYYY-MM（01〜12）形式で指定してください",
        )
    return int(matched.group("year")), int(matched.group("month"))


@router.get(
    "/api/activities",
    summary="月間活動一覧を取得",
    description=(
        "month（YYYY-MM、日本時間）で指定された月の掲載済み予定と注記を返します。"
        "予定や注記がない場合は、該当する items または notes を空配列で返します。"
    ),
)
async def get_activities(
    request: Request,
    month: str = Query(
        ...,
        description="対象月 (YYYY-MM、日本時間)",
        examples=["2026-12"],
    ),
) -> dict:
    year, mon = _parse_and_validate_month(month)
    env = request.scope["env"]

    if hasattr(store, "list_activities_by_month"):
        return await store.list_activities_by_month(env, month)

    # store 側が従来の list_events のみの場合は対象月の初日〜末日で取得して整形する
    last_day = calendar.monthrange(year, mon)[1]
    start_date = dt.date(year, mon, 1)
    end_date = dt.date(year, mon, last_day)
    items: list[Event] = await store.list_events(env, start_date, end_date)
    notes: list[str] = list(getattr(store, "_notes_by_month", {}).get(month, []))

    return {
        "month": month,
        "items": items,
        "notes": notes,
    }
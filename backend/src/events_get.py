"""GET /events(GET担当)。"""

import calendar
import datetime as dt
import re

from fastapi import APIRouter, HTTPException, Query, Request

import store
from schemas import Event

router = APIRouter(tags=["events"])

# 4桁の年 + ハイフン + 2桁の月（01〜12）のみを許可する（例: 2027-1 は不可、2027-13 は不可）
_MONTH_PATTERN = re.compile(r"^(?P<year>\d{4})-(?P<month>(?:0[1-9]|1[0-2]))$")


def _parse_and_validate_month(month: str) -> tuple[dt.date, dt.date]:
    """YYYY-MM を検証し、該当月の初日と末日を返す。不正な場合は 422 を送出する。"""
    matched = _MONTH_PATTERN.fullmatch(month)
    if not matched:
        raise HTTPException(
            status_code=422,
            detail="month は YYYY-MM（01〜12）形式で指定してください",
        )

    year = int(matched.group("year"))
    mon = int(matched.group("month"))
    last_day = calendar.monthrange(year, mon)[1]
    return dt.date(year, mon, 1), dt.date(year, mon, last_day)


@router.get(
    "/events",
    response_model=list[Event],
    summary="登録済みの日程一覧を取得",
    description=(
        "登録済みの日程を、日付・開始時刻の昇順で返します。"
        "`from` / `to` を指定すると、その期間(両端を含む)の日程だけを返します。"
        "`month`（YYYY-MM）を指定すると、不正な形式・存在しない月には 422 を返します。"
        "登録がなければ空の配列を返します。"
    ),
)
async def get_events(
    request: Request,
    from_date: dt.date | None = Query(
        None, alias="from", description="この日付以降(含む)", examples=["2026-12-01"]
    ),
    to_date: dt.date | None = Query(
        None, alias="to", description="この日付以前(含む)", examples=["2026-12-31"]
    ),
    month: str | None = Query(
        None, description="対象月 (YYYY-MM)", examples=["2026-12"]
    ),
) -> list[Event]:
    if from_date and to_date and from_date > to_date:
        raise HTTPException(status_code=422, detail="from は to 以前の日付にしてください")

    if month is not None:
        month_start, month_end = _parse_and_validate_month(month)
        # ※ month 指定時に from / to をどう扱うか、または専用の月次取得処理へ渡すかの仕様は未確認のため、
        # ここでは未指定の場合にその月の初日〜末日を範囲として設定しています。
        if from_date is None:
            from_date = month_start
        if to_date is None:
            to_date = month_end

    return await store.list_events(request.scope["env"], from_date, to_date)
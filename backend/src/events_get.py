"""GET /events(GET担当)。"""

import datetime as dt

from fastapi import APIRouter, HTTPException, Query, Request

import store
from schemas import Event

router = APIRouter(tags=["events"])


@router.get(
    "/events",
    response_model=list[Event],
    summary="登録済みの日程一覧を取得",
    description=(
        "登録済みの日程を、日付・開始時刻の昇順で返します。"
        "`from` / `to` を指定すると、その期間(両端を含む)の日程だけを返します。"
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
) -> list[Event]:
    if from_date and to_date and from_date > to_date:
        raise HTTPException(status_code=422, detail="from は to 以前の日付にしてください")

    return await store.list_events(request.scope["env"], from_date, to_date)
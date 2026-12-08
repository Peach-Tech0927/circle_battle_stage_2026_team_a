"""共有スキーマ(POST担当・GET担当で共通)。変更するときは相方に連絡する。"""

import datetime as dt

from pydantic import BaseModel, Field


class EventCreate(BaseModel):
    """POST /events で受け取る内容(入力チェックの追加はPOST担当)。"""

    title: str = Field(description="活動名", examples=["定例ミーティング"])
    date: dt.date = Field(description="開催日", examples=["2026-12-20"])
    start_time: dt.time = Field(description="開始時刻", examples=["13:00:00"])
    end_time: dt.time = Field(description="終了時刻", examples=["15:00:00"])


class Event(EventCreate):
    """GET /events が返す1件分。"""

    id: int = Field(description="登録された日程のID")
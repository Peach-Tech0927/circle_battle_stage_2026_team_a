"""共有スキーマ(POST担当・GET担当で共通)。変更するときは相方に連絡する。"""

import datetime as dt
from typing import Literal

from pydantic import BaseModel, Field

EventKind = Literal["activity", "event"]


def format_location(
    kind: EventKind,
    *,
    venue: str | int | None = None,
    room: str | None = None,
    location: str | None = None,
) -> str | None:
    """種別に応じた location 文字列を組み立てる。未設定の場合は None を返す。"""
    if kind == "activity":
        if venue is not None and room:
            return f"{venue}-{room}"
        return None

    if kind == "event":
        return location or None

    return None


class EventCreate(BaseModel):
    """POST /events で受け取る内容(入力チェックの追加はPOST担当)。"""

    title: str = Field(description="活動名", examples=["定例ミーティング"])
    date: dt.date = Field(description="開催日", examples=["2026-12-20"])
    start_time: dt.time = Field(description="開始時刻", examples=["13:00:00"])
    end_time: dt.time = Field(description="終了時刻", examples=["15:00:00"])
    # ※ POST入力・DBでの保持形式の実装は後回し


class Event(BaseModel):
    """GET /events が返す1件分。"""

    id: int = Field(description="登録された日程のID")
    title: str = Field(description="活動名", examples=["定例ミーティング"])
    date: dt.date = Field(description="開催日", examples=["2026-12-20"])
    start_time: dt.time = Field(description="開始時刻", examples=["13:00:00"])
    end_time: dt.time = Field(description="終了時刻", examples=["15:00:00"])
    kind: EventKind = Field(
        default="activity",
        description="活動種別（対面活動: activity / イベント: event）",
        examples=["activity"],
    )
    location: str | None = Field(
        default=None,
        description="会場情報。対面活動で教室設定ありは '{venue}-{room}'（例: '9-405'）、未設定は None。外部イベントは会場名（未設定は None）。",
        examples=["9-405"],
    )
import calendar
import datetime as dt
from dataclasses import dataclass

from schemas import Event, EventCreate


@dataclass
class MonthScheduleResponse:
    month: str
    items: list[Event]
    notes: list[str]  # 注記の型が決まっている場合は専用スキーマに変更してください


# 動作確認用のサンプル。POSTが完成したら削除する。
_events: list[Event] = [
    Event(
        id=1,
        title="定例ミーティング",
        date=dt.date(2026, 12, 20),
        start_time=dt.time(13, 0),
        end_time=dt.time(15, 0),
    ),
    Event(
        id=2,
        title="新歓イベント準備",
        date=dt.date(2026, 12, 13),
        start_time=dt.time(10, 0),
        end_time=dt.time(12, 0),
    ),
    Event(
        id=3,
        title="運営会議",
        date=dt.date(2026, 12, 20),
        start_time=dt.time(9, 30),
        end_time=dt.time(11, 0),
    ),
]

# 注記の動作確認用サンプル（該当月になければ空リストになる）
_notes_by_month: dict[str, list[str]] = {}


def _month_date_range_jst(month: str) -> tuple[dt.date, dt.date]:
    """YYYY-MM 文字列から、その月の初日と末日（JST暦日基準）を返す。"""
    year_str, month_str = month.split("-")
    year = int(year_str)
    mon = int(month_str)
    last_day = calendar.monthrange(year, mon)[1]
    return dt.date(year, mon, 1), dt.date(year, mon, last_day)


async def list_events_by_month(env, month: str) -> MonthScheduleResponse:
    """指定月（YYYY-MM、JST）の予定と注記を返す（メモリ版）。"""
    start_date, end_date = _month_date_range_jst(month)

    # ※メモリ版には「掲載済み」フラグがないため全件を対象としている。
    # D1接続時に「掲載済み」の絞り込み条件を追加する。
    matched = [
        e for e in _events if start_date <= e.date <= end_date
    ]
    sorted_items = sorted(matched, key=lambda e: (e.date, e.start_time))
    notes = list(_notes_by_month.get(month, []))

    return MonthScheduleResponse(
        month=month,
        items=sorted_items,
        notes=notes,
    )


async def add_event(env, data: EventCreate) -> Event:
    """日程を1件登録して返す。POST担当が実装する。"""
    raise NotImplementedError
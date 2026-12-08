"""日程の保存・取得をまとめるモジュール。今はメモリ、あとでD1に差し替える。

APIのコードはこのモジュールの関数だけを呼ぶ。
env は Workers のバインディング(env.DB)を受け取るための引数。
メモリ版では使わないが、D1に差し替えるときにAPI側を変えずに済むよう、最初から渡しておく。
"""

import datetime as dt

from schemas import Event, EventCreate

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


async def list_events(
    env,
    from_date: dt.date | None = None,
    to_date: dt.date | None = None,
) -> list[Event]:
    """登録済みの日程を、日付・開始時刻の昇順で返す。from_date / to_date は両端を含む。"""
    result = [
        e
        for e in _events
        if (from_date is None or e.date >= from_date)
        and (to_date is None or e.date <= to_date)
    ]
    return sorted(result, key=lambda e: (e.date, e.start_time))


async def add_event(env, data: EventCreate) -> Event:
    """日程を1件登録して返す。POST担当が実装する。"""
    raise NotImplementedError
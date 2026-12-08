-- 対面活動とイベントの予定。候補日時は schedule_candidates に置く。
CREATE TABLE schedules (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('activity', 'event')),
    title TEXT NOT NULL,
    official_event_url TEXT,
    created_at TEXT NOT NULL
);

-- 日時は RFC 3339 の文字列（例: 2027-01-16T14:00:00+09:00）で保存する。
CREATE TABLE schedule_candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    schedule_id TEXT NOT NULL REFERENCES schedules (id) ON DELETE CASCADE,
    starts_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    location TEXT NOT NULL
);

CREATE INDEX idx_schedule_candidates_schedule_id ON schedule_candidates (schedule_id);

-- 日時は固定桁の UTC 文字列、local_date は日本時間の YYYY-MM-DD で保存する。

CREATE TABLE organizers (
    id TEXT NOT NULL PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    access_scheduling INTEGER NOT NULL CHECK (access_scheduling IN (0, 1))
) STRICT;

CREATE TABLE scheduling_cycles (
    id TEXT NOT NULL PRIMARY KEY,
    target_month TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('collecting', 'processing', 'aggregated', 'no_match')),
    answer_deadline_at TEXT NOT NULL,
    decision_deadline_at TEXT NOT NULL
) STRICT;

CREATE TABLE scheduling_candidates (
    cycle_id TEXT NOT NULL,
    id TEXT NOT NULL,
    local_date TEXT NOT NULL,
    starts_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    location_json TEXT,
    PRIMARY KEY (cycle_id, id),
    UNIQUE (cycle_id, local_date),
    FOREIGN KEY (cycle_id) REFERENCES scheduling_cycles (id)
) STRICT;

CREATE TABLE scheduling_cycle_members (
    cycle_id TEXT NOT NULL,
    organizer_id TEXT NOT NULL,
    PRIMARY KEY (cycle_id, organizer_id),
    FOREIGN KEY (cycle_id) REFERENCES scheduling_cycles (id),
    FOREIGN KEY (organizer_id) REFERENCES organizers (id)
) STRICT;

CREATE TABLE scheduling_responses (
    cycle_id TEXT NOT NULL,
    organizer_id TEXT NOT NULL,
    submitted_at TEXT NOT NULL,
    PRIMARY KEY (cycle_id, organizer_id),
    FOREIGN KEY (cycle_id, organizer_id)
        REFERENCES scheduling_cycle_members (cycle_id, organizer_id)
) STRICT;

CREATE TABLE scheduling_response_choices (
    cycle_id TEXT NOT NULL,
    organizer_id TEXT NOT NULL,
    candidate_id TEXT NOT NULL,
    PRIMARY KEY (cycle_id, organizer_id, candidate_id),
    FOREIGN KEY (cycle_id, organizer_id)
        REFERENCES scheduling_responses (cycle_id, organizer_id),
    FOREIGN KEY (cycle_id, candidate_id)
        REFERENCES scheduling_candidates (cycle_id, id)
) STRICT;

CREATE TABLE scheduling_candidate_results (
    cycle_id TEXT NOT NULL,
    candidate_id TEXT NOT NULL,
    available_count INTEGER NOT NULL CHECK (available_count >= 0),
    PRIMARY KEY (cycle_id, candidate_id),
    FOREIGN KEY (cycle_id, candidate_id)
        REFERENCES scheduling_candidates (cycle_id, id)
) STRICT;

CREATE TABLE activities (
    id TEXT NOT NULL PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('activity', 'event')),
    title TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('confirmed', 'completed')),
    description TEXT,
    participant_note TEXT,
    location_json TEXT,
    official_event_url TEXT,
    cycle_id TEXT,
    candidate_id TEXT,
    UNIQUE (cycle_id, candidate_id),
    FOREIGN KEY (cycle_id, candidate_id)
        REFERENCES scheduling_candidate_results (cycle_id, candidate_id),
    -- 候補日への参照は対面活動だけが持ち、2列を組で指定する。
    CHECK (
        (cycle_id IS NULL AND candidate_id IS NULL)
        OR (kind = 'activity' AND cycle_id IS NOT NULL AND candidate_id IS NOT NULL)
    )
) STRICT;

CREATE TABLE activity_occurrences (
    id TEXT NOT NULL PRIMARY KEY,
    activity_id TEXT NOT NULL,
    local_date TEXT NOT NULL,
    starts_at TEXT,
    ends_at TEXT,
    FOREIGN KEY (activity_id) REFERENCES activities (id)
) STRICT;

CREATE TABLE calendar_notes (
    local_date TEXT NOT NULL,
    label TEXT NOT NULL,
    PRIMARY KEY (local_date, label)
) STRICT;

CREATE TABLE api_idempotency_keys (
    organizer_id TEXT NOT NULL,
    operation TEXT NOT NULL,
    "key" TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    response_status INTEGER NOT NULL,
    response_json TEXT NOT NULL,
    PRIMARY KEY (organizer_id, operation, "key"),
    FOREIGN KEY (organizer_id) REFERENCES organizers (id)
) STRICT;

CREATE TABLE calendar_event_syncs (
    occurrence_id TEXT NOT NULL PRIMARY KEY,
    status TEXT NOT NULL CHECK (status IN ('pending', 'registered', 'failed')),
    google_event_id TEXT NOT NULL UNIQUE,
    event_url TEXT,
    attempt_count INTEGER NOT NULL CHECK (attempt_count >= 0),
    next_attempt_at TEXT,
    FOREIGN KEY (occurrence_id) REFERENCES activity_occurrences (id)
) STRICT;

CREATE TABLE activity_notification_jobs (
    activity_id TEXT NOT NULL PRIMARY KEY,
    status TEXT NOT NULL CHECK (status IN ('pending', 'sent', 'failed')),
    attempt_count INTEGER NOT NULL CHECK (attempt_count >= 0),
    next_attempt_at TEXT,
    FOREIGN KEY (activity_id) REFERENCES activities (id)
) STRICT;

CREATE INDEX idx_activity_occurrences_date_activity
    ON activity_occurrences (local_date, activity_id);

CREATE INDEX idx_activity_occurrences_activity_date
    ON activity_occurrences (activity_id, local_date);

CREATE INDEX idx_scheduling_response_choices_cycle_candidate
    ON scheduling_response_choices (cycle_id, candidate_id);

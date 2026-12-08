from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, HttpUrl, model_validator

router = APIRouter(prefix="/api/schedules", tags=["schedules"])


class CandidateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    starts_at: AwareDatetime = Field(description="開始日時（RFC 3339）", examples=["2027-01-16T14:00:00+09:00"])
    ends_at: AwareDatetime = Field(description="終了日時（RFC 3339）", examples=["2027-01-16T16:00:00+09:00"])
    location: str = Field(min_length=1, max_length=100, examples=["9号館 405号室"])

    @model_validator(mode="after")
    def check_order(self) -> "CandidateIn":
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at は starts_at より後にしてください")
        return self


class ActivityIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["activity"]
    title: str = Field(min_length=1, max_length=100, examples=["対面活動"])
    candidates: list[CandidateIn] = Field(min_length=1)


class EventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["event"]
    title: str = Field(min_length=1, max_length=100, examples=["ハッカソン"])
    official_event_url: HttpUrl | None = None
    candidates: list[CandidateIn] = Field(min_length=1)


ScheduleIn = Annotated[ActivityIn | EventIn, Field(discriminator="kind")]


class CandidateOut(BaseModel):
    starts_at: str
    ends_at: str
    location: str


class ScheduleOut(BaseModel):
    id: str
    kind: Literal["activity", "event"]
    title: str
    official_event_url: str | None
    candidates: list[CandidateOut]
    created_at: str


@router.post("", status_code=201, response_model=ScheduleOut)
async def create_schedule(body: ScheduleIn, request: Request) -> ScheduleOut:
    db = request.scope["env"].DB
    schedule_id = str(uuid4())
    created_at = datetime.now(UTC).isoformat(timespec="seconds")
    url = str(body.official_event_url) if isinstance(body, EventIn) and body.official_event_url else None
    candidates = [
        CandidateOut(
            starts_at=c.starts_at.isoformat(),
            ends_at=c.ends_at.isoformat(),
            location=c.location,
        )
        for c in body.candidates
    ]

    statements = [
        db.prepare(
            "INSERT INTO schedules (id, kind, title, official_event_url, created_at) VALUES (?, ?, ?, ?, ?)"
        ).bind(schedule_id, body.kind, body.title, url, created_at)
    ]
    statements += [
        db.prepare(
            "INSERT INTO schedule_candidates (schedule_id, starts_at, ends_at, location) VALUES (?, ?, ?, ?)"
        ).bind(schedule_id, c.starts_at, c.ends_at, c.location)
        for c in candidates
    ]

    try:
        # batch は1つのトランザクションで実行されるため、予定と候補は全部入るか全部入らないかのどちらかになる。
        await db.batch(statements)
    except Exception:
        raise HTTPException(status_code=503, detail="D1 write failed") from None

    return ScheduleOut(
        id=schedule_id,
        kind=body.kind,
        title=body.title,
        official_event_url=url,
        candidates=candidates,
        created_at=created_at,
    )

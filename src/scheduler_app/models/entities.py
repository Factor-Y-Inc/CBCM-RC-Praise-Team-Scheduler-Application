from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class AvailabilityStatus(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"


class AvailabilitySource(str, Enum):
    CALENDAR_SYNC = "calendar_sync"
    MANUAL_OVERRIDE = "manual_override"


class AssignmentSource(str, Enum):
    MANUAL = "manual"
    AUTO = "auto"
    SWAPPED = "swapped"


class AvailabilityConflict(str, Enum):
    NONE = "none"
    ASSIGNED_WHILE_UNAVAILABLE = "assigned_while_unavailable"


class Person(BaseModel):
    person_id: str
    display_name: str
    chinese_name: str = ""
    email: str
    status: str = "active"
    default_team_ids: list[str] = Field(default_factory=list)
    role_eligibility: list[str] = Field(default_factory=list)
    preferred_service_types: list[str] = Field(default_factory=list)
    notes: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip()
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("email must be a valid address")
        return value.lower()


class Role(BaseModel):
    role_id: str
    role_name: str
    role_name_zh: str = ""
    category: str = "default"
    min_people: int = 0
    max_people: int = 1
    column_order: int
    active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Team(BaseModel):
    team_id: str
    team_name: str
    team_name_zh: str = ""
    active: bool = True
    member_person_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class SongItem(BaseModel):
    title: str
    title_zh: str = ""
    highlight_segments: list[dict[str, Any]] = Field(default_factory=list)
    order_index: int = 0


class Service(BaseModel):
    service_id: str
    service_date: date
    service_type: str = "sunday"
    month_key: str
    quarter_key: str
    quarter_label: str
    theme: str = ""
    song_items: list[SongItem] = Field(default_factory=list)
    notes: str = ""
    locked: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Availability(BaseModel):
    availability_id: str
    service_id: str
    quarter_key: str
    person_id: str
    status: AvailabilityStatus
    source: AvailabilitySource
    sync_batch_id: str = ""
    reasons: str = ""
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Assignment(BaseModel):
    assignment_id: str
    service_id: str
    quarter_key: str
    role_id: str
    person_id: str
    position_index: int = 0
    source: AssignmentSource = AssignmentSource.MANUAL
    baseline_sync_batch_id: str = ""
    override_reason: str = ""
    availability_conflict: AvailabilityConflict = AvailabilityConflict.NONE
    notes: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AssignmentChange(BaseModel):
    change_id: str
    changed_at: datetime = Field(default_factory=datetime.utcnow)
    changed_by: str = "system"
    service_id: str
    quarter_key: str
    action_type: str
    before_assignment: dict[str, Any] | list[dict[str, Any]] | None = None
    after_assignment: dict[str, Any] | list[dict[str, Any]] | None = None
    reason: str = ""
    affected_sync_batch_id: str = ""

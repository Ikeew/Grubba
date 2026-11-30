from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


# ── filters (plain dataclasses passed endpoint → service → repository) ───────

@dataclass
class ActivityFilters:
    date_from: date | None = None
    date_to: date | None = None
    user_ids: list[uuid.UUID] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    entity_types: list[str] = field(default_factory=list)
    record_types: list[str] = field(default_factory=list)
    client_id: uuid.UUID | None = None
    record_id: uuid.UUID | None = None
    field_name: str | None = None
    search: str | None = None
    sort: str = "desc"
    # resolved by the service (timezone-aware, end exclusive)
    start: datetime | None = None
    end: datetime | None = None


@dataclass
class RecordFilters:
    record_types: list[str] = field(default_factory=list)
    statuses: list[str] = field(default_factory=list)
    situation: str | None = None  # open | completed | cancelled
    client_id: uuid.UUID | None = None
    collaborator_id: uuid.UUID | None = None
    port_id: uuid.UUID | None = None
    billing_completed: bool | None = None
    search: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    created_from: date | None = None
    created_to: date | None = None
    completed_from: date | None = None
    completed_to: date | None = None
    sort_by: str = "created_at"
    sort_dir: str = "desc"
    # resolved by the service
    created_start: datetime | None = None
    created_end: datetime | None = None
    completed_start: datetime | None = None
    completed_end: datetime | None = None


@dataclass
class ProductivityFilters:
    date_from: date | None = None
    date_to: date | None = None
    user_ids: list[uuid.UUID] = field(default_factory=list)
    record_types: list[str] = field(default_factory=list)
    include_inactive: bool = False
    start: datetime | None = None
    end: datetime | None = None


# ── responses ────────────────────────────────────────────────────────────────

class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    user_id: uuid.UUID | None
    user_name: str | None
    action: str
    entity_type: str
    entity_id: uuid.UUID | None
    entity_label: str | None
    record_type: str | None
    record_id: uuid.UUID | None
    record_reference: str | None
    client_id: uuid.UUID | None
    client_name: str | None
    field_name: str | None
    old_value: str | None
    new_value: str | None
    description: str | None
    ip_address: str | None
    record_exists: bool = False


class CountItem(BaseModel):
    key: str
    label: str | None = None
    count: int


class DayCount(BaseModel):
    day: date
    count: int


class ActivitySummary(BaseModel):
    total: int
    unique_users: int
    by_action: list[CountItem]
    by_entity: list[CountItem]
    by_user: list[CountItem]
    by_day: list[DayCount]
    fields: list[str]


class RecordRow(BaseModel):
    record_type: str
    id: uuid.UUID
    reference: str | None
    client_id: uuid.UUID | None
    client_name: str | None
    collaborator_id: uuid.UUID | None
    collaborator_name: str | None
    port_name: str | None
    status: str
    modality: str | None
    vessel: str | None
    shipping_company: str | None
    date: date | None
    created_at: datetime
    completed_at: datetime | None
    billing_completed: bool
    days_open: int | None


class StatusCount(BaseModel):
    record_type: str
    status: str
    count: int


class RecordSummary(BaseModel):
    total: int
    open: int
    completed: int
    cancelled: int
    billing_pending: int
    avg_completion_days: float | None
    by_type: list[CountItem]
    by_status: list[StatusCount]
    top_clients: list[CountItem]
    by_collaborator: list[CountItem]


class ProductivityRow(BaseModel):
    user_id: uuid.UUID
    user_name: str
    role: str
    is_active: bool
    created: int = 0
    created_by_type: dict[str, int] = {}
    completed: int = 0
    completed_by_type: dict[str, int] = {}
    open_now: int = 0
    billing_pending: int = 0
    avg_completion_days: float | None = None
    changes: int = 0
    status_changes: int = 0
    notes: int = 0
    files: int = 0
    deletions: int = 0
    logins: int = 0
    last_login: datetime | None = None
    last_activity: datetime | None = None


class ProductivityReport(BaseModel):
    rows: list[ProductivityRow]
    totals: ProductivityRow

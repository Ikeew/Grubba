from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from app.dependencies.auth import AdminUser
from app.dependencies.db import DbSession
from app.models.audit_log import AuditAction, AuditEntity
from app.repositories.audit_log import AuditLogRepository
from app.repositories.report import ReportRepository
from app.schemas.common import PaginatedResponse
from app.schemas.report import (
    ActivityFilters,
    ActivitySummary,
    AuditLogResponse,
    ProductivityFilters,
    ProductivityReport,
    RecordFilters,
    RecordRow,
    RecordSummary,
)
from app.services.report import REPORT_TZ, ReportService
from app.utils.excel import XLSX_MEDIA_TYPE
from app.utils.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/reports", tags=["reports"])

Pagination = Annotated[PaginationParams, Depends(get_pagination)]
RecordTypeParam = Literal["export", "import", "deconsolidation"]


def _service(db: DbSession) -> ReportService:
    return ReportService(AuditLogRepository(db), ReportRepository(db))


def _xlsx(content: bytes, prefix: str) -> Response:
    stamp = datetime.now(REPORT_TZ).strftime("%Y%m%d-%H%M")
    return Response(
        content=content,
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{prefix}-{stamp}.xlsx"'},
    )


# ── filter dependencies ──────────────────────────────────────────────────────

def activity_filters(
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
    user_id: Annotated[list[UUID] | None, Query()] = None,
    action: Annotated[list[AuditAction] | None, Query()] = None,
    entity_type: Annotated[list[AuditEntity] | None, Query()] = None,
    record_type: Annotated[list[RecordTypeParam] | None, Query()] = None,
    client_id: Annotated[UUID | None, Query()] = None,
    record_id: Annotated[UUID | None, Query()] = None,
    field_name: Annotated[str | None, Query(max_length=100)] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    sort: Annotated[Literal["asc", "desc"], Query()] = "desc",
) -> ActivityFilters:
    return ActivityFilters(
        date_from=date_from,
        date_to=date_to,
        user_ids=user_id or [],
        actions=[a.value for a in action or []],
        entity_types=[e.value for e in entity_type or []],
        record_types=list(record_type or []),
        client_id=client_id,
        record_id=record_id,
        field_name=field_name or None,
        search=search or None,
        sort=sort,
    )


def record_filters(
    record_type: Annotated[list[RecordTypeParam] | None, Query()] = None,
    status: Annotated[list[str] | None, Query()] = None,
    situation: Annotated[Literal["open", "completed", "cancelled"] | None, Query()] = None,
    client_id: Annotated[UUID | None, Query()] = None,
    collaborator_id: Annotated[UUID | None, Query()] = None,
    port_id: Annotated[UUID | None, Query()] = None,
    billing_completed: Annotated[bool | None, Query()] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
    created_from: Annotated[date | None, Query()] = None,
    created_to: Annotated[date | None, Query()] = None,
    completed_from: Annotated[date | None, Query()] = None,
    completed_to: Annotated[date | None, Query()] = None,
    sort_by: Annotated[
        Literal["created_at", "completed_at", "reference", "client_name", "collaborator_name", "status", "date", "record_type"],
        Query(),
    ] = "created_at",
    sort_dir: Annotated[Literal["asc", "desc"], Query()] = "desc",
) -> RecordFilters:
    return RecordFilters(
        record_types=list(record_type or []),
        statuses=status or [],
        situation=situation,
        client_id=client_id,
        collaborator_id=collaborator_id,
        port_id=port_id,
        billing_completed=billing_completed,
        search=search or None,
        date_from=date_from, date_to=date_to,
        created_from=created_from, created_to=created_to,
        completed_from=completed_from, completed_to=completed_to,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )


def productivity_filters(
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
    user_id: Annotated[list[UUID] | None, Query()] = None,
    record_type: Annotated[list[RecordTypeParam] | None, Query()] = None,
    include_inactive: Annotated[bool, Query()] = False,
) -> ProductivityFilters:
    return ProductivityFilters(
        date_from=date_from,
        date_to=date_to,
        user_ids=user_id or [],
        record_types=list(record_type or []),
        include_inactive=include_inactive,
    )


ActivityF = Annotated[ActivityFilters, Depends(activity_filters)]
RecordF = Annotated[RecordFilters, Depends(record_filters)]
ProductivityF = Annotated[ProductivityFilters, Depends(productivity_filters)]


# ── activity / audit ─────────────────────────────────────────────────────────

@router.get("/activity", response_model=PaginatedResponse[AuditLogResponse], summary="System activity log (admin)")
def list_activity(db: DbSession, _: AdminUser, pagination: Pagination, filters: ActivityF):
    return _service(db).list_activity(filters, pagination)


@router.get("/activity/summary", response_model=ActivitySummary, summary="Activity totals (admin)")
def activity_summary(db: DbSession, _: AdminUser, filters: ActivityF) -> ActivitySummary:
    return _service(db).activity_summary(filters)


@router.get("/activity/export", summary="Export activity log to Excel (admin)")
def export_activity(db: DbSession, _: AdminUser, filters: ActivityF) -> Response:
    return _xlsx(_service(db).export_activity(filters), "relatorio-atividades")


# ── fichas ───────────────────────────────────────────────────────────────────

@router.get("/records", response_model=PaginatedResponse[RecordRow], summary="Unified fichas report (admin)")
def list_records(db: DbSession, _: AdminUser, pagination: Pagination, filters: RecordF):
    return _service(db).list_records(filters, pagination)


@router.get("/records/summary", response_model=RecordSummary, summary="Fichas totals (admin)")
def records_summary(db: DbSession, _: AdminUser, filters: RecordF) -> RecordSummary:
    return _service(db).records_summary(filters)


@router.get("/records/export", summary="Export fichas report to Excel (admin)")
def export_records(db: DbSession, _: AdminUser, filters: RecordF) -> Response:
    return _xlsx(_service(db).export_records(filters), "relatorio-fichas")


# ── productivity ─────────────────────────────────────────────────────────────

@router.get("/productivity", response_model=ProductivityReport, summary="Per-collaborator productivity (admin)")
def productivity(db: DbSession, _: AdminUser, filters: ProductivityF) -> ProductivityReport:
    return _service(db).productivity(filters)


@router.get("/productivity/export", summary="Export productivity report to Excel (admin)")
def export_productivity(db: DbSession, _: AdminUser, filters: ProductivityF) -> Response:
    return _xlsx(_service(db).export_productivity(filters), "relatorio-produtividade")

"""Read-only queries spanning the three ficha tables (export / import / deconsolidation)."""
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    ColumnElement,
    Date,
    DateTime,
    Select,
    String,
    and_,
    case,
    cast,
    extract,
    func,
    literal,
    null,
    or_,
    select,
    union_all,
)
from sqlalchemy.orm import Session, aliased, joinedload

from app.models.client import Client
from app.models.deconsolidation_record import DeconsolidationRecord
from app.models.export_record import ExportRecord
from app.models.import_record import ImportRecord
from app.models.port import Port
from app.models.user import User
from app.schemas.report import RecordFilters

RECORD_MODELS: dict[str, type] = {
    "export": ExportRecord,
    "import": ImportRecord,
    "deconsolidation": DeconsolidationRecord,
}

CLOSED_STATUSES = ("completed", "cancelled")

SORTABLE = {"created_at", "completed_at", "reference", "client_name", "collaborator_name", "status", "date", "record_type"}


def _str(col: Any) -> Any:
    return cast(col, String)


class ReportRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ── unified fichas query ─────────────────────────────────────────────────

    def _types(self, f: RecordFilters) -> list[str]:
        types = [t for t in (f.record_types or RECORD_MODELS.keys()) if t in RECORD_MODELS]
        if f.port_id is not None:
            # Deconsolidation records have no port
            types = [t for t in types if hasattr(RECORD_MODELS[t], "port_id")]
        return types

    @staticmethod
    def _conditions(model: Any, f: RecordFilters) -> list[ColumnElement[bool]]:
        conds: list[ColumnElement[bool]] = []
        status = _str(model.status)
        if f.statuses:
            conds.append(status.in_(f.statuses))
        if f.situation == "open":
            conds.append(status.notin_(CLOSED_STATUSES))
        elif f.situation in CLOSED_STATUSES:
            conds.append(status == f.situation)
        if f.client_id is not None:
            conds.append(model.client_id == f.client_id)
        if f.collaborator_id is not None:
            conds.append(model.collaborator_id == f.collaborator_id)
        if f.port_id is not None:
            conds.append(model.port_id == f.port_id)
        if f.billing_completed is not None:
            conds.append(model.billing_completed.is_(f.billing_completed))
        if f.date_from is not None:
            conds.append(model.date >= f.date_from)
        if f.date_to is not None:
            conds.append(model.date <= f.date_to)
        if f.created_start is not None:
            conds.append(model.created_at >= f.created_start)
        if f.created_end is not None:
            conds.append(model.created_at < f.created_end)
        if f.completed_start is not None:
            conds.append(model.completed_at >= f.completed_start)
        if f.completed_end is not None:
            conds.append(model.completed_at < f.completed_end)
        return conds

    def _select_for(self, type_name: str, f: RecordFilters) -> Select:
        model = RECORD_MODELS[type_name]
        collaborator = aliased(User)
        has_port = hasattr(model, "port_id")
        stmt = select(
            literal(type_name, String).label("record_type"),
            model.id.label("id"),
            model.reference.label("reference"),
            model.client_id.label("client_id"),
            Client.name.label("client_name"),
            model.collaborator_id.label("collaborator_id"),
            collaborator.full_name.label("collaborator_name"),
            (Port.name if has_port else cast(null(), String)).label("port_name"),
            _str(model.status).label("status"),
            (_str(model.modality) if hasattr(model, "modality") else cast(null(), String)).label("modality"),
            (model.vessel if hasattr(model, "vessel") else cast(null(), String)).label("vessel"),
            model.shipping_company.label("shipping_company"),
            cast(model.date, Date).label("date"),
            cast(model.created_at, DateTime(timezone=True)).label("created_at"),
            cast(model.completed_at, DateTime(timezone=True)).label("completed_at"),
            model.billing_completed.label("billing_completed"),
        ).select_from(model)
        stmt = stmt.outerjoin(Client, Client.id == model.client_id)
        stmt = stmt.outerjoin(collaborator, collaborator.id == model.collaborator_id)
        if has_port:
            stmt = stmt.outerjoin(Port, Port.id == model.port_id)
        conds = self._conditions(model, f)
        if f.search:
            term = f"%{f.search.strip()}%"
            conds.append(or_(model.reference.ilike(term), Client.name.ilike(term)))
        if conds:
            stmt = stmt.where(and_(*conds))
        return stmt

    def _union(self, f: RecordFilters):  # type: ignore[no-untyped-def]
        types = self._types(f)
        if not types:
            return None
        selects = [self._select_for(t, f) for t in types]
        return (union_all(*selects) if len(selects) > 1 else selects[0]).subquery("fichas")

    def count_records(self, f: RecordFilters) -> int:
        sub = self._union(f)
        if sub is None:
            return 0
        return self.db.scalar(select(func.count()).select_from(sub)) or 0

    def list_records(self, f: RecordFilters, *, offset: int = 0, limit: int | None = 50) -> list[Any]:
        sub = self._union(f)
        if sub is None:
            return []
        col = sub.c[f.sort_by] if f.sort_by in SORTABLE else sub.c.created_at
        order = col.asc().nulls_last() if f.sort_dir == "asc" else col.desc().nulls_last()
        stmt = select(sub).order_by(order, sub.c.id).offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.db.execute(stmt).mappings().all())

    # ── summaries ────────────────────────────────────────────────────────────

    def record_totals(self, f: RecordFilters) -> dict[str, Any]:
        sub = self._union(f)
        empty = {"total": 0, "open": 0, "completed": 0, "cancelled": 0, "billing_pending": 0, "avg_seconds": None}
        if sub is None:
            return empty
        is_completed = sub.c.status == "completed"
        stmt = select(
            func.count(),
            func.count().filter(sub.c.status.notin_(CLOSED_STATUSES)),
            func.count().filter(is_completed),
            func.count().filter(sub.c.status == "cancelled"),
            func.count().filter(and_(is_completed, sub.c.billing_completed.is_(False))),
            func.avg(extract("epoch", sub.c.completed_at - sub.c.created_at)).filter(
                and_(is_completed, sub.c.completed_at.is_not(None))
            ),
        ).select_from(sub)
        row = self.db.execute(stmt).one()
        return dict(zip(empty.keys(), row))

    def group_records(self, f: RecordFilters, *cols: str, limit: int | None = None) -> list[tuple]:
        sub = self._union(f)
        if sub is None:
            return []
        columns = [sub.c[c] for c in cols]
        stmt = select(*columns, func.count()).group_by(*columns).order_by(func.count().desc())
        if limit:
            stmt = stmt.limit(limit)
        return [tuple(r) for r in self.db.execute(stmt).all()]

    # ── full rows for the detailed Excel sheets ──────────────────────────────

    def list_full(self, type_name: str, f: RecordFilters, limit: int) -> list[Any]:
        if type_name not in self._types(f):
            return []
        model = RECORD_MODELS[type_name]
        options = [joinedload(model.client), joinedload(model.collaborator)]
        if hasattr(model, "port"):
            options.append(joinedload(model.port))
        stmt = select(model).options(*options).outerjoin(Client, Client.id == model.client_id)
        conds = self._conditions(model, f)
        if f.search:
            term = f"%{f.search.strip()}%"
            conds.append(or_(model.reference.ilike(term), Client.name.ilike(term)))
        if conds:
            stmt = stmt.where(and_(*conds))
        stmt = stmt.order_by(model.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).unique().all())

    def existing_ids(self, type_name: str, ids: set[uuid.UUID]) -> set[uuid.UUID]:
        model = RECORD_MODELS.get(type_name)
        if model is None or not ids:
            return set()
        return set(self.db.scalars(select(model.id).where(model.id.in_(ids))).all())

    # ── productivity ─────────────────────────────────────────────────────────

    def productivity_stats(
        self, types: list[str], start: datetime | None, end: datetime | None
    ) -> list[tuple]:
        """Per (collaborator_id, record_type): created/completed in period, open now,
        billing pending, completion seconds sum + count for the period."""
        selects = []
        for t in types:
            m = RECORD_MODELS[t]
            selects.append(select(
                literal(t, String).label("record_type"),
                m.collaborator_id.label("collaborator_id"),
                _str(m.status).label("status"),
                cast(m.created_at, DateTime(timezone=True)).label("created_at"),
                cast(m.completed_at, DateTime(timezone=True)).label("completed_at"),
                m.billing_completed.label("billing_completed"),
            ).where(m.collaborator_id.is_not(None)))
        if not selects:
            return []
        sub = (union_all(*selects) if len(selects) > 1 else selects[0]).subquery("p")

        def in_period(col: Any) -> ColumnElement[bool]:
            conds = [col.is_not(None)]
            if start is not None:
                conds.append(col >= start)
            if end is not None:
                conds.append(col < end)
            return and_(*conds)

        completed_in_period = and_(sub.c.status == "completed", in_period(sub.c.completed_at))
        stmt = select(
            sub.c.collaborator_id,
            sub.c.record_type,
            func.count().filter(in_period(sub.c.created_at)),
            func.count().filter(completed_in_period),
            func.count().filter(sub.c.status.notin_(CLOSED_STATUSES)),
            func.count().filter(and_(sub.c.status == "completed", sub.c.billing_completed.is_(False))),
            func.sum(case(
                (completed_in_period, extract("epoch", sub.c.completed_at - sub.c.created_at)),
                else_=0,
            )),
        ).group_by(sub.c.collaborator_id, sub.c.record_type)
        return [tuple(r) for r in self.db.execute(stmt).all()]

    def users(self, user_ids: list[uuid.UUID], include_inactive: bool) -> list[User]:
        stmt = select(User).order_by(User.full_name)
        if user_ids:
            stmt = stmt.where(User.id.in_(user_ids))
        elif not include_inactive:
            stmt = stmt.where(User.is_active.is_(True))
        return list(self.db.scalars(stmt).all())

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, Select, and_, distinct, func, or_, select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.repositories.base import BaseRepository
from app.schemas.report import ActivityFilters


class AuditLogRepository(BaseRepository[AuditLog]):
    model = AuditLog

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    # ── filtering ────────────────────────────────────────────────────────────

    @staticmethod
    def _conditions(f: ActivityFilters) -> list[ColumnElement[bool]]:
        conds: list[ColumnElement[bool]] = []
        if f.start is not None:
            conds.append(AuditLog.created_at >= f.start)
        if f.end is not None:
            conds.append(AuditLog.created_at < f.end)
        if f.user_ids:
            conds.append(AuditLog.user_id.in_(f.user_ids))
        if f.actions:
            conds.append(AuditLog.action.in_(f.actions))
        if f.entity_types:
            conds.append(AuditLog.entity_type.in_(f.entity_types))
        if f.record_types:
            conds.append(AuditLog.record_type.in_(f.record_types))
        if f.client_id is not None:
            conds.append(AuditLog.client_id == f.client_id)
        if f.record_id is not None:
            conds.append(or_(AuditLog.record_id == f.record_id, AuditLog.entity_id == f.record_id))
        if f.field_name:
            conds.append(AuditLog.field_name == f.field_name)
        if f.search:
            term = f"%{f.search.strip()}%"
            conds.append(or_(
                AuditLog.entity_label.ilike(term),
                AuditLog.record_reference.ilike(term),
                AuditLog.client_name.ilike(term),
                AuditLog.user_name.ilike(term),
                AuditLog.old_value.ilike(term),
                AuditLog.new_value.ilike(term),
                AuditLog.description.ilike(term),
                AuditLog.ip_address.ilike(term),
            ))
        return conds

    def _where(self, stmt: Select, f: ActivityFilters) -> Select:
        conds = self._conditions(f)
        return stmt.where(and_(*conds)) if conds else stmt

    # ── listing ──────────────────────────────────────────────────────────────

    def count_filtered(self, f: ActivityFilters) -> int:
        stmt = self._where(select(func.count()).select_from(AuditLog), f)
        return self.db.scalar(stmt) or 0

    def list_filtered(self, f: ActivityFilters, *, offset: int = 0, limit: int | None = 50) -> list[AuditLog]:
        order = AuditLog.created_at.asc() if f.sort == "asc" else AuditLog.created_at.desc()
        stmt = self._where(select(AuditLog), f).order_by(order, AuditLog.id).offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.db.scalars(stmt).all())

    # ── aggregations ─────────────────────────────────────────────────────────

    def count_by(self, column: Any, f: ActivityFilters) -> list[tuple[str, int]]:
        stmt = self._where(select(column, func.count()).select_from(AuditLog), f)
        stmt = stmt.group_by(column).order_by(func.count().desc())
        return [(k, c) for k, c in self.db.execute(stmt).all() if k is not None]

    def count_by_user(self, f: ActivityFilters, limit: int = 15) -> list[tuple[uuid.UUID | None, str | None, int]]:
        stmt = self._where(
            select(AuditLog.user_id, func.max(AuditLog.user_name), func.count()).select_from(AuditLog), f
        )
        stmt = stmt.group_by(AuditLog.user_id).order_by(func.count().desc()).limit(limit)
        return [tuple(r) for r in self.db.execute(stmt).all()]  # type: ignore[misc]

    def count_by_day(self, f: ActivityFilters, tz_name: str) -> list[tuple[Any, int]]:
        day = func.date(func.timezone(tz_name, AuditLog.created_at))
        stmt = self._where(select(day, func.count()).select_from(AuditLog), f)
        stmt = stmt.group_by(day).order_by(day)
        return [tuple(r) for r in self.db.execute(stmt).all()]  # type: ignore[misc]

    def unique_users(self, f: ActivityFilters) -> int:
        stmt = self._where(select(func.count(distinct(AuditLog.user_id))).select_from(AuditLog), f)
        return self.db.scalar(stmt) or 0

    def distinct_fields(self) -> list[str]:
        stmt = (
            select(AuditLog.field_name)
            .where(AuditLog.field_name.is_not(None))
            .distinct()
            .order_by(AuditLog.field_name)
        )
        return [r for r in self.db.scalars(stmt).all() if r]

    def per_user_activity(
        self, start: datetime | None, end: datetime | None
    ) -> list[tuple[uuid.UUID, str, str, int]]:
        """(user_id, action, entity_type, count) within the period."""
        conds = [AuditLog.user_id.is_not(None)]
        if start is not None:
            conds.append(AuditLog.created_at >= start)
        if end is not None:
            conds.append(AuditLog.created_at < end)
        stmt = (
            select(AuditLog.user_id, AuditLog.action, AuditLog.entity_type, func.count())
            .where(and_(*conds))
            .group_by(AuditLog.user_id, AuditLog.action, AuditLog.entity_type)
        )
        return [tuple(r) for r in self.db.execute(stmt).all()]  # type: ignore[misc]

    def last_seen(self) -> dict[uuid.UUID, tuple[datetime | None, datetime | None]]:
        """user_id → (last login, last activity of any kind), all-time."""
        last_login = func.max(AuditLog.created_at).filter(AuditLog.action == "login")
        stmt = (
            select(AuditLog.user_id, last_login, func.max(AuditLog.created_at))
            .where(AuditLog.user_id.is_not(None))
            .group_by(AuditLog.user_id)
        )
        return {uid: (ll, la) for uid, ll, la in self.db.execute(stmt).all()}

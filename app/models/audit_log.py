import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base import UUIDPrimaryKeyMixin


class AuditAction(str, enum.Enum):
    create = "create"
    update = "update"
    status_change = "status_change"
    billing = "billing"
    delete = "delete"
    flag = "flag"
    login = "login"
    login_failed = "login_failed"
    password_change = "password_change"


class AuditEntity(str, enum.Enum):
    export = "export"
    import_ = "import"
    deconsolidation = "deconsolidation"
    client = "client"
    port = "port"
    user = "user"
    note = "note"
    file = "file"
    auth = "auth"


class AuditLog(UUIDPrimaryKeyMixin, Base):
    """
    Append-only, system-wide activity log used by the admin Reports page.

    Deliberately has NO foreign keys: rows must survive deletion of the entities
    they describe, so names/labels are denormalized at write time.
    """

    __tablename__ = "audit_logs"

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    user_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    action: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    entity_label: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Ficha (export/import/deconsolidation) the event relates to, if any
    record_type: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    record_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    record_reference: Mapped[str | None] = mapped_column(String(100), nullable=True)

    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    client_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    field_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    old_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)

    __table_args__ = (Index("ix_audit_logs_created_at_action", "created_at", "action"),)

    def __repr__(self) -> str:
        return f"<AuditLog {self.action} {self.entity_type} {self.entity_id}>"

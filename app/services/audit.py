"""
System-wide audit logging.

A ``before_flush`` listener on every SQLAlchemy ``Session`` turns ORM inserts,
updates and deletes of tracked models into ``AuditLog`` rows, in the same
transaction as the change itself (rolled-back operations leave no trace).

The acting user / IP are read from ``session.info`` — populated by the
``get_current_user`` dependency for every authenticated request.

Events that bypass the ORM unit of work (flags written with Core statements,
logins) are recorded explicitly through ``log_event`` / ``log_event_detached``.
"""
from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Callable

from sqlalchemy import event, inspect
from sqlalchemy.engine import Engine, Connection
from sqlalchemy.orm import Session

from app.models.audit_log import AuditAction, AuditEntity, AuditLog
from app.models.client import Client
from app.models.deconsolidation_file import DeconsolidationFile
from app.models.deconsolidation_record import DeconsolidationRecord
from app.models.export_file import ExportFile
from app.models.export_record import ExportRecord
from app.models.import_file import ImportFile
from app.models.import_record import ImportRecord
from app.models.note import Note
from app.models.port import Port
from app.models.user import User

AUDIT_USER_KEY = "audit_user"  # (user_id, full_name)
AUDIT_IP_KEY = "audit_ip"

SYSTEM_USER_NAME = "Sistema"

# Columns never reported as field changes
_IGNORED_FIELDS = {
    "id", "created_at", "updated_at", "hashed_password",
    "stored_filename", "file_path",
}

_RECORD_MODELS: dict[type, AuditEntity] = {
    ExportRecord: AuditEntity.export,
    ImportRecord: AuditEntity.import_,
    DeconsolidationRecord: AuditEntity.deconsolidation,
}

# Parent FK attribute name -> parent model, for notes and files
_PARENT_FKS: tuple[tuple[str, type], ...] = (
    ("export_record_id", ExportRecord),
    ("import_record_id", ImportRecord),
    ("deconsolidation_record_id", DeconsolidationRecord),
)

_MAX_VALUE_LEN = 2000


@dataclass
class _Context:
    entity_type: AuditEntity
    entity_label: str | None
    record_type: str | None = None
    record_id: uuid.UUID | None = None
    record_reference: str | None = None
    client_id: uuid.UUID | None = None
    client_name: str | None = None


# ── value formatting ──────────────────────────────────────────────────────────

def _fmt(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, enum.Enum):
        return str(value.value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (list, tuple, set)):
        return ", ".join(_fmt(v) or "" for v in value)
    text = str(value)
    return text if len(text) <= _MAX_VALUE_LEN else text[: _MAX_VALUE_LEN - 1] + "…"


def _fmt_field(session: Session, field: str, value: Any) -> str | None:
    """Like ``_fmt`` but resolves foreign keys to human-readable names."""
    if value is None:
        return None
    lookups: dict[str, tuple[type, Callable[[Any], str]]] = {
        "collaborator_id": (User, lambda u: u.full_name),
        "client_id": (Client, lambda c: c.name),
        "port_id": (Port, lambda p: p.name),
    }
    if field in lookups:
        model, label = lookups[field]
        obj = session.get(model, value)
        return label(obj) if obj is not None else str(value)
    return _fmt(value)


# ── entity context ────────────────────────────────────────────────────────────

def _record_ctx(session: Session, record: Any, entity: AuditEntity) -> _Context:
    client = session.get(Client, record.client_id) if record.client_id else None
    return _Context(
        entity_type=entity,
        entity_label=record.reference or "(sem referência)",
        record_type=entity.value,
        record_id=record.id,
        record_reference=record.reference,
        client_id=record.client_id,
        client_name=client.name if client else None,
    )


def _parent_ctx(session: Session, obj: Any, entity: AuditEntity, label: str | None) -> _Context:
    for fk, model in _PARENT_FKS:
        parent_id = getattr(obj, fk, None)
        if parent_id:
            parent = session.get(model, parent_id)
            if parent is not None:
                ctx = _record_ctx(session, parent, _RECORD_MODELS[model])
                ctx.entity_type = entity
                ctx.entity_label = label
                return ctx
            return _Context(entity, label, _RECORD_MODELS[model].value, parent_id)
    return _Context(entity, label)


def _context_for(session: Session, obj: Any) -> _Context | None:
    if type(obj) in _RECORD_MODELS:
        return _record_ctx(session, obj, _RECORD_MODELS[type(obj)])
    if isinstance(obj, Client):
        return _Context(AuditEntity.client, obj.name, client_id=obj.id, client_name=obj.name)
    if isinstance(obj, Port):
        return _Context(AuditEntity.port, obj.name)
    if isinstance(obj, User):
        return _Context(AuditEntity.user, f"{obj.full_name} <{obj.email}>")
    if isinstance(obj, Note):
        content = (obj.content or "").strip().replace("\n", " ")
        return _parent_ctx(session, obj, AuditEntity.note, content[:120] or "(nota)")
    if isinstance(obj, (ExportFile, ImportFile, DeconsolidationFile)):
        return _parent_ctx(session, obj, AuditEntity.file, obj.original_filename)
    return None


def _parent_being_deleted(session: Session, obj: Any) -> bool:
    """True for notes/files cascade-deleted together with their ficha."""
    for fk, model in _PARENT_FKS:
        parent_id = getattr(obj, fk, None)
        if parent_id:
            parent = session.get(model, parent_id)
            return parent is not None and parent in session.deleted
    return False


# ── row construction ──────────────────────────────────────────────────────────

def _actor(session: Session) -> tuple[uuid.UUID | None, str]:
    user = session.info.get(AUDIT_USER_KEY)
    if user:
        return user[0], user[1]
    return None, SYSTEM_USER_NAME


def _make_log(
    session: Session,
    ctx: _Context,
    entity_id: uuid.UUID | None,
    action: AuditAction,
    *,
    field_name: str | None = None,
    old_value: str | None = None,
    new_value: str | None = None,
    description: str | None = None,
) -> AuditLog:
    user_id, user_name = _actor(session)
    return AuditLog(
        id=uuid.uuid4(),
        user_id=user_id,
        user_name=user_name,
        action=action.value,
        entity_type=ctx.entity_type.value,
        entity_id=entity_id,
        entity_label=(ctx.entity_label or "")[:255] or None,
        record_type=ctx.record_type,
        record_id=ctx.record_id,
        record_reference=ctx.record_reference,
        client_id=ctx.client_id,
        client_name=ctx.client_name,
        field_name=field_name,
        old_value=old_value,
        new_value=new_value,
        description=description,
        ip_address=session.info.get(AUDIT_IP_KEY),
    )


_CREATE_DESCRIPTIONS = {
    AuditEntity.export: "Ficha de exportação criada",
    AuditEntity.import_: "Ficha de importação criada",
    AuditEntity.deconsolidation: "Ficha de desconsolidação criada",
    AuditEntity.client: "Cliente cadastrado",
    AuditEntity.port: "Porto cadastrado",
    AuditEntity.user: "Usuário cadastrado",
    AuditEntity.note: "Nota adicionada",
    AuditEntity.file: "Anexo enviado",
}
_DELETE_DESCRIPTIONS = {
    AuditEntity.export: "Ficha de exportação excluída",
    AuditEntity.import_: "Ficha de importação excluída",
    AuditEntity.deconsolidation: "Ficha de desconsolidação excluída",
    AuditEntity.client: "Cliente excluído",
    AuditEntity.port: "Porto excluído",
    AuditEntity.user: "Usuário excluído",
    AuditEntity.note: "Nota excluída",
    AuditEntity.file: "Anexo excluído",
}


def _logs_for_new(session: Session, obj: Any) -> list[AuditLog]:
    ctx = _context_for(session, obj)
    if ctx is None:
        return []
    if getattr(obj, "id", None) is None:
        # Python-side default only fires at INSERT time; we need the id now.
        obj.id = uuid.uuid4()
    if ctx.record_type and ctx.entity_type.value == ctx.record_type and ctx.record_id is None:
        ctx.record_id = obj.id
    new_value = None
    if isinstance(obj, Note):
        new_value = _fmt(obj.content)
    elif type(obj) in _RECORD_MODELS:
        new_value = _fmt(obj.status)
    return [
        _make_log(
            session, ctx, obj.id, AuditAction.create,
            field_name="status" if type(obj) in _RECORD_MODELS else None,
            new_value=new_value,
            description=_CREATE_DESCRIPTIONS.get(ctx.entity_type),
        )
    ]


def _logs_for_dirty(session: Session, obj: Any) -> list[AuditLog]:
    if not session.is_modified(obj, include_collections=False):
        return []
    ctx = _context_for(session, obj)
    if ctx is None:
        return []
    state = inspect(obj)
    logs: list[AuditLog] = []
    for attr in state.mapper.column_attrs:
        key = attr.key
        hist = state.attrs[key].history
        if not hist.has_changes():
            continue
        if key == "hashed_password":
            logs.append(_make_log(
                session, ctx, obj.id, AuditAction.password_change,
                description="Senha alterada",
            ))
            continue
        if key in _IGNORED_FIELDS:
            continue
        old_raw = hist.deleted[0] if hist.deleted else None
        new_raw = hist.added[0] if hist.added else None
        old_v = _fmt_field(session, key, old_raw)
        new_v = _fmt_field(session, key, new_raw)
        if old_v == new_v:
            continue
        if key == "status":
            action = AuditAction.status_change
        elif key == "billing_completed":
            action = AuditAction.billing
        else:
            action = AuditAction.update
        logs.append(_make_log(
            session, ctx, obj.id, action,
            field_name=key, old_value=old_v, new_value=new_v,
        ))
    return logs


def _logs_for_deleted(session: Session, obj: Any) -> list[AuditLog]:
    ctx = _context_for(session, obj)
    if ctx is None:
        return []
    if ctx.entity_type in (AuditEntity.note, AuditEntity.file) and _parent_being_deleted(session, obj):
        return []
    old_value = _fmt(obj.content) if isinstance(obj, Note) else None
    return [
        _make_log(
            session, ctx, obj.id, AuditAction.delete,
            old_value=old_value,
            description=_DELETE_DESCRIPTIONS.get(ctx.entity_type),
        )
    ]


@event.listens_for(Session, "before_flush")
def _audit_before_flush(session: Session, _flush_context: Any, _instances: Any) -> None:
    if session.info.get("audit_disabled"):
        return
    new, dirty, deleted = list(session.new), list(session.dirty), list(session.deleted)
    logs: list[AuditLog] = []
    with session.no_autoflush:
        for obj in new:
            logs.extend(_logs_for_new(session, obj))
        for obj in dirty:
            if obj in session.deleted:
                continue
            logs.extend(_logs_for_dirty(session, obj))
        for obj in deleted:
            logs.extend(_logs_for_deleted(session, obj))
    if logs:
        session.add_all(logs)


# ── explicit API ──────────────────────────────────────────────────────────────

def set_audit_actor(session: Session, user: User, ip_address: str | None = None) -> None:
    session.info[AUDIT_USER_KEY] = (user.id, user.full_name)
    if ip_address:
        session.info[AUDIT_IP_KEY] = ip_address


def log_record_flag(session: Session, record: Any, color: str | None) -> None:
    """Flags are written with Core statements, so they bypass the flush listener."""
    entity = _RECORD_MODELS[type(record)]
    ctx = _record_ctx(session, record, entity)
    session.add(_make_log(
        session, ctx, record.id, AuditAction.flag,
        field_name="flag", new_value=color,
        description=f"Flag {color} marcada" if color else "Flag removida",
    ))


def log_login(session: Session, user: User, ip_address: str | None) -> None:
    session.add(AuditLog(
        id=uuid.uuid4(),
        user_id=user.id,
        user_name=user.full_name,
        action=AuditAction.login.value,
        entity_type=AuditEntity.auth.value,
        entity_id=user.id,
        entity_label=f"{user.full_name} <{user.email}>",
        description="Login realizado",
        ip_address=ip_address,
    ))


def log_login_failed(
    bind: Engine | Connection, email: str, reason: str, user: User | None, ip_address: str | None
) -> None:
    """Failed logins raise → the request session rolls back, so write on a separate session."""
    with Session(bind=bind) as s:
        s.info["audit_disabled"] = True
        s.add(AuditLog(
            id=uuid.uuid4(),
            user_id=user.id if user else None,
            user_name=user.full_name if user else None,
            action=AuditAction.login_failed.value,
            entity_type=AuditEntity.auth.value,
            entity_id=user.id if user else None,
            entity_label=email[:255],
            description=reason,
            ip_address=ip_address,
        ))
        s.commit()

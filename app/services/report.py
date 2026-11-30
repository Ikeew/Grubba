from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import inspect as sa_inspect

from app.core.exceptions import ValidationError
from app.models.audit_log import AuditLog
from app.repositories.audit_log import AuditLogRepository
from app.repositories.report import RECORD_MODELS, ReportRepository
from app.schemas.common import PaginatedResponse
from app.schemas.report import (
    ActivityFilters,
    ActivitySummary,
    AuditLogResponse,
    CountItem,
    DayCount,
    ProductivityFilters,
    ProductivityReport,
    ProductivityRow,
    RecordFilters,
    RecordRow,
    RecordSummary,
    StatusCount,
)
from app.utils.excel import KeyValueSheet, Sheet, build_workbook
from app.utils.pagination import PaginationParams, paginate
from app.utils.report_labels import (
    ACTION_LABELS,
    ENTITY_LABELS,
    RECORD_TYPE_LABELS,
    STATUS_LABELS,
    field_label,
    value_label,
)

REPORT_TZ_NAME = "America/Sao_Paulo"
REPORT_TZ = ZoneInfo(REPORT_TZ_NAME)
EXPORT_ROW_LIMIT = 100_000

_SITUATION_LABELS = {"open": "Em aberto", "completed": "Concluídas", "cancelled": "Canceladas"}


def _day_start(d: date | None) -> datetime | None:
    return datetime.combine(d, time.min, tzinfo=REPORT_TZ) if d else None


def _day_end(d: date | None) -> datetime | None:
    """Exclusive upper bound: start of the following day."""
    return datetime.combine(d + timedelta(days=1), time.min, tzinfo=REPORT_TZ) if d else None


def _check_range(start: date | None, end: date | None, label: str) -> None:
    if start and end and start > end:
        raise ValidationError(f"Período inválido em '{label}': data inicial maior que a final")


def _fmt_date(d: date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else "—"


def _period_label(start: date | None, end: date | None) -> str:
    if not start and not end:
        return "Todo o período"
    return f"{_fmt_date(start)} a {_fmt_date(end)}"


class ReportService:
    def __init__(self, audit_repo: AuditLogRepository, report_repo: ReportRepository) -> None:
        self._audit = audit_repo
        self._reports = report_repo

    # ══ Activity ══════════════════════════════════════════════════════════════

    def _prepare_activity(self, f: ActivityFilters) -> ActivityFilters:
        _check_range(f.date_from, f.date_to, "período")
        f.start, f.end = _day_start(f.date_from), _day_end(f.date_to)
        return f

    def _with_existence(self, logs: list[AuditLog]) -> list[AuditLogResponse]:
        ids_by_type: dict[str, set[uuid.UUID]] = defaultdict(set)
        for log in logs:
            if log.record_type and log.record_id:
                ids_by_type[log.record_type].add(log.record_id)
        existing: set[uuid.UUID] = set()
        for t, ids in ids_by_type.items():
            existing |= self._reports.existing_ids(t, ids)
        out = []
        for log in logs:
            item = AuditLogResponse.model_validate(log)
            item.record_exists = bool(log.record_id and log.record_id in existing)
            out.append(item)
        return out

    def list_activity(self, f: ActivityFilters, pagination: PaginationParams) -> PaginatedResponse[AuditLogResponse]:
        f = self._prepare_activity(f)
        total = self._audit.count_filtered(f)
        logs = self._audit.list_filtered(f, offset=pagination.offset, limit=pagination.limit)
        return paginate(self._with_existence(logs), total, pagination)

    def activity_summary(self, f: ActivityFilters) -> ActivitySummary:
        f = self._prepare_activity(f)
        return ActivitySummary(
            total=self._audit.count_filtered(f),
            unique_users=self._audit.unique_users(f),
            by_action=[
                CountItem(key=k, label=ACTION_LABELS.get(k, k), count=c)
                for k, c in self._audit.count_by(AuditLog.action, f)
            ],
            by_entity=[
                CountItem(key=k, label=ENTITY_LABELS.get(k, k), count=c)
                for k, c in self._audit.count_by(AuditLog.entity_type, f)
            ],
            by_user=[
                CountItem(key=str(uid) if uid else "system", label=name or "Sistema", count=c)
                for uid, name, c in self._audit.count_by_user(f)
            ],
            by_day=[DayCount(day=d, count=c) for d, c in self._audit.count_by_day(f, REPORT_TZ_NAME)],
            fields=self._audit.distinct_fields(),
        )

    def export_activity(self, f: ActivityFilters) -> bytes:
        f = self._prepare_activity(f)
        logs = self._audit.list_filtered(f, offset=0, limit=EXPORT_ROW_LIMIT)
        headers = [
            "Data/Hora", "Usuário", "Ação", "Entidade", "Item", "Tipo de ficha", "Referência",
            "Cliente", "Campo", "Valor anterior", "Novo valor", "Descrição", "IP",
        ]
        rows = [
            [
                log.created_at,
                log.user_name or "Sistema",
                ACTION_LABELS.get(log.action, log.action),
                ENTITY_LABELS.get(log.entity_type, log.entity_type),
                log.entity_label,
                RECORD_TYPE_LABELS.get(log.record_type or "", log.record_type),
                log.record_reference,
                log.client_name,
                field_label(log.field_name),
                value_label(log.field_name, log.old_value),
                value_label(log.field_name, log.new_value),
                log.description,
                log.ip_address,
            ]
            for log in logs
        ]
        filters = self._activity_filter_items(f, len(rows))
        return build_workbook(
            [Sheet("Atividades", headers, rows), KeyValueSheet("Filtros", [("Filtros aplicados", filters)])],
            REPORT_TZ,
        )

    def _activity_filter_items(self, f: ActivityFilters, count: int) -> list[tuple[str, Any]]:
        users = {u.id: u.full_name for u in self._reports.users(f.user_ids, True)} if f.user_ids else {}
        return [
            ("Gerado em", datetime.now(timezone.utc)),
            ("Período", _period_label(f.date_from, f.date_to)),
            ("Usuários", ", ".join(users.get(u, str(u)) for u in f.user_ids) or "Todos"),
            ("Ações", ", ".join(ACTION_LABELS.get(a, a) for a in f.actions) or "Todas"),
            ("Entidades", ", ".join(ENTITY_LABELS.get(e, e) for e in f.entity_types) or "Todas"),
            ("Tipos de ficha", ", ".join(RECORD_TYPE_LABELS.get(t, t) for t in f.record_types) or "Todos"),
            ("Campo", field_label(f.field_name) or "Todos"),
            ("Busca", f.search or "—"),
            ("Linhas exportadas", count),
            ("Limite de linhas", EXPORT_ROW_LIMIT),
        ]

    # ══ Fichas ════════════════════════════════════════════════════════════════

    def _prepare_records(self, f: RecordFilters) -> RecordFilters:
        _check_range(f.date_from, f.date_to, "data da ficha")
        _check_range(f.created_from, f.created_to, "criação")
        _check_range(f.completed_from, f.completed_to, "conclusão")
        f.created_start, f.created_end = _day_start(f.created_from), _day_end(f.created_to)
        f.completed_start, f.completed_end = _day_start(f.completed_from), _day_end(f.completed_to)
        return f

    @staticmethod
    def _to_row(m: Any, now: datetime) -> RecordRow:
        end = m["completed_at"] or now
        days = (end - m["created_at"]).days if m["created_at"] else None
        return RecordRow(**dict(m), days_open=days)

    def list_records(self, f: RecordFilters, pagination: PaginationParams) -> PaginatedResponse[RecordRow]:
        f = self._prepare_records(f)
        total = self._reports.count_records(f)
        rows = self._reports.list_records(f, offset=pagination.offset, limit=pagination.limit)
        now = datetime.now(timezone.utc)
        return paginate([self._to_row(r, now) for r in rows], total, pagination)

    def records_summary(self, f: RecordFilters) -> RecordSummary:
        f = self._prepare_records(f)
        t = self._reports.record_totals(f)
        avg = t["avg_seconds"]
        return RecordSummary(
            total=t["total"], open=t["open"], completed=t["completed"], cancelled=t["cancelled"],
            billing_pending=t["billing_pending"],
            avg_completion_days=round(float(avg) / 86400, 1) if avg is not None else None,
            by_type=[
                CountItem(key=k, label=RECORD_TYPE_LABELS.get(k, k), count=c)
                for k, c in self._reports.group_records(f, "record_type")
            ],
            by_status=[
                StatusCount(record_type=rt, status=st, count=c)
                for rt, st, c in self._reports.group_records(f, "record_type", "status")
            ],
            top_clients=[
                CountItem(key=str(cid), label=name, count=c)
                for cid, name, c in self._reports.group_records(f, "client_id", "client_name", limit=10)
            ],
            by_collaborator=[
                CountItem(key=str(uid) if uid else "none", label=name or "Sem responsável", count=c)
                for uid, name, c in self._reports.group_records(f, "collaborator_id", "collaborator_name", limit=20)
            ],
        )

    def export_records(self, f: RecordFilters) -> bytes:
        summary = self.records_summary(f)  # also prepares f
        now = datetime.now(timezone.utc)
        rows = [self._to_row(r, now) for r in self._reports.list_records(f, offset=0, limit=EXPORT_ROW_LIMIT)]
        headers = [
            "Tipo", "Referência", "Cliente", "Responsável", "Status", "Porto", "Modalidade", "Navio",
            "Armador", "Data da ficha", "Criada em", "Concluída em", "Faturada", "Dias em aberto/até conclusão",
        ]
        unified = [
            [
                RECORD_TYPE_LABELS.get(r.record_type, r.record_type), r.reference, r.client_name,
                r.collaborator_name, STATUS_LABELS.get(r.status, r.status), r.port_name,
                value_label("modality", r.modality), r.vessel, r.shipping_company, r.date,
                r.created_at, r.completed_at, r.billing_completed, r.days_open,
            ]
            for r in rows
        ]

        sheets: list[Sheet | KeyValueSheet] = [
            KeyValueSheet("Resumo", [
                ("Totais", [
                    ("Total de fichas", summary.total),
                    ("Em aberto", summary.open),
                    ("Concluídas", summary.completed),
                    ("Canceladas", summary.cancelled),
                    ("Concluídas aguardando faturamento", summary.billing_pending),
                    ("Tempo médio até conclusão (dias)", summary.avg_completion_days),
                ]),
                ("Por tipo", [(i.label or i.key, i.count) for i in summary.by_type]),
                ("Por status", [
                    (f"{RECORD_TYPE_LABELS.get(s.record_type)} — {STATUS_LABELS.get(s.status, s.status)}", s.count)
                    for s in summary.by_status
                ]),
                ("Principais clientes", [(i.label or "—", i.count) for i in summary.top_clients]),
                ("Por responsável", [(i.label or "—", i.count) for i in summary.by_collaborator]),
            ]),
            Sheet("Fichas", headers, unified),
        ]
        for type_name, title in (("export", "Exportação"), ("import", "Importação"), ("deconsolidation", "Desconsolidação")):
            objs = self._reports.list_full(type_name, f, EXPORT_ROW_LIMIT)
            if objs:
                sheets.append(self._detail_sheet(title, objs))
        sheets.append(KeyValueSheet("Filtros", [("Filtros aplicados", self._record_filter_items(f, len(rows)))]))
        return build_workbook(sheets, REPORT_TZ)

    @staticmethod
    def _detail_sheet(title: str, objs: list[Any]) -> Sheet:
        mapper = sa_inspect(type(objs[0]))
        skip = {"id", "client_id", "collaborator_id", "port_id", "reference", "updated_at"}
        cols = [c.key for c in mapper.column_attrs if c.key not in skip]
        has_port = "port_id" in mapper.columns
        headers = ["Referência", "Cliente", "Responsável"] + (["Porto"] if has_port else [])
        headers += [field_label(c) for c in cols]
        rows = []
        for o in objs:
            row: list[Any] = [o.reference, o.client.name if o.client else None,
                              o.collaborator.full_name if o.collaborator else None]
            if has_port:
                row.append(o.port.name if o.port else None)
            for c in cols:
                v = getattr(o, c)
                if c == "status" or c == "services" or c in ("modality", "map_type"):
                    raw = v.value if hasattr(v, "value") else (", ".join(v) if isinstance(v, list) else v)
                    v = value_label(c, raw)
                row.append(v)
            rows.append(row)
        return Sheet(title, headers, rows)

    def _record_filter_items(self, f: RecordFilters, count: int) -> list[tuple[str, Any]]:
        return [
            ("Gerado em", datetime.now(timezone.utc)),
            ("Tipos", ", ".join(RECORD_TYPE_LABELS.get(t, t) for t in f.record_types) or "Todos"),
            ("Situação", _SITUATION_LABELS.get(f.situation or "", "Todas")),
            ("Status", ", ".join(STATUS_LABELS.get(s, s) for s in f.statuses) or "Todos"),
            ("Faturamento", {True: "Faturadas", False: "Não faturadas"}.get(f.billing_completed, "Todas")),  # type: ignore[arg-type]
            ("Data da ficha", _period_label(f.date_from, f.date_to)),
            ("Criação", _period_label(f.created_from, f.created_to)),
            ("Conclusão", _period_label(f.completed_from, f.completed_to)),
            ("Busca", f.search or "—"),
            ("Linhas exportadas", count),
        ]

    # ══ Produtividade ═════════════════════════════════════════════════════════

    def productivity(self, f: ProductivityFilters) -> ProductivityReport:
        _check_range(f.date_from, f.date_to, "período")
        f.start, f.end = _day_start(f.date_from), _day_end(f.date_to)
        types = [t for t in (f.record_types or RECORD_MODELS.keys()) if t in RECORD_MODELS]

        users = self._reports.users(f.user_ids, f.include_inactive)
        rows: dict[uuid.UUID, ProductivityRow] = {
            u.id: ProductivityRow(
                user_id=u.id, user_name=u.full_name, role=u.role.value, is_active=u.is_active,
                created_by_type={t: 0 for t in types}, completed_by_type={t: 0 for t in types},
            )
            for u in users
        }
        seconds: dict[uuid.UUID, float] = defaultdict(float)

        for uid, rtype, created, completed, open_now, billing, secs in self._reports.productivity_stats(
            types, f.start, f.end
        ):
            row = rows.get(uid)
            if row is None:
                continue
            row.created += created
            row.created_by_type[rtype] = created
            row.completed += completed
            row.completed_by_type[rtype] = completed
            row.open_now += open_now
            row.billing_pending += billing
            seconds[uid] += float(secs or 0)

        for uid, action, entity, count in self._audit.per_user_activity(f.start, f.end):
            row = rows.get(uid)
            if row is None:
                continue
            if action in ("update", "billing", "flag"):
                row.changes += count
            elif action == "status_change":
                row.status_changes += count
                row.changes += count
            elif action == "login":
                row.logins += count
            elif action == "delete":
                row.deletions += count
            if action == "create" and entity == "note":
                row.notes += count
            elif action == "create" and entity == "file":
                row.files += count

        for uid, (last_login, last_activity) in self._audit.last_seen().items():
            if uid in rows:
                rows[uid].last_login = last_login
                rows[uid].last_activity = last_activity

        for uid, row in rows.items():
            if row.completed:
                row.avg_completion_days = round(seconds[uid] / row.completed / 86400, 1)

        ordered = sorted(rows.values(), key=lambda r: (-r.completed, -r.created, r.user_name.lower()))
        total_seconds = sum(seconds.values())
        totals = ProductivityRow(
            user_id=uuid.UUID(int=0), user_name="Total", role="", is_active=True,
            created=sum(r.created for r in ordered),
            created_by_type={t: sum(r.created_by_type.get(t, 0) for r in ordered) for t in types},
            completed=sum(r.completed for r in ordered),
            completed_by_type={t: sum(r.completed_by_type.get(t, 0) for r in ordered) for t in types},
            open_now=sum(r.open_now for r in ordered),
            billing_pending=sum(r.billing_pending for r in ordered),
            changes=sum(r.changes for r in ordered),
            status_changes=sum(r.status_changes for r in ordered),
            notes=sum(r.notes for r in ordered),
            files=sum(r.files for r in ordered),
            deletions=sum(r.deletions for r in ordered),
            logins=sum(r.logins for r in ordered),
        )
        if totals.completed:
            totals.avg_completion_days = round(total_seconds / totals.completed / 86400, 1)
        return ProductivityReport(rows=ordered, totals=totals)

    def export_productivity(self, f: ProductivityFilters) -> bytes:
        report = self.productivity(f)
        types = [t for t in (f.record_types or RECORD_MODELS.keys()) if t in RECORD_MODELS]
        headers = ["Colaborador", "Perfil", "Ativo", "Fichas criadas"]
        headers += [f"Criadas — {RECORD_TYPE_LABELS[t]}" for t in types]
        headers += ["Fichas concluídas"] + [f"Concluídas — {RECORD_TYPE_LABELS[t]}" for t in types]
        headers += [
            "Tempo médio até conclusão (dias)", "Em aberto (agora)", "Aguardando faturamento (agora)",
            "Alterações", "Mudanças de status", "Notas", "Anexos", "Exclusões", "Logins",
            "Último login", "Última atividade",
        ]

        def line(r: ProductivityRow, is_total: bool = False) -> list[Any]:
            return (
                [r.user_name, "" if is_total else value_label("role", r.role), "" if is_total else r.is_active, r.created]
                + [r.created_by_type.get(t, 0) for t in types]
                + [r.completed] + [r.completed_by_type.get(t, 0) for t in types]
                + [r.avg_completion_days, r.open_now, r.billing_pending, r.changes, r.status_changes,
                   r.notes, r.files, r.deletions, r.logins, r.last_login, r.last_activity]
            )

        data = [line(r) for r in report.rows] + [line(report.totals, True)]
        filters = [
            ("Gerado em", datetime.now(timezone.utc)),
            ("Período", _period_label(f.date_from, f.date_to)),
            ("Tipos de ficha", ", ".join(RECORD_TYPE_LABELS[t] for t in types)),
            ("Inclui inativos", "Sim" if f.include_inactive else "Não"),
            ("Observação", "Fichas são atribuídas ao responsável (colaborador) da ficha. "
                           "'Em aberto' e 'Aguardando faturamento' refletem a situação atual, "
                           "independente do período."),
        ]
        return build_workbook(
            [Sheet("Produtividade", headers, data), KeyValueSheet("Filtros", [("Filtros aplicados", filters)])],
            REPORT_TZ,
        )

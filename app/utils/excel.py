"""Small helper to build styled .xlsx files with openpyxl (write-only mode, streams well)."""
from __future__ import annotations

import enum
import io
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Iterable
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

_HEADER_FONT = Font(bold=True, color="FFFFFF")
_HEADER_FILL = PatternFill("solid", fgColor="2B3EEA")
_TITLE_FONT = Font(bold=True, size=13)
_BOLD = Font(bold=True)
_DATE_FMT = "DD/MM/YYYY"
_DATETIME_FMT = "DD/MM/YYYY HH:MM"


@dataclass
class Sheet:
    title: str
    headers: list[str]
    rows: Iterable[list[Any]]
    widths: list[int] | None = None


@dataclass
class KeyValueSheet:
    """Two-column sheet (label/value), e.g. applied filters or summary totals."""
    title: str
    sections: list[tuple[str, list[tuple[str, Any]]]] = field(default_factory=list)


def _normalize(value: Any, tz: ZoneInfo) -> Any:
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(tz).replace(tzinfo=None)
        return value
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, (list, tuple, set)):
        return ", ".join(str(v) for v in value)
    if isinstance(value, bool):
        return "Sim" if value else "Não"
    return value


def _cell(ws: Any, value: Any, tz: ZoneInfo) -> WriteOnlyCell:
    value = _normalize(value, tz)
    cell = WriteOnlyCell(ws, value=value)
    if isinstance(value, str) and value.startswith("="):
        # openpyxl would store this as a formula; user-entered text must never
        # be evaluated by Excel (formula injection).
        cell.data_type = "s"
    if isinstance(value, datetime):
        cell.number_format = _DATETIME_FMT
    elif isinstance(value, date):
        cell.number_format = _DATE_FMT
    return cell


def _auto_widths(headers: list[str], sample: list[list[Any]]) -> list[int]:
    widths = [len(h) + 2 for h in headers]
    for row in sample:
        for i, v in enumerate(row[: len(widths)]):
            if isinstance(v, datetime):
                n = 16
            elif isinstance(v, date):
                n = 10
            else:
                n = len(str(v)) if v is not None else 0
            widths[i] = max(widths[i], min(n + 2, 60))
    return widths


def build_workbook(sheets: list[Sheet | KeyValueSheet], tz: ZoneInfo) -> bytes:
    wb = Workbook(write_only=True)
    for spec in sheets:
        ws = wb.create_sheet(title=spec.title[:31])
        if isinstance(spec, KeyValueSheet):
            ws.column_dimensions["A"].width = 32
            ws.column_dimensions["B"].width = 60
            first = True
            for section_title, items in spec.sections:
                if not first:
                    ws.append([])
                first = False
                title_cell = WriteOnlyCell(ws, value=section_title)
                title_cell.font = _TITLE_FONT
                ws.append([title_cell])
                for label, value in items:
                    lc = WriteOnlyCell(ws, value=label)
                    lc.font = _BOLD
                    ws.append([lc, _cell(ws, value, tz)])
            continue

        rows = list(spec.rows)
        widths = spec.widths or _auto_widths(spec.headers, rows[:1000])
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"
        if spec.headers:
            last_col = get_column_letter(len(spec.headers))
            ws.auto_filter.ref = f"A1:{last_col}{max(len(rows) + 1, 1)}"

        header_cells = []
        for h in spec.headers:
            c = WriteOnlyCell(ws, value=h)
            c.font = _HEADER_FONT
            c.fill = _HEADER_FILL
            c.alignment = Alignment(vertical="center")
            header_cells.append(c)
        ws.append(header_cells)
        for row in rows:
            ws.append([_cell(ws, v, tz) for v in row])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()

"""
Carrega todos os modelos ORM para registrar tabelas em Base.metadata
(Alembic, create_all em testes/seeds). Evita import circular com app.db.base.
"""
from app.db.base import Base  # noqa: F401

from app.models.user import User  # noqa: F401, E402
from app.models.client import Client  # noqa: F401, E402
from app.models.port import Port  # noqa: F401, E402
from app.models.export_record import ExportRecord, ExportRecordFlag  # noqa: F401, E402
from app.models.export_file import ExportFile  # noqa: F401, E402
from app.models.import_record import ImportRecord, ImportRecordFlag  # noqa: F401, E402
from app.models.import_file import ImportFile  # noqa: F401, E402
from app.models.deconsolidation_record import (  # noqa: F401, E402
    DeconsolidationRecord,
    DeconsolidationRecordFlag,
)
from app.models.deconsolidation_file import DeconsolidationFile  # noqa: F401, E402
from app.models.note import Note  # noqa: F401, E402
from app.models.update_history import UpdateHistory  # noqa: F401, E402
from app.models.receipt import Receipt, ReceiptExtraCost, ReceiptItem  # noqa: F401, E402
from app.models.audit_log import AuditLog  # noqa: F401, E402

"""
Reports + audit log. Uses PostgreSQL-only features (ARRAY, timezone()), so these
tests are skipped on the default SQLite database — run with TEST_DATABASE_URL.
"""
import io
from datetime import date

import pytest
from openpyxl import load_workbook

from app.tests.conftest import TEST_DATABASE_URL

pytestmark = pytest.mark.skipif(
    TEST_DATABASE_URL.startswith("sqlite"), reason="reports require PostgreSQL (TEST_DATABASE_URL)"
)

API = "/api/v1"
TODAY = date.today().isoformat()


def _activity(client, headers, **params):
    resp = client.get(f"{API}/reports/activity", headers=headers, params={"page_size": 200, **params})
    assert resp.status_code == 200, resp.text
    return resp.json()["items"]


@pytest.fixture
def collaborator_headers(client, auth_headers):
    client.post(
        f"{API}/users", headers=auth_headers,
        json={"email": "colab@grubba.com", "full_name": "Colab", "password": "collab123", "role": "collaborator"},
    )
    token = client.post(
        f"{API}/auth/login", json={"email": "colab@grubba.com", "password": "collab123"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client_id(client, auth_headers):
    return client.post(f"{API}/clients", headers=auth_headers, json={"name": "Cliente Audit"}).json()["id"]


@pytest.fixture
def export_id(client, auth_headers, client_id):
    resp = client.post(
        f"{API}/export-records", headers=auth_headers,
        json={"client_id": client_id, "reference": "EXP-001", "date": TODAY},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


# ── access control ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("path", [
    "/reports/activity", "/reports/activity/summary", "/reports/activity/export",
    "/reports/records", "/reports/records/summary", "/reports/records/export",
    "/reports/productivity", "/reports/productivity/export",
])
def test_reports_are_admin_only(client, collaborator_headers, path):
    assert client.get(f"{API}{path}", headers=collaborator_headers).status_code == 403


def test_reports_require_auth(client):
    assert client.get(f"{API}/reports/activity").status_code in (401, 403)


# ── audit capture ────────────────────────────────────────────────────────────

def test_login_success_and_failure_are_logged(client, auth_headers):
    client.post(f"{API}/auth/login", json={"email": "admin@grubba.com", "password": "wrong"})
    items = _activity(client, auth_headers, entity_type="auth")
    actions = [i["action"] for i in items]
    assert "login" in actions
    failed = next(i for i in items if i["action"] == "login_failed")
    assert failed["entity_label"] == "admin@grubba.com"
    assert failed["description"] == "Credenciais inválidas"


def test_record_create_update_status_and_delete_are_logged(client, auth_headers, export_id):
    client.patch(
        f"{API}/export-records/{export_id}", headers=auth_headers,
        json={"vessel": "MSC Aurora", "status": "protocolado"},
    )
    client.delete(f"{API}/export-records/{export_id}", headers=auth_headers)

    items = _activity(client, auth_headers, record_type="export", sort="asc")
    by_action = {}
    for i in items:
        by_action.setdefault(i["action"], []).append(i)

    create = by_action["create"][0]
    assert create["record_reference"] == "EXP-001"
    assert create["client_name"] == "Cliente Audit"
    assert create["user_name"] == "Admin"

    vessel = next(i for i in by_action["update"] if i["field_name"] == "vessel")
    assert vessel["old_value"] is None and vessel["new_value"] == "MSC Aurora"

    status = by_action["status_change"][0]
    assert (status["old_value"], status["new_value"]) == ("in_progress", "protocolado")

    deleted = by_action["delete"][0]
    assert deleted["entity_label"] == "EXP-001"
    # log survives deletion of the ficha, and the UI knows the link is dead
    assert all(i["record_exists"] is False for i in items)


def test_notes_flags_billing_and_clients_are_logged(client, auth_headers, export_id, client_id):
    client.post(f"{API}/notes", headers=auth_headers, json={"content": "Nota X", "export_record_id": export_id})
    client.post(f"{API}/export-records/{export_id}/flag", headers=auth_headers, json={"color": "red"})
    client.post(f"{API}/export-records/{export_id}/billing", headers=auth_headers)
    client.patch(f"{API}/clients/{client_id}", headers=auth_headers, json={"phone": "1199999"})

    items = _activity(client, auth_headers)
    note = next(i for i in items if i["entity_type"] == "note")
    assert note["action"] == "create" and note["record_reference"] == "EXP-001"
    flag = next(i for i in items if i["action"] == "flag")
    assert flag["new_value"] == "red"
    billing = next(i for i in items if i["action"] == "billing")
    assert billing["new_value"] == "true"
    phone = next(i for i in items if i["entity_type"] == "client" and i["field_name"] == "phone")
    assert phone["new_value"] == "1199999"
    assert all(i["record_exists"] for i in items if i["record_id"] == export_id)


def test_password_change_is_logged_without_values(client, auth_headers):
    client.post(
        f"{API}/users/me/change-password", headers=auth_headers,
        json={"current_password": "admin123", "new_password": "admin456"},
    )
    items = _activity(client, auth_headers, action="password_change")
    assert len(items) == 1
    assert items[0]["old_value"] is None and items[0]["new_value"] is None
    assert not any(i["field_name"] == "hashed_password" for i in _activity(client, auth_headers))


def test_collaborator_resolved_to_name(client, auth_headers, collaborator_headers, export_id):
    users = client.get(f"{API}/users", headers=auth_headers).json()["items"]
    colab = next(u for u in users if u["email"] == "colab@grubba.com")
    client.patch(f"{API}/export-records/{export_id}", headers=auth_headers, json={"collaborator_id": colab["id"]})
    item = _activity(client, auth_headers, field_name="collaborator_id")[0]
    assert (item["old_value"], item["new_value"]) == ("Admin", "Colab")


# ── activity filters / summary / export ─────────────────────────────────────

def test_activity_filters_and_summary(client, auth_headers, export_id):
    assert _activity(client, auth_headers, search="EXP-001")
    assert _activity(client, auth_headers, search="nao-existe-xyz") == []
    assert _activity(client, auth_headers, date_from="2000-01-01", date_to="2000-01-02") == []
    assert all(i["action"] == "create" for i in _activity(client, auth_headers, action="create"))

    summary = client.get(f"{API}/reports/activity/summary", headers=auth_headers).json()
    assert summary["total"] >= 3
    assert {a["key"] for a in summary["by_action"]} >= {"create", "login"}
    assert summary["by_day"] and summary["by_day"][-1]["count"] >= 1


def test_activity_invalid_range(client, auth_headers):
    resp = client.get(
        f"{API}/reports/activity", headers=auth_headers, params={"date_from": "2026-02-01", "date_to": "2026-01-01"}
    )
    assert resp.status_code == 400
    resp = client.get(f"{API}/reports/activity", headers=auth_headers, params={"action": "bogus"})
    assert resp.status_code == 422


def test_activity_export_xlsx(client, auth_headers, export_id):
    resp = client.get(f"{API}/reports/activity/export", headers=auth_headers, params={"record_type": "export"})
    assert resp.status_code == 200
    assert "spreadsheetml" in resp.headers["content-type"]
    assert "relatorio-atividades" in resp.headers["content-disposition"]
    wb = load_workbook(io.BytesIO(resp.content))
    assert wb.sheetnames == ["Atividades", "Filtros"]
    rows = list(wb["Atividades"].values)
    assert rows[0][0] == "Data/Hora"
    assert any(r[2] == "Criação" and r[6] == "EXP-001" for r in rows[1:])


# ── fichas report ────────────────────────────────────────────────────────────

def test_records_report_unifies_types(client, auth_headers, client_id, export_id):
    client.post(
        f"{API}/import-records", headers=auth_headers,
        json={"client_id": client_id, "reference": "IMP-001", "date": TODAY},
    )
    client.post(
        f"{API}/deconsolidation-records", headers=auth_headers,
        json={"client_id": client_id, "reference": "DES-001", "status": "completed"},
    )
    resp = client.get(f"{API}/reports/records", headers=auth_headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["total"] == 3
    assert {r["record_type"] for r in data["items"]} == {"export", "import", "deconsolidation"}
    assert all(r["client_name"] == "Cliente Audit" for r in data["items"])

    only_open = client.get(f"{API}/reports/records", headers=auth_headers, params={"situation": "open"}).json()
    assert only_open["total"] == 2
    by_type = client.get(
        f"{API}/reports/records", headers=auth_headers, params={"record_type": ["import", "deconsolidation"]}
    ).json()
    assert {r["reference"] for r in by_type["items"]} == {"IMP-001", "DES-001"}
    sorted_ref = client.get(
        f"{API}/reports/records", headers=auth_headers, params={"sort_by": "reference", "sort_dir": "asc"}
    ).json()
    assert [r["reference"] for r in sorted_ref["items"]] == ["DES-001", "EXP-001", "IMP-001"]

    summary = client.get(f"{API}/reports/records/summary", headers=auth_headers).json()
    assert summary["total"] == 3 and summary["open"] == 2
    assert summary["top_clients"][0]["count"] == 3

    xlsx = client.get(f"{API}/reports/records/export", headers=auth_headers)
    assert xlsx.status_code == 200
    wb = load_workbook(io.BytesIO(xlsx.content))
    assert wb.sheetnames == ["Resumo", "Fichas", "Exportação", "Importação", "Desconsolidação", "Filtros"]
    assert wb["Fichas"].max_row == 4


# ── productivity ─────────────────────────────────────────────────────────────

def test_productivity(client, auth_headers, export_id):
    client.patch(f"{API}/export-records/{export_id}", headers=auth_headers, json={"status": "completed"})
    resp = client.get(
        f"{API}/reports/productivity", headers=auth_headers, params={"date_from": TODAY, "date_to": TODAY}
    )
    assert resp.status_code == 200, resp.text
    report = resp.json()
    admin = next(r for r in report["rows"] if r["user_name"] == "Admin")
    assert admin["created"] == 1 and admin["completed"] == 1
    assert admin["completed_by_type"]["export"] == 1
    assert admin["billing_pending"] == 1
    assert admin["status_changes"] == 1
    assert admin["logins"] >= 1 and admin["last_login"] is not None
    assert report["totals"]["completed"] == 1

    xlsx = client.get(f"{API}/reports/productivity/export", headers=auth_headers)
    assert xlsx.status_code == 200
    wb = load_workbook(io.BytesIO(xlsx.content))
    rows = list(wb["Produtividade"].values)
    assert rows[-1][0] == "Total"


def test_excel_never_writes_user_text_as_formula():
    from zoneinfo import ZoneInfo

    from app.utils.excel import Sheet, build_workbook

    content = build_workbook([Sheet("x", ["a"], [['=HYPERLINK("http://evil","x")']])], ZoneInfo("UTC"))
    cell = load_workbook(io.BytesIO(content))["x"]["A2"]
    assert cell.data_type == "s"

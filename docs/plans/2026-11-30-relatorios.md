# Aba Relatórios (admin) — Plano

**Objetivo:** página `/reports`, só para `admin`, com três visões (Atividades/auditoria, Fichas, Produtividade),
filtros completos e exportação para Excel (.xlsx gerado no backend).

## Decisões (aprovadas)

- Nova tabela `audit_logs`, só cresce (append-only), **sem FK obrigatória**: sobrevive à exclusão de fichas
  (`update_history` é apagado em cascata junto com a ficha).
- Excel no backend com `openpyxl`; exporta todas as linhas filtradas (limite de segurança de 100k).
- Três visões: Atividades, Fichas e Produtividade por colaborador.

## Arquitetura

### Captura de eventos
- `app/models/audit_log.py`: `AuditLog` com `user_id`, `user_name`, `action`, `entity_type`, `entity_id`, `entity_label`,
  `record_type`, `record_id`, `record_reference` (ficha relacionada), `client_id`, `client_name`,
  `field_name`, `old_value`, `new_value`, `description`, `ip_address`. `action` e `entity_type` são String
  (sem enum do PG), validados por enums Python.
- `app/services/audit.py`:
  - listener `before_flush` registrado na classe `Session`: gera logs para `new`/`dirty`/`deleted` dos modelos
    rastreados (fichas, clientes, portos, usuários, notas, anexos). Usuário e IP vêm de `session.info`,
    preenchido por `get_current_user`.
  - `log_event()`: eventos que não passam pelo ORM (flags via SQL Core, login).
  - `log_event_detached()`: login com falha, gravado numa sessão própria porque a requisição faz rollback.
- Ações: `create`, `update`, `status_change`, `billing`, `delete`, `flag`, `login`, `login_failed`, `password_change`.
- A senha nunca é registrada: `hashed_password` vira `password_change` sem valores.
- Filhos (notas/anexos) apagados em cascata junto com a ficha não geram linhas próprias.

### Migration
- `r7a8b9c0d1e2_add_audit_logs`: cria a tabela e os índices, depois faz backfill a partir de `update_history`
  (com join em users/fichas/clientes).

### API: `/api/v1/reports/*` (todas `AdminUser`)
| Rota | Descrição |
|---|---|
| `GET /activity` | paginado + filtros (período, usuários, ações, entidades, tipo de ficha, cliente, campo, busca, ordenação) |
| `GET /activity/summary` | totais por ação, entidade, usuário e dia |
| `GET /activity/export` | xlsx (Atividades + Filtros) |
| `GET /records` | fichas unificadas (UNION de export/import/desconsolidação) + filtros |
| `GET /records/summary` | totais por tipo, status, cliente, faturamento |
| `GET /records/export` | xlsx (Resumo, Fichas, Exportação, Importação, Desconsolidação com todos os campos, Filtros) |
| `GET /productivity` | métricas por colaborador no período |
| `GET /productivity/export` | xlsx |

Camadas: endpoint `reports.py` → `ReportService` → `AuditLogRepository` / `ReportRepository`; `app/utils/excel.py`
cuida da montagem do workbook.

### Frontend
- `types/report.ts`, `services/report.service.ts`, `hooks/useReports.ts` (`REPORT_KEYS`).
- `pages/reports/ReportsPage.tsx` (abas) + `ActivityReport`, `RecordsReport`, `ProductivityReport`,
  e `components/reports/*` (presets de período, multiselect, cards, barras em CSS, botão Exportar).
- `routes/AdminRoute.tsx`, item `Relatórios` (adminOnly) no Sidebar, filtros persistidos em `filterStore`.

## Tasks
1. Modelo + registro em `db/models.py` + migration com backfill
2. Listener de auditoria + `log_event` + hooks em `get_current_user`, login e flags
3. Repositórios + service + schemas + endpoints de relatório + Excel
4. Testes (Postgres via `TEST_DATABASE_URL`; o SQLite não suporta ARRAY)
5. Frontend: tipos/serviço/hooks, página e componentes, rota e sidebar
6. Verificação: pytest, `npm run build`, smoke test manual da API

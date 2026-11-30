import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useActivityReport, useActivitySummary, useExportActivity } from '@/hooks/useReports'
import { useUserList } from '@/hooks/useUsers'
import { useClientList } from '@/hooks/useClients'
import { filterStore } from '@/lib/filterStore'
import { Spinner } from '@/components/ui/Spinner'
import { Pagination } from '@/components/ui/Pagination'
import { EmptyState } from '@/components/shared/EmptyState'
import { MultiSelect } from '@/components/reports/MultiSelect'
import { DateRange, presetRange } from '@/components/reports/DateRange'
import { BarList, DailyChart, ExportButton, Panel, StatCard, useDebounced } from '@/components/reports/ReportWidgets'
import { formatDateTime } from '@/utils/format'
import {
  ACTION_COLORS,
  ACTION_LABELS,
  ENTITY_LABELS,
  RECORD_TYPE_COLORS,
  RECORD_TYPE_LABELS,
  RECORD_TYPE_PATHS,
  fieldLabel,
  fieldValue,
} from '@/utils/reportLabels'
import type { ActivityFilterState, ActivityParams, AuditAction, AuditEntity, AuditLogEntry, ReportRecordType } from '@/types/report'

const PAGE_SIZE = 50

function defaults(): ActivityFilterState {
  const r = presetRange('30d')
  return {
    dateFrom: r.from, dateTo: r.to, userIds: [], actions: [], entityTypes: [], recordTypes: [],
    clientId: '', fieldName: '', search: '', sort: 'desc',
  }
}

const ACTION_OPTIONS = (Object.keys(ACTION_LABELS) as AuditAction[]).map((a) => ({ value: a, label: ACTION_LABELS[a] }))
const ENTITY_OPTIONS = (Object.keys(ENTITY_LABELS) as AuditEntity[]).map((e) => ({ value: e, label: ENTITY_LABELS[e] }))
const RECORD_TYPE_OPTIONS = (Object.keys(RECORD_TYPE_LABELS) as ReportRecordType[]).map((t) => ({ value: t, label: RECORD_TYPE_LABELS[t] }))

function ChangeCell({ entry }: { entry: AuditLogEntry }) {
  if (entry.action === 'password_change') return <span className="text-slate-400 italic">valores ocultos</span>
  if (!entry.field_name) {
    if (entry.action === 'create' && entry.entity_type === 'note' && entry.new_value)
      return <span className="text-slate-600 line-clamp-2" title={entry.new_value}>“{entry.new_value}”</span>
    if (entry.action === 'delete' && entry.old_value)
      return <span className="text-slate-400 line-through line-clamp-2" title={entry.old_value}>{entry.old_value}</span>
    return <span className="text-slate-300">—</span>
  }
  const oldV = fieldValue(entry.field_name, entry.old_value)
  const newV = fieldValue(entry.field_name, entry.new_value)
  return (
    <div className="min-w-0">
      <p className="text-[11px] font-medium text-slate-500 uppercase tracking-wide">{fieldLabel(entry.field_name)}</p>
      {entry.action === 'create' ? (
        <p className="text-slate-700 truncate" title={newV}>{newV}</p>
      ) : (
        <p className="text-slate-700 break-words">
          <span className="text-slate-400 line-through" title={oldV}>{oldV.length > 40 ? oldV.slice(0, 40) + '…' : oldV}</span>
          <span className="mx-1 text-slate-400">→</span>
          <span title={newV}>{newV.length > 60 ? newV.slice(0, 60) + '…' : newV}</span>
        </p>
      )}
    </div>
  )
}

export default function ActivityReport() {
  const [f, setF] = useState<ActivityFilterState>(() => filterStore.reportActivity ?? defaults())
  const [page, setPage] = useState(1)

  function update(patch: Partial<ActivityFilterState>) {
    setF((prev) => {
      const next = { ...prev, ...patch }
      filterStore.reportActivity = next
      return next
    })
    setPage(1)
  }

  function reset() {
    filterStore.reportActivity = null
    setF(defaults())
    setPage(1)
  }

  const search = useDebounced(f.search)

  const params: ActivityParams = useMemo(() => ({
    date_from: f.dateFrom, date_to: f.dateTo, user_id: f.userIds, action: f.actions,
    entity_type: f.entityTypes, record_type: f.recordTypes, client_id: f.clientId,
    field_name: f.fieldName, search, sort: f.sort,
  }), [f.dateFrom, f.dateTo, f.userIds, f.actions, f.entityTypes, f.recordTypes, f.clientId, f.fieldName, search, f.sort])

  const { data, isLoading, isFetching } = useActivityReport({ ...params, page, page_size: PAGE_SIZE })
  const { data: summary } = useActivitySummary(params)
  const exportMutation = useExportActivity()

  const { data: users } = useUserList(true, false)
  const { data: clients } = useClientList({ page_size: 500 })

  const userOptions = (users?.items ?? []).map((u) => ({ value: u.id, label: u.is_active ? u.full_name : `${u.full_name} (inativo)` }))
  const clientOptions = [{ value: '', label: 'Todos os clientes' }, ...(clients?.items ?? []).map((c) => ({ value: c.id, label: c.name }))]
  const fieldOptions = [{ value: '', label: 'Todos os campos' }, ...(summary?.fields ?? []).map((x) => ({ value: x, label: fieldLabel(x) }))]

  const count = (k: string) => summary?.by_action.find((a) => a.key === k)?.count ?? 0
  const hasFilters =
    f.userIds.length || f.actions.length || f.entityTypes.length || f.recordTypes.length || f.clientId || f.fieldName || f.search

  const selectCls = 'w-full border border-slate-300 rounded-md px-3 py-1.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-brand-500'

  return (
    <div className="space-y-4">
      {/* Filters */}
      <Panel>
        <div className="flex flex-wrap items-end justify-between gap-3 mb-3">
          <DateRange label="Período" value={{ from: f.dateFrom, to: f.dateTo }} onChange={(r) => update({ dateFrom: r.from, dateTo: r.to })} />
          <ExportButton
            onClick={() => exportMutation.mutate(params)}
            loading={exportMutation.isPending}
            error={exportMutation.isError}
          />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7 gap-3">
          <div className="sm:col-span-2 lg:col-span-1 xl:col-span-2">
            <span className="block text-xs font-medium text-slate-500 mb-1">Busca</span>
            <input
              type="search"
              value={f.search}
              onChange={(e) => update({ search: e.target.value })}
              placeholder="Referência, cliente, valor, IP..."
              className={selectCls}
            />
          </div>
          <MultiSelect label="Usuários" placeholder="Todos os usuários" options={userOptions} value={f.userIds} onChange={(v) => update({ userIds: v })} />
          <MultiSelect label="Ações" placeholder="Todas as ações" options={ACTION_OPTIONS} value={f.actions} onChange={(v) => update({ actions: v })} />
          <MultiSelect label="Entidades" placeholder="Todas as entidades" options={ENTITY_OPTIONS} value={f.entityTypes} onChange={(v) => update({ entityTypes: v })} />
          <MultiSelect label="Tipo de ficha" placeholder="Todos os tipos" options={RECORD_TYPE_OPTIONS} value={f.recordTypes} onChange={(v) => update({ recordTypes: v })} />
          <div>
            <span className="block text-xs font-medium text-slate-500 mb-1">Cliente</span>
            <select value={f.clientId} onChange={(e) => update({ clientId: e.target.value })} className={selectCls}>
              {clientOptions.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </div>
          <div>
            <span className="block text-xs font-medium text-slate-500 mb-1">Campo alterado</span>
            <select value={f.fieldName} onChange={(e) => update({ fieldName: e.target.value })} className={selectCls}>
              {fieldOptions.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </div>
          <div>
            <span className="block text-xs font-medium text-slate-500 mb-1">Ordem</span>
            <select value={f.sort} onChange={(e) => update({ sort: e.target.value as 'asc' | 'desc' })} className={selectCls}>
              <option value="desc">Mais recentes primeiro</option>
              <option value="asc">Mais antigos primeiro</option>
            </select>
          </div>
          <div className="flex items-end">
            <button
              type="button"
              onClick={reset}
              disabled={!hasFilters && f.sort === 'desc'}
              className="text-sm text-slate-500 hover:text-slate-800 disabled:opacity-40 py-1.5"
            >
              Limpar filtros
            </button>
          </div>
        </div>
      </Panel>

      {/* Summary */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
        <StatCard label="Eventos" value={summary?.total.toLocaleString('pt-BR') ?? '—'} />
        <StatCard label="Usuários envolvidos" value={summary?.unique_users ?? '—'} />
        <StatCard label="Criações" value={count('create')} tone="text-green-700" />
        <StatCard label="Edições" value={count('update') + count('status_change') + count('billing')} tone="text-blue-700" hint={`${count('status_change')} mudanças de status`} />
        <StatCard label="Exclusões" value={count('delete')} tone="text-red-700" />
        <StatCard label="Falhas de login" value={count('login_failed')} tone={count('login_failed') ? 'text-rose-700' : 'text-slate-900'} hint={`${count('login')} logins`} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Panel title="Atividade por dia" className="lg:col-span-2">
          <DailyChart data={summary?.by_day ?? []} />
        </Panel>
        <Panel title="Por usuário">
          <BarList
            items={(summary?.by_user ?? []).map((u) => ({
              key: u.key,
              label: u.label ?? 'Sistema',
              count: u.count,
              onClick: u.key !== 'system' ? () => update({ userIds: [u.key] }) : undefined,
            }))}
          />
        </Panel>
        <Panel title="Por ação">
          <BarList
            items={(summary?.by_action ?? []).map((a) => ({
              key: a.key, label: a.label ?? a.key, count: a.count, onClick: () => update({ actions: [a.key] }),
            }))}
          />
        </Panel>
        <Panel title="Por entidade" className="lg:col-span-2">
          <BarList
            items={(summary?.by_entity ?? []).map((e) => ({
              key: e.key, label: e.label ?? e.key, count: e.count, onClick: () => update({ entityTypes: [e.key] }),
            }))}
          />
        </Panel>
      </div>

      {/* Table */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-700">
            Linha do tempo{' '}
            <span className="font-normal text-slate-400">({(data?.total ?? 0).toLocaleString('pt-BR')} eventos)</span>
          </h3>
          {isFetching && <Spinner size="sm" />}
        </div>
        {isLoading ? (
          <div className="flex justify-center py-16"><Spinner size="lg" /></div>
        ) : !data?.items.length ? (
          <EmptyState title="Nenhum evento encontrado" description="Ajuste o período ou os filtros." />
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500 uppercase tracking-wide">
                <tr>
                  <th className="px-3 py-2 text-left font-medium whitespace-nowrap">Data/Hora</th>
                  <th className="px-3 py-2 text-left font-medium">Usuário</th>
                  <th className="px-3 py-2 text-left font-medium">Ação</th>
                  <th className="px-3 py-2 text-left font-medium">Item</th>
                  <th className="px-3 py-2 text-left font-medium">Ficha</th>
                  <th className="px-3 py-2 text-left font-medium">Cliente</th>
                  <th className="px-3 py-2 text-left font-medium min-w-[220px]">Alteração</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((e) => (
                  <tr key={e.id} className="hover:bg-slate-50 align-top">
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600 tabular-nums">{formatDateTime(e.created_at)}</td>
                    <td className="px-3 py-2 whitespace-nowrap">
                      <p className="text-slate-800">{e.user_name ?? 'Sistema'}</p>
                      {e.ip_address && <p className="text-[11px] text-slate-400">{e.ip_address}</p>}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap">
                      <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${ACTION_COLORS[e.action] ?? 'bg-slate-100 text-slate-600'}`}>
                        {ACTION_LABELS[e.action] ?? e.action}
                      </span>
                    </td>
                    <td className="px-3 py-2 max-w-[260px]">
                      <p className="text-[11px] text-slate-400">{ENTITY_LABELS[e.entity_type] ?? e.entity_type}</p>
                      <p className="text-slate-800 truncate" title={e.entity_label ?? ''}>{e.entity_label ?? '—'}</p>
                      {e.description && <p className="text-[11px] text-slate-500">{e.description}</p>}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap">
                      {e.record_type ? (
                        <div className="flex items-center gap-1.5">
                          <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${RECORD_TYPE_COLORS[e.record_type]}`}>
                            {RECORD_TYPE_LABELS[e.record_type].slice(0, 3).toUpperCase()}
                          </span>
                          {e.record_exists && e.record_id ? (
                            <Link to={`${RECORD_TYPE_PATHS[e.record_type]}/${e.record_id}`} className="text-brand-700 hover:underline">
                              {e.record_reference ?? 'abrir'}
                            </Link>
                          ) : (
                            <span className="text-slate-500" title="Ficha excluída">{e.record_reference ?? '—'}</span>
                          )}
                        </div>
                      ) : (
                        <span className="text-slate-300">—</span>
                      )}
                    </td>
                    <td className="px-3 py-2 text-slate-600 max-w-[180px] truncate" title={e.client_name ?? ''}>{e.client_name ?? '—'}</td>
                    <td className="px-3 py-2 max-w-[360px]"><ChangeCell entry={e} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {data && (
          <Pagination page={data.page} pages={data.pages} total={data.total} pageSize={PAGE_SIZE} onPage={setPage} />
        )}
      </div>
    </div>
  )
}

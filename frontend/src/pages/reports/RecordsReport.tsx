import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useExportRecords, useRecordsReport, useRecordsSummary } from '@/hooks/useReports'
import { useUserList } from '@/hooks/useUsers'
import { useClientList } from '@/hooks/useClients'
import { usePortList } from '@/hooks/usePorts'
import { filterStore } from '@/lib/filterStore'
import { Spinner } from '@/components/ui/Spinner'
import { Pagination } from '@/components/ui/Pagination'
import { EmptyState } from '@/components/shared/EmptyState'
import { MultiSelect } from '@/components/reports/MultiSelect'
import { DateRange } from '@/components/reports/DateRange'
import { BarList, ExportButton, Panel, SortHeader, StatCard, useDebounced } from '@/components/reports/ReportWidgets'
import { formatDate, formatDateTime } from '@/utils/format'
import {
  RECORD_TYPE_COLORS,
  RECORD_TYPE_LABELS,
  RECORD_TYPE_PATHS,
  statusColor,
  statusLabel,
  statusOptions,
} from '@/utils/reportLabels'
import type { RecordFilterState, RecordParams, RecordSortField, ReportRecordType } from '@/types/report'

const PAGE_SIZE = 50

function defaults(): RecordFilterState {
  return {
    recordTypes: [], statuses: [], situation: '', clientId: '', collaboratorId: '', portId: '',
    billing: '', search: '', dateFrom: '', dateTo: '', createdFrom: '', createdTo: '',
    completedFrom: '', completedTo: '', sortBy: 'created_at', sortDir: 'desc',
  }
}

const RECORD_TYPE_OPTIONS = (Object.keys(RECORD_TYPE_LABELS) as ReportRecordType[]).map((t) => ({ value: t, label: RECORD_TYPE_LABELS[t] }))

export default function RecordsReport() {
  const [f, setF] = useState<RecordFilterState>(() => filterStore.reportRecords ?? defaults())
  const [page, setPage] = useState(1)

  function update(patch: Partial<RecordFilterState>) {
    setF((prev) => {
      const next = { ...prev, ...patch }
      filterStore.reportRecords = next
      return next
    })
    setPage(1)
  }

  function reset() {
    filterStore.reportRecords = null
    setF(defaults())
    setPage(1)
  }

  function onSort(field: RecordSortField) {
    update(
      f.sortBy === field
        ? { sortDir: f.sortDir === 'asc' ? 'desc' : 'asc' }
        : { sortBy: field, sortDir: field === 'reference' || field === 'client_name' ? 'asc' : 'desc' },
    )
  }

  const search = useDebounced(f.search)

  const params: RecordParams = useMemo(() => ({
    record_type: f.recordTypes, status: f.statuses, situation: f.situation || undefined,
    client_id: f.clientId, collaborator_id: f.collaboratorId, port_id: f.portId,
    billing_completed: f.billing === '' ? undefined : f.billing === 'true',
    search, date_from: f.dateFrom, date_to: f.dateTo, created_from: f.createdFrom, created_to: f.createdTo,
    completed_from: f.completedFrom, completed_to: f.completedTo, sort_by: f.sortBy, sort_dir: f.sortDir,
  }), [f.recordTypes, f.statuses, f.situation, f.clientId, f.collaboratorId, f.portId, f.billing, search,
    f.dateFrom, f.dateTo, f.createdFrom, f.createdTo, f.completedFrom, f.completedTo, f.sortBy, f.sortDir])

  const { data, isLoading, isFetching } = useRecordsReport({ ...params, page, page_size: PAGE_SIZE })
  const summaryParams = useMemo(() => {
    const { sort_by: _sb, sort_dir: _sd, ...rest } = params
    return rest
  }, [params])
  const { data: summary } = useRecordsSummary(summaryParams)
  const exportMutation = useExportRecords()

  const { data: users } = useUserList(true, false)
  const { data: clients } = useClientList({ page_size: 500 })
  const { data: ports } = usePortList()

  const selectCls = 'w-full border border-slate-300 rounded-md px-3 py-1.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-brand-500'
  const sortProps = { sortBy: f.sortBy, sortDir: f.sortDir, onSort }
  const portItems = ports ?? []

  return (
    <div className="space-y-4">
      <Panel>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-6 gap-3">
          <div className="sm:col-span-2">
            <span className="block text-xs font-medium text-slate-500 mb-1">Busca</span>
            <input
              type="search"
              value={f.search}
              onChange={(e) => update({ search: e.target.value })}
              placeholder="Referência ou cliente..."
              className={selectCls}
            />
          </div>
          <MultiSelect
            label="Tipo de ficha"
            placeholder="Todos os tipos"
            options={RECORD_TYPE_OPTIONS}
            value={f.recordTypes}
            onChange={(v) => update({ recordTypes: v, statuses: [] })}
          />
          <div>
            <span className="block text-xs font-medium text-slate-500 mb-1">Situação</span>
            <select value={f.situation} onChange={(e) => update({ situation: e.target.value as RecordFilterState['situation'] })} className={selectCls}>
              <option value="">Todas</option>
              <option value="open">Em aberto</option>
              <option value="completed">Concluídas</option>
              <option value="cancelled">Canceladas</option>
            </select>
          </div>
          <MultiSelect
            label="Status"
            placeholder="Todos os status"
            options={statusOptions(f.recordTypes as ReportRecordType[])}
            value={f.statuses}
            onChange={(v) => update({ statuses: v })}
          />
          <div>
            <span className="block text-xs font-medium text-slate-500 mb-1">Faturamento</span>
            <select value={f.billing} onChange={(e) => update({ billing: e.target.value as RecordFilterState['billing'] })} className={selectCls}>
              <option value="">Todos</option>
              <option value="false">Não faturadas</option>
              <option value="true">Faturadas</option>
            </select>
          </div>
          <div>
            <span className="block text-xs font-medium text-slate-500 mb-1">Cliente</span>
            <select value={f.clientId} onChange={(e) => update({ clientId: e.target.value })} className={selectCls}>
              <option value="">Todos os clientes</option>
              {(clients?.items ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          <div>
            <span className="block text-xs font-medium text-slate-500 mb-1">Responsável</span>
            <select value={f.collaboratorId} onChange={(e) => update({ collaboratorId: e.target.value })} className={selectCls}>
              <option value="">Todos</option>
              {(users?.items ?? []).map((u) => <option key={u.id} value={u.id}>{u.full_name}{u.is_active ? '' : ' (inativo)'}</option>)}
            </select>
          </div>
          <div>
            <span className="block text-xs font-medium text-slate-500 mb-1">Porto</span>
            <select value={f.portId} onChange={(e) => update({ portId: e.target.value })} className={selectCls}>
              <option value="">Todos os portos</option>
              {portItems.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </div>
        </div>
        <div className="flex flex-wrap items-end gap-x-6 gap-y-3 mt-4 pt-4 border-t border-slate-100">
          <DateRange label="Criadas em" value={{ from: f.createdFrom, to: f.createdTo }} onChange={(r) => update({ createdFrom: r.from, createdTo: r.to })} />
          <DateRange label="Concluídas em" presets={false} value={{ from: f.completedFrom, to: f.completedTo }} onChange={(r) => update({ completedFrom: r.from, completedTo: r.to })} />
          <DateRange label="Data da ficha" presets={false} value={{ from: f.dateFrom, to: f.dateTo }} onChange={(r) => update({ dateFrom: r.from, dateTo: r.to })} />
          <div className="flex items-center gap-3 ml-auto">
            <button type="button" onClick={reset} className="text-sm text-slate-500 hover:text-slate-800">Limpar filtros</button>
            <ExportButton onClick={() => exportMutation.mutate(params)} loading={exportMutation.isPending} error={exportMutation.isError} />
          </div>
        </div>
      </Panel>

      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
        <StatCard label="Total de fichas" value={summary?.total.toLocaleString('pt-BR') ?? '—'} />
        <StatCard label="Em aberto" value={summary?.open ?? '—'} tone="text-amber-600" />
        <StatCard label="Concluídas" value={summary?.completed ?? '—'} tone="text-green-700" />
        <StatCard label="Canceladas" value={summary?.cancelled ?? '—'} tone="text-red-700" />
        <StatCard label="Aguardando faturamento" value={summary?.billing_pending ?? '—'} tone="text-teal-700" hint="concluídas não faturadas" />
        <StatCard
          label="Tempo médio p/ concluir"
          value={summary?.avg_completion_days != null ? `${summary.avg_completion_days.toLocaleString('pt-BR')} d` : '—'}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Panel title="Por status">
          <BarList
            max={12}
            items={(summary?.by_status ?? []).map((s) => ({
              key: `${s.record_type}-${s.status}`,
              label: `${RECORD_TYPE_LABELS[s.record_type]} · ${statusLabel(s.record_type, s.status)}`,
              count: s.count,
              onClick: () => update({ recordTypes: [s.record_type], statuses: [s.status] }),
            }))}
          />
        </Panel>
        <Panel title="Principais clientes">
          <BarList
            items={(summary?.top_clients ?? []).map((c) => ({
              key: c.key, label: c.label ?? '—', count: c.count, onClick: () => update({ clientId: c.key }),
            }))}
          />
        </Panel>
        <Panel title="Por responsável">
          <BarList
            items={(summary?.by_collaborator ?? []).map((c) => ({
              key: c.key, label: c.label ?? '—', count: c.count,
              onClick: c.key !== 'none' ? () => update({ collaboratorId: c.key }) : undefined,
            }))}
          />
        </Panel>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-700">
            Fichas <span className="font-normal text-slate-400">({(data?.total ?? 0).toLocaleString('pt-BR')})</span>
          </h3>
          {isFetching && <Spinner size="sm" />}
        </div>
        {isLoading ? (
          <div className="flex justify-center py-16"><Spinner size="lg" /></div>
        ) : !data?.items.length ? (
          <EmptyState title="Nenhuma ficha encontrada" description="Ajuste os filtros." />
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500 uppercase tracking-wide whitespace-nowrap">
                <tr>
                  <SortHeader field="record_type" label="Tipo" {...sortProps} />
                  <SortHeader field="reference" label="Referência" {...sortProps} />
                  <SortHeader field="client_name" label="Cliente" {...sortProps} />
                  <SortHeader field="collaborator_name" label="Responsável" {...sortProps} />
                  <SortHeader field="status" label="Status" {...sortProps} />
                  <th className="px-3 py-2 text-left font-medium">Porto / Navio</th>
                  <SortHeader field="date" label="Data" {...sortProps} />
                  <SortHeader field="created_at" label="Criada" {...sortProps} />
                  <SortHeader field="completed_at" label="Concluída" {...sortProps} />
                  <th className="px-3 py-2 text-left font-medium">Faturada</th>
                  <th className="px-3 py-2 text-right font-medium" title="Dias em aberto (ou até a conclusão)">Dias</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((r) => (
                  <tr key={`${r.record_type}-${r.id}`} className="hover:bg-slate-50">
                    <td className="px-3 py-2">
                      <span className={`px-1.5 py-0.5 rounded text-[11px] font-medium ${RECORD_TYPE_COLORS[r.record_type]}`}>
                        {RECORD_TYPE_LABELS[r.record_type]}
                      </span>
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap">
                      <Link to={`${RECORD_TYPE_PATHS[r.record_type]}/${r.id}`} className="text-brand-700 hover:underline font-medium">
                        {r.reference ?? '(sem referência)'}
                      </Link>
                    </td>
                    <td className="px-3 py-2 max-w-[200px] truncate" title={r.client_name ?? ''}>{r.client_name ?? '—'}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">{r.collaborator_name ?? '—'}</td>
                    <td className="px-3 py-2 whitespace-nowrap">
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColor(r.record_type, r.status)}`}>
                        {statusLabel(r.record_type, r.status)}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-slate-600 max-w-[180px] truncate">
                      {[r.port_name, r.vessel].filter(Boolean).join(' · ') || '—'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">{formatDate(r.date)}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600 tabular-nums">{formatDateTime(r.created_at)}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600 tabular-nums">{formatDateTime(r.completed_at)}</td>
                    <td className="px-3 py-2">
                      {r.billing_completed ? (
                        <span className="text-green-700 text-xs font-medium">Sim</span>
                      ) : r.status === 'completed' ? (
                        <span className="text-amber-600 text-xs font-medium">Pendente</span>
                      ) : (
                        <span className="text-slate-300">—</span>
                      )}
                    </td>
                    <td className="px-3 py-2 text-right tabular-nums text-slate-600">{r.days_open ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {data && <Pagination page={data.page} pages={data.pages} total={data.total} pageSize={PAGE_SIZE} onPage={setPage} />}
      </div>
    </div>
  )
}

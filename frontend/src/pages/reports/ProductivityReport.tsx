import { useMemo, useState } from 'react'
import { useExportProductivity, useProductivityReport } from '@/hooks/useReports'
import { useUserList } from '@/hooks/useUsers'
import { filterStore } from '@/lib/filterStore'
import { Spinner } from '@/components/ui/Spinner'
import { EmptyState } from '@/components/shared/EmptyState'
import { MultiSelect } from '@/components/reports/MultiSelect'
import { DateRange, presetRange } from '@/components/reports/DateRange'
import { BarList, ExportButton, Panel, StatCard } from '@/components/reports/ReportWidgets'
import { formatDateTime } from '@/utils/format'
import { RECORD_TYPE_LABELS, ROLE_LABELS } from '@/utils/reportLabels'
import type { ProductivityFilterState, ProductivityParams, ProductivityRow, ReportRecordType } from '@/types/report'

function defaults(): ProductivityFilterState {
  const r = presetRange('month')
  return { dateFrom: r.from, dateTo: r.to, userIds: [], recordTypes: [], includeInactive: false }
}

const ALL_TYPES = Object.keys(RECORD_TYPE_LABELS) as ReportRecordType[]
const RECORD_TYPE_OPTIONS = ALL_TYPES.map((t) => ({ value: t, label: RECORD_TYPE_LABELS[t] }))

function byTypeTitle(counts: Record<string, number>): string {
  return Object.entries(counts)
    .map(([t, n]) => `${RECORD_TYPE_LABELS[t as ReportRecordType] ?? t}: ${n}`)
    .join('\n')
}

function Num({ value, tone }: { value: number; tone?: string }) {
  return <span className={value ? (tone ?? 'text-slate-800') : 'text-slate-300'}>{value.toLocaleString('pt-BR')}</span>
}

function Row({ r, total }: { r: ProductivityRow; total?: boolean }) {
  return (
    <tr className={total ? 'bg-slate-50 font-semibold border-t-2 border-slate-200' : 'hover:bg-slate-50'}>
      <td className="px-3 py-2 whitespace-nowrap">
        <p className="text-slate-800">{r.user_name}</p>
        {!total && (
          <p className="text-[11px] text-slate-400">
            {ROLE_LABELS[r.role] ?? r.role}
            {!r.is_active && ' · inativo'}
          </p>
        )}
      </td>
      <td className="px-3 py-2 text-right tabular-nums" title={byTypeTitle(r.created_by_type)}><Num value={r.created} /></td>
      <td className="px-3 py-2 text-right tabular-nums" title={byTypeTitle(r.completed_by_type)}><Num value={r.completed} tone="text-green-700" /></td>
      <td className="px-3 py-2 text-right tabular-nums text-slate-600">
        {r.avg_completion_days != null ? `${r.avg_completion_days.toLocaleString('pt-BR')} d` : '—'}
      </td>
      <td className="px-3 py-2 text-right tabular-nums"><Num value={r.open_now} tone="text-amber-600" /></td>
      <td className="px-3 py-2 text-right tabular-nums"><Num value={r.billing_pending} tone="text-teal-700" /></td>
      <td className="px-3 py-2 text-right tabular-nums"><Num value={r.changes} /></td>
      <td className="px-3 py-2 text-right tabular-nums"><Num value={r.status_changes} /></td>
      <td className="px-3 py-2 text-right tabular-nums"><Num value={r.notes} /></td>
      <td className="px-3 py-2 text-right tabular-nums"><Num value={r.files} /></td>
      <td className="px-3 py-2 text-right tabular-nums"><Num value={r.deletions} tone="text-red-700" /></td>
      <td className="px-3 py-2 text-right tabular-nums"><Num value={r.logins} /></td>
      <td className="px-3 py-2 whitespace-nowrap text-slate-500 text-xs tabular-nums">{total ? '' : formatDateTime(r.last_activity)}</td>
    </tr>
  )
}

export default function ProductivityReport() {
  const [f, setF] = useState<ProductivityFilterState>(() => filterStore.reportProductivity ?? defaults())

  function update(patch: Partial<ProductivityFilterState>) {
    setF((prev) => {
      const next = { ...prev, ...patch }
      filterStore.reportProductivity = next
      return next
    })
  }

  const params: ProductivityParams = useMemo(() => ({
    date_from: f.dateFrom, date_to: f.dateTo, user_id: f.userIds, record_type: f.recordTypes,
    include_inactive: f.includeInactive || undefined,
  }), [f])

  const { data, isLoading, isFetching } = useProductivityReport(params)
  const exportMutation = useExportProductivity()
  const { data: users } = useUserList(true, false)
  const userOptions = (users?.items ?? []).map((u) => ({ value: u.id, label: u.is_active ? u.full_name : `${u.full_name} (inativo)` }))

  const totals = data?.totals
  const rows = data?.rows ?? []

  return (
    <div className="space-y-4">
      <Panel>
        <div className="flex flex-wrap items-end gap-x-6 gap-y-3">
          <DateRange label="Período" value={{ from: f.dateFrom, to: f.dateTo }} onChange={(r) => update({ dateFrom: r.from, dateTo: r.to })} />
          <MultiSelect className="w-52" label="Colaboradores" placeholder="Todos" options={userOptions} value={f.userIds} onChange={(v) => update({ userIds: v })} />
          <MultiSelect className="w-48" label="Tipo de ficha" placeholder="Todos os tipos" options={RECORD_TYPE_OPTIONS} value={f.recordTypes} onChange={(v) => update({ recordTypes: v })} />
          <label className="flex items-center gap-2 text-sm text-slate-600 pb-1.5">
            <input
              type="checkbox"
              checked={f.includeInactive}
              onChange={(e) => update({ includeInactive: e.target.checked })}
              className="rounded border-slate-300 text-brand-600 focus:ring-brand-500"
            />
            Incluir inativos
          </label>
          <div className="ml-auto">
            <ExportButton onClick={() => exportMutation.mutate(params)} loading={exportMutation.isPending} error={exportMutation.isError} />
          </div>
        </div>
        <p className="text-xs text-slate-400 mt-3">
          Fichas contam para o responsável (colaborador) da ficha. “Em aberto” e “Aguardando faturamento” mostram a
          situação atual; as demais colunas consideram o período selecionado.
        </p>
      </Panel>

      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
        <StatCard label="Fichas criadas" value={totals?.created ?? '—'} />
        <StatCard label="Fichas concluídas" value={totals?.completed ?? '—'} tone="text-green-700" />
        <StatCard
          label="Tempo médio p/ concluir"
          value={totals?.avg_completion_days != null ? `${totals.avg_completion_days.toLocaleString('pt-BR')} d` : '—'}
        />
        <StatCard label="Em aberto (agora)" value={totals?.open_now ?? '—'} tone="text-amber-600" />
        <StatCard label="Alterações" value={totals?.changes ?? '—'} tone="text-blue-700" hint={`${totals?.status_changes ?? 0} de status`} />
        <StatCard label="Notas e anexos" value={(totals?.notes ?? 0) + (totals?.files ?? 0)} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Panel title="Concluídas por colaborador">
          <BarList
            items={rows.filter((r) => r.completed > 0).map((r) => ({ key: r.user_id, label: r.user_name, count: r.completed }))}
            empty="Nenhuma ficha concluída no período"
          />
        </Panel>
        <Panel title="Alterações por colaborador">
          <BarList
            items={[...rows].sort((a, b) => b.changes - a.changes).filter((r) => r.changes > 0)
              .map((r) => ({ key: r.user_id, label: r.user_name, count: r.changes }))}
            empty="Nenhuma alteração no período"
          />
        </Panel>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-700">Desempenho por colaborador</h3>
          {isFetching && <Spinner size="sm" />}
        </div>
        {isLoading ? (
          <div className="flex justify-center py-16"><Spinner size="lg" /></div>
        ) : rows.length === 0 ? (
          <EmptyState title="Nenhum colaborador encontrado" />
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500 uppercase tracking-wide whitespace-nowrap">
                <tr>
                  <th className="px-3 py-2 text-left font-medium">Colaborador</th>
                  <th className="px-3 py-2 text-right font-medium">Criadas</th>
                  <th className="px-3 py-2 text-right font-medium">Concluídas</th>
                  <th className="px-3 py-2 text-right font-medium">Tempo médio</th>
                  <th className="px-3 py-2 text-right font-medium">Em aberto</th>
                  <th className="px-3 py-2 text-right font-medium">Aguard. fat.</th>
                  <th className="px-3 py-2 text-right font-medium">Alterações</th>
                  <th className="px-3 py-2 text-right font-medium">Status</th>
                  <th className="px-3 py-2 text-right font-medium">Notas</th>
                  <th className="px-3 py-2 text-right font-medium">Anexos</th>
                  <th className="px-3 py-2 text-right font-medium">Exclusões</th>
                  <th className="px-3 py-2 text-right font-medium">Logins</th>
                  <th className="px-3 py-2 text-left font-medium">Última atividade</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((r) => <Row key={r.user_id} r={r} />)}
                {totals && <Row r={totals} total />}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

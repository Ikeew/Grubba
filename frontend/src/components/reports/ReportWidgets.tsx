import { useEffect, useState, type ReactNode } from 'react'
import { Button } from '@/components/ui/Button'

export function useDebounced<T>(value: T, delay = 350): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const t = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(t)
  }, [value, delay])
  return debounced
}

export function Panel({ title, children, className = '', action }: { title?: string; children: ReactNode; className?: string; action?: ReactNode }) {
  return (
    <div className={`bg-white border border-slate-200 rounded-lg ${className}`}>
      {(title || action) && (
        <div className="flex items-center justify-between px-4 pt-4">
          {title && <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wider">{title}</h3>}
          {action}
        </div>
      )}
      <div className="p-4">{children}</div>
    </div>
  )
}

export function StatCard({ label, value, hint, tone = 'text-slate-900' }: { label: string; value: ReactNode; hint?: string; tone?: string }) {
  return (
    <div className="bg-white border border-slate-200 rounded-lg px-4 py-3">
      <p className="text-xs text-slate-500">{label}</p>
      <p className={`text-2xl font-bold mt-0.5 tabular-nums ${tone}`}>{value}</p>
      {hint && <p className="text-xs text-slate-400 mt-0.5">{hint}</p>}
    </div>
  )
}

interface BarItem {
  key: string
  label: string
  count: number
  onClick?: () => void
}

/** Horizontal bar list — label, proportional bar, value. */
export function BarList({ items, empty = 'Sem dados no período', max = 10 }: { items: BarItem[]; empty?: string; max?: number }) {
  const shown = items.slice(0, max)
  const top = Math.max(1, ...shown.map((i) => i.count))
  if (shown.length === 0) return <p className="text-sm text-slate-400 py-4 text-center">{empty}</p>
  return (
    <ul className="space-y-2">
      {shown.map((item) => (
        <li key={item.key}>
          <button
            type="button"
            disabled={!item.onClick}
            onClick={item.onClick}
            className="w-full text-left group disabled:cursor-default"
            title={item.onClick ? 'Clique para filtrar' : undefined}
          >
            <div className="flex justify-between text-xs mb-0.5">
              <span className={`truncate text-slate-700 ${item.onClick ? 'group-hover:text-brand-700' : ''}`}>{item.label}</span>
              <span className="tabular-nums text-slate-500 ml-2">{item.count.toLocaleString('pt-BR')}</span>
            </div>
            <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
              <div className="h-full rounded-full bg-brand-500" style={{ width: `${(item.count / top) * 100}%` }} />
            </div>
          </button>
        </li>
      ))}
    </ul>
  )
}

/** Vertical bars per day; fills missing days with zero so gaps are visible. */
export function DailyChart({ data }: { data: { day: string; count: number }[] }) {
  if (data.length === 0) return <p className="text-sm text-slate-400 py-10 text-center">Sem atividade no período</p>

  const byDay = new Map(data.map((d) => [d.day, d.count]))
  const start = new Date(data[0].day + 'T00:00:00')
  const end = new Date(data[data.length - 1].day + 'T00:00:00')
  const days: { day: string; count: number }[] = []
  const span = Math.round((end.getTime() - start.getTime()) / 86_400_000)
  if (span <= 400) {
    for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
      const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
      days.push({ day: key, count: byDay.get(key) ?? 0 })
    }
  } else {
    days.push(...data)
  }
  const top = Math.max(1, ...days.map((d) => d.count))
  const fmt = (iso: string) => new Date(iso + 'T00:00:00').toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' })

  return (
    <div>
      <div className="flex items-end gap-px h-40" role="img" aria-label="Eventos por dia">
        {days.map((d) => (
          <div key={d.day} className="flex-1 h-full flex items-end group relative min-w-[2px]">
            <div
              className="w-full rounded-t-sm bg-brand-500 group-hover:bg-brand-700 transition-colors"
              style={{ height: `${Math.max(d.count ? 2 : 0, (d.count / top) * 100)}%` }}
            />
            <div className="pointer-events-none absolute bottom-full left-1/2 -translate-x-1/2 mb-1 hidden group-hover:block whitespace-nowrap rounded bg-slate-900 px-2 py-1 text-xs text-white z-10">
              {fmt(d.day)}: {d.count.toLocaleString('pt-BR')}
            </div>
          </div>
        ))}
      </div>
      <div className="flex justify-between text-[11px] text-slate-400 mt-1">
        <span>{fmt(days[0].day)}</span>
        <span>máx. {top.toLocaleString('pt-BR')}/dia</span>
        <span>{fmt(days[days.length - 1].day)}</span>
      </div>
    </div>
  )
}

export function ExportButton({ onClick, loading, error }: { onClick: () => void; loading: boolean; error?: boolean }) {
  return (
    <div className="flex items-center gap-2">
      {error && <span className="text-xs text-red-600">Falha ao gerar o arquivo</span>}
      <Button variant="secondary" onClick={onClick} loading={loading}>
        {!loading && (
          <svg className="h-4 w-4 text-green-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M3.375 19.5h17.25m-17.25 0a1.125 1.125 0 0 1-1.125-1.125M3.375 19.5h7.5c.621 0 1.125-.504 1.125-1.125m-9.75 0V5.625m0 12.75v-1.5c0-.621.504-1.125 1.125-1.125m18.375 2.625V5.625m0 12.75c0 .621-.504 1.125-1.125 1.125m1.125-1.125v-1.5c0-.621-.504-1.125-1.125-1.125m0 3.75h-7.5A1.125 1.125 0 0 1 12 18.375m9.75-12.75c0-.621-.504-1.125-1.125-1.125H3.375c-.621 0-1.125.504-1.125 1.125m19.5 0v1.5c0 .621-.504 1.125-1.125 1.125M2.25 5.625v1.5c0 .621.504 1.125 1.125 1.125m0 0h17.25m-17.25 0h7.5c.621 0 1.125.504 1.125 1.125M3.375 8.25c-.621 0-1.125.504-1.125 1.125v1.5c0 .621.504 1.125 1.125 1.125m17.25-3.75h-7.5c-.621 0-1.125.504-1.125 1.125m8.625-1.125c.621 0 1.125.504 1.125 1.125v1.5c0 .621-.504 1.125-1.125 1.125m-17.25 0h7.5m-7.5 0c-.621 0-1.125.504-1.125 1.125v1.5c0 .621.504 1.125 1.125 1.125M12 10.875v-1.5m0 1.5c0 .621-.504 1.125-1.125 1.125M12 10.875c0 .621.504 1.125 1.125 1.125m-2.25 0c.621 0 1.125.504 1.125 1.125M13.125 12h7.5m-7.5 0c-.621 0-1.125.504-1.125 1.125M20.625 12c.621 0 1.125.504 1.125 1.125v1.5c0 .621-.504 1.125-1.125 1.125m-17.25 0h7.5M12 14.625v-1.5m0 1.5c0 .621-.504 1.125-1.125 1.125M12 14.625c0 .621.504 1.125 1.125 1.125m-2.25 0c.621 0 1.125.504 1.125 1.125m0 1.5v-1.5m0 0c0-.621.504-1.125 1.125-1.125m0 0h7.5" />
          </svg>
        )}
        Exportar Excel
      </Button>
    </div>
  )
}

export function SortHeader<T extends string>({
  field,
  label,
  sortBy,
  sortDir,
  onSort,
  className = '',
}: {
  field: T
  label: string
  sortBy: T
  sortDir: 'asc' | 'desc'
  onSort: (f: T) => void
  className?: string
}) {
  const active = sortBy === field
  return (
    <th className={`px-3 py-2 text-left font-medium ${className}`}>
      <button type="button" onClick={() => onSort(field)} className="inline-flex items-center gap-1 hover:text-slate-900">
        {label}
        <span className={`text-[10px] ${active ? 'text-brand-600' : 'text-slate-300'}`}>
          {active ? (sortDir === 'asc' ? '▲' : '▼') : '↕'}
        </span>
      </button>
    </th>
  )
}

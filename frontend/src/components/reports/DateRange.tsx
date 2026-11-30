function pad(n: number) {
  return String(n).padStart(2, '0')
}

/** Local-time YYYY-MM-DD (toISOString would shift to UTC). */
export function toISODate(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export interface Range {
  from: string
  to: string
}

type PresetKey = 'today' | '7d' | '30d' | 'month' | 'last_month' | 'year' | 'all'

const PRESET_LABELS: Record<PresetKey, string> = {
  today: 'Hoje',
  '7d': '7 dias',
  '30d': '30 dias',
  month: 'Este mês',
  last_month: 'Mês passado',
  year: 'Este ano',
  all: 'Tudo',
}

export function presetRange(key: PresetKey): Range {
  const now = new Date()
  const today = toISODate(now)
  switch (key) {
    case 'today':
      return { from: today, to: today }
    case '7d':
      return { from: toISODate(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 6)), to: today }
    case '30d':
      return { from: toISODate(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 29)), to: today }
    case 'month':
      return { from: toISODate(new Date(now.getFullYear(), now.getMonth(), 1)), to: today }
    case 'last_month':
      return {
        from: toISODate(new Date(now.getFullYear(), now.getMonth() - 1, 1)),
        to: toISODate(new Date(now.getFullYear(), now.getMonth(), 0)),
      }
    case 'year':
      return { from: toISODate(new Date(now.getFullYear(), 0, 1)), to: today }
    case 'all':
      return { from: '', to: '' }
  }
}

interface Props {
  label: string
  value: Range
  onChange: (r: Range) => void
  presets?: boolean
}

export function DateRange({ label, value, onChange, presets = true }: Props) {
  const active = presets
    ? (Object.keys(PRESET_LABELS) as PresetKey[]).find((k) => {
        const r = presetRange(k)
        return r.from === value.from && r.to === value.to
      })
    : undefined

  const inputCls =
    'border border-slate-300 rounded-md px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500'

  return (
    <div>
      <span className="block text-xs font-medium text-slate-500 mb-1">{label}</span>
      <div className="flex flex-wrap items-center gap-2">
        <input
          type="date"
          value={value.from}
          max={value.to || undefined}
          onChange={(e) => onChange({ ...value, from: e.target.value })}
          className={inputCls}
          aria-label={`${label} — início`}
        />
        <span className="text-slate-400 text-sm">até</span>
        <input
          type="date"
          value={value.to}
          min={value.from || undefined}
          onChange={(e) => onChange({ ...value, to: e.target.value })}
          className={inputCls}
          aria-label={`${label} — fim`}
        />
        {presets && (
          <div className="flex flex-wrap gap-1">
            {(Object.keys(PRESET_LABELS) as PresetKey[]).map((k) => (
              <button
                key={k}
                type="button"
                onClick={() => onChange(presetRange(k))}
                className={`px-2 py-1 text-xs rounded-md border transition-colors ${
                  active === k
                    ? 'bg-brand-600 border-brand-600 text-white'
                    : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                {PRESET_LABELS[k]}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

import { useEffect, useRef, useState } from 'react'

interface Option {
  value: string
  label: string
}

interface Props {
  options: Option[]
  value: string[]
  onChange: (values: string[]) => void
  /** Shown when nothing is selected (= no filter applied). */
  placeholder: string
  label?: string
  className?: string
}

/** Multi-select dropdown where an empty selection means "all" (filter not applied). */
export function MultiSelect({ options, value, onChange, placeholder, label, className = '' }: Props) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  useEffect(() => {
    if (!open) setQuery('')
  }, [open])

  function toggle(v: string) {
    onChange(value.includes(v) ? value.filter((x) => x !== v) : [...value, v])
  }

  const display =
    value.length === 0
      ? placeholder
      : value.length === 1
        ? (options.find((o) => o.value === value[0])?.label ?? '1 selecionado')
        : `${value.length} selecionados`

  const visible = query
    ? options.filter((o) => o.label.toLowerCase().includes(query.toLowerCase()))
    : options

  return (
    <div ref={ref} className={`relative ${className}`}>
      {label && <span className="block text-xs font-medium text-slate-500 mb-1">{label}</span>}
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className={`w-full flex items-center justify-between gap-1 border rounded-md px-3 py-1.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500 hover:bg-slate-50 transition-colors ${
          value.length ? 'border-brand-400 text-brand-700' : 'border-slate-300 text-slate-700'
        }`}
      >
        <span className="truncate">{display}</span>
        <svg className="w-4 h-4 text-slate-400 flex-shrink-0" viewBox="0 0 20 20" fill="currentColor">
          <path fillRule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clipRule="evenodd" />
        </svg>
      </button>

      {open && (
        <div className="absolute z-50 mt-1 w-64 bg-white border border-slate-200 rounded-md shadow-lg">
          {options.length > 8 && (
            <div className="p-2 border-b border-slate-100">
              <input
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Buscar..."
                className="w-full border border-slate-200 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
            </div>
          )}
          <div className="flex items-center justify-between px-3 py-2 border-b border-slate-100">
            <button
              type="button"
              onClick={() => onChange(options.map((o) => o.value))}
              className="text-xs text-brand-600 hover:text-brand-800 font-medium"
            >
              Marcar todos
            </button>
            <button type="button" onClick={() => onChange([])} className="text-xs text-slate-500 hover:text-slate-700">
              Limpar
            </button>
          </div>
          <div className="max-h-64 overflow-y-auto py-1">
            {visible.map((opt) => (
              <label key={opt.value} className="flex items-center gap-2 px-3 py-1.5 hover:bg-slate-50 cursor-pointer">
                <input
                  type="checkbox"
                  checked={value.includes(opt.value)}
                  onChange={() => toggle(opt.value)}
                  className="rounded border-slate-300 text-brand-600 focus:ring-brand-500"
                />
                <span className="text-sm text-slate-700">{opt.label}</span>
              </label>
            ))}
            {visible.length === 0 && <p className="px-3 py-2 text-sm text-slate-400">Nada encontrado</p>}
          </div>
        </div>
      )}
    </div>
  )
}

import { useState } from 'react'
import { PageHeader } from '@/components/layout/PageHeader'
import { filterStore } from '@/lib/filterStore'
import ActivityReport from './ActivityReport'
import RecordsReport from './RecordsReport'
import ProductivityReport from './ProductivityReport'

type Tab = 'activity' | 'records' | 'productivity'

const TABS: { key: Tab; label: string; description: string }[] = [
  { key: 'activity', label: 'Atividades', description: 'Tudo o que aconteceu no sistema: quem fez, quando e o que mudou' },
  { key: 'records', label: 'Fichas', description: 'Exportação, importação e desconsolidação consolidadas' },
  { key: 'productivity', label: 'Produtividade', description: 'Desempenho por colaborador no período' },
]

export default function ReportsPage() {
  const [tab, setTab] = useState<Tab>((filterStore.reportsTab as Tab) || 'activity')
  const current = TABS.find((t) => t.key === tab) ?? TABS[0]

  return (
    <div>
      <PageHeader title="Relatórios" description={current.description} />

      <div className="flex gap-1 mb-4 border-b border-slate-200">
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => {
              filterStore.reportsTab = t.key
              setTab(t.key)
            }}
            className={`px-5 py-2.5 text-sm font-medium border-b-2 transition-colors -mb-px ${
              tab === t.key ? 'border-brand-600 text-brand-700' : 'border-transparent text-slate-500 hover:text-slate-700'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'activity' && <ActivityReport />}
      {tab === 'records' && <RecordsReport />}
      {tab === 'productivity' && <ProductivityReport />}
    </div>
  )
}

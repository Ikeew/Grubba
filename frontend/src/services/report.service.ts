import { api } from '@/lib/axios'
import type { PaginatedResponse } from '@/types/common'
import type {
  ActivityParams,
  ActivitySummary,
  AuditLogEntry,
  ProductivityParams,
  ProductivityReport,
  RecordParams,
  RecordRow,
  RecordSummary,
} from '@/types/report'

/** Strip empty strings / empty arrays so they don't reach the API as filters. */
function clean<T extends object>(params: T): Partial<T> {
  const out: Record<string, unknown> = {}
  for (const [k, v] of Object.entries(params)) {
    if (v === '' || v === undefined || v === null) continue
    if (Array.isArray(v) && v.length === 0) continue
    out[k] = v
  }
  return out as Partial<T>
}

async function download(url: string, params: object, fallbackName: string): Promise<void> {
  const res = await api.get<Blob>(url, { params: clean(params), responseType: 'blob' })
  const disposition = String(res.headers['content-disposition'] ?? '')
  const match = disposition.match(/filename="?([^";]+)"?/)
  const filename = match?.[1] ?? fallbackName
  const href = URL.createObjectURL(res.data)
  const a = document.createElement('a')
  a.href = href
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(href)
}

export const reportService = {
  async activity(params: ActivityParams): Promise<PaginatedResponse<AuditLogEntry>> {
    const { data } = await api.get('/reports/activity', { params: clean(params) })
    return data
  },
  async activitySummary(params: ActivityParams): Promise<ActivitySummary> {
    const { data } = await api.get('/reports/activity/summary', { params: clean(params) })
    return data
  },
  exportActivity(params: ActivityParams): Promise<void> {
    return download('/reports/activity/export', params, 'relatorio-atividades.xlsx')
  },

  async records(params: RecordParams): Promise<PaginatedResponse<RecordRow>> {
    const { data } = await api.get('/reports/records', { params: clean(params) })
    return data
  },
  async recordsSummary(params: RecordParams): Promise<RecordSummary> {
    const { data } = await api.get('/reports/records/summary', { params: clean(params) })
    return data
  },
  exportRecords(params: RecordParams): Promise<void> {
    return download('/reports/records/export', params, 'relatorio-fichas.xlsx')
  },

  async productivity(params: ProductivityParams): Promise<ProductivityReport> {
    const { data } = await api.get('/reports/productivity', { params: clean(params) })
    return data
  },
  exportProductivity(params: ProductivityParams): Promise<void> {
    return download('/reports/productivity/export', params, 'relatorio-produtividade.xlsx')
  },
}

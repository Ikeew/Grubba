import type { AuditAction, AuditEntity, ReportRecordType } from '@/types/report'
import { formatDateTime, formatFieldName, formatFieldValue } from '@/utils/format'
import {
  DECONSOLIDATION_STATUS_COLORS,
  DECONSOLIDATION_STATUS_LABELS,
  EXPORT_STATUS_COLORS,
  EXPORT_STATUS_LABELS,
  IMPORT_STATUS_COLORS,
  IMPORT_STATUS_LABELS,
} from '@/utils/constants'

export const ACTION_LABELS: Record<AuditAction, string> = {
  create: 'Criação',
  update: 'Edição',
  status_change: 'Mudança de status',
  billing: 'Faturamento',
  delete: 'Exclusão',
  flag: 'Flag',
  login: 'Login',
  login_failed: 'Falha de login',
  password_change: 'Troca de senha',
}

export const ACTION_COLORS: Record<AuditAction, string> = {
  create: 'bg-green-100 text-green-700',
  update: 'bg-blue-100 text-blue-700',
  status_change: 'bg-purple-100 text-purple-700',
  billing: 'bg-teal-100 text-teal-700',
  delete: 'bg-red-100 text-red-700',
  flag: 'bg-amber-100 text-amber-700',
  login: 'bg-slate-100 text-slate-600',
  login_failed: 'bg-rose-100 text-rose-700',
  password_change: 'bg-orange-100 text-orange-700',
}

export const ENTITY_LABELS: Record<AuditEntity, string> = {
  export: 'Ficha de exportação',
  import: 'Ficha de importação',
  deconsolidation: 'Ficha de desconsolidação',
  client: 'Cliente',
  port: 'Porto',
  user: 'Usuário',
  note: 'Nota',
  file: 'Anexo',
  auth: 'Autenticação',
}

export const RECORD_TYPE_LABELS: Record<ReportRecordType, string> = {
  export: 'Exportação',
  import: 'Importação',
  deconsolidation: 'Desconsolidação',
}

export const RECORD_TYPE_COLORS: Record<ReportRecordType, string> = {
  export: 'bg-blue-100 text-blue-700',
  import: 'bg-indigo-100 text-indigo-700',
  deconsolidation: 'bg-cyan-100 text-cyan-700',
}

export const RECORD_TYPE_PATHS: Record<ReportRecordType, string> = {
  export: '/exports',
  import: '/imports',
  deconsolidation: '/deconsolidations',
}

export const ROLE_LABELS: Record<string, string> = {
  admin: 'Administrador',
  manager: 'Gerente',
  collaborator: 'Colaborador',
}

const STATUS_LABELS_BY_TYPE: Record<ReportRecordType, Record<string, string>> = {
  export: EXPORT_STATUS_LABELS,
  import: IMPORT_STATUS_LABELS,
  deconsolidation: DECONSOLIDATION_STATUS_LABELS,
}

const STATUS_COLORS_BY_TYPE: Record<ReportRecordType, Record<string, string>> = {
  export: EXPORT_STATUS_COLORS,
  import: IMPORT_STATUS_COLORS,
  deconsolidation: DECONSOLIDATION_STATUS_COLORS,
}

export function statusLabel(type: ReportRecordType, status: string): string {
  return STATUS_LABELS_BY_TYPE[type]?.[status] ?? status
}

export function statusColor(type: ReportRecordType, status: string): string {
  return STATUS_COLORS_BY_TYPE[type]?.[status] ?? 'bg-slate-100 text-slate-600'
}

/** Status options for the given record types, de-duplicated by value. */
export function statusOptions(types: ReportRecordType[]): { value: string; label: string }[] {
  const selected = types.length ? types : (Object.keys(STATUS_LABELS_BY_TYPE) as ReportRecordType[])
  const seen = new Map<string, string>()
  for (const t of selected) {
    for (const [value, label] of Object.entries(STATUS_LABELS_BY_TYPE[t])) {
      if (!seen.has(value)) seen.set(value, label)
    }
  }
  return [...seen.entries()]
    .map(([value, label]) => ({ value, label }))
    .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))
}

export const ENTITY_FIELD_LABELS: Record<string, string> = {
  name: 'Nome',
  cnpj: 'CNPJ',
  email: 'E-mail',
  phone: 'Telefone',
  address: 'Endereço',
  notes: 'Observações',
  is_active: 'Ativo',
  full_name: 'Nome completo',
  role: 'Perfil',
  content: 'Conteúdo',
  flag: 'Flag',
  billing_completed: 'Faturado',
  completed_at: 'Concluído em',
  client_id: 'Cliente',
  ets: 'ETS',
  consignee: 'Consignatário',
  master_bl: 'AWB/BL Master',
  house_bl: 'AWB/BL House',
  agency: 'Agência',
}

const VALUE_LABELS: Record<string, string> = {
  red: 'Vermelha',
  yellow: 'Amarela',
  admin: 'Administrador',
  manager: 'Gerente',
  collaborator: 'Colaborador',
  importacao: 'Importação',
  exportacao: 'Exportação',
}

const ISO_DATETIME = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/

export function fieldLabel(field: string | null): string {
  if (!field) return ''
  return ENTITY_FIELD_LABELS[field] ?? formatFieldName(field)
}

export function fieldValue(field: string | null, value: string | null): string {
  if (value === null || value === undefined || value === '') return '—'
  if (VALUE_LABELS[value]) return VALUE_LABELS[value]
  if (ISO_DATETIME.test(value)) return formatDateTime(value)
  if (field === 'status') {
    for (const labels of Object.values(STATUS_LABELS_BY_TYPE)) {
      if (labels[value]) return labels[value]
    }
  }
  if (field === 'services') {
    // Backfilled rows use a Python list repr; new audit rows store "a, b"
    if (value.startsWith('[')) return formatFieldValue('services', value)
    return formatFieldValue('services', JSON.stringify(value.split(',').map((s) => s.trim())))
  }
  return formatFieldValue(field ?? '', value)
}

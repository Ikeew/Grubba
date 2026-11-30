export type AuditAction =
  | 'create'
  | 'update'
  | 'status_change'
  | 'billing'
  | 'delete'
  | 'flag'
  | 'login'
  | 'login_failed'
  | 'password_change'

export type AuditEntity =
  | 'export'
  | 'import'
  | 'deconsolidation'
  | 'client'
  | 'port'
  | 'user'
  | 'note'
  | 'file'
  | 'auth'

export type ReportRecordType = 'export' | 'import' | 'deconsolidation'

export interface AuditLogEntry {
  id: string
  created_at: string
  user_id: string | null
  user_name: string | null
  action: AuditAction
  entity_type: AuditEntity
  entity_id: string | null
  entity_label: string | null
  record_type: ReportRecordType | null
  record_id: string | null
  record_reference: string | null
  client_id: string | null
  client_name: string | null
  field_name: string | null
  old_value: string | null
  new_value: string | null
  description: string | null
  ip_address: string | null
  record_exists: boolean
}

export interface CountItem {
  key: string
  label: string | null
  count: number
}

export interface ActivitySummary {
  total: number
  unique_users: number
  by_action: CountItem[]
  by_entity: CountItem[]
  by_user: CountItem[]
  by_day: { day: string; count: number }[]
  fields: string[]
}

export interface ActivityParams {
  page?: number
  page_size?: number
  date_from?: string
  date_to?: string
  user_id?: string[]
  action?: string[]
  entity_type?: string[]
  record_type?: string[]
  client_id?: string
  record_id?: string
  field_name?: string
  search?: string
  sort?: 'asc' | 'desc'
}

export interface RecordRow {
  record_type: ReportRecordType
  id: string
  reference: string | null
  client_id: string | null
  client_name: string | null
  collaborator_id: string | null
  collaborator_name: string | null
  port_name: string | null
  status: string
  modality: string | null
  vessel: string | null
  shipping_company: string | null
  date: string | null
  created_at: string
  completed_at: string | null
  billing_completed: boolean
  days_open: number | null
}

export type RecordSortField =
  | 'created_at'
  | 'completed_at'
  | 'reference'
  | 'client_name'
  | 'collaborator_name'
  | 'status'
  | 'date'
  | 'record_type'

export interface RecordParams {
  page?: number
  page_size?: number
  record_type?: string[]
  status?: string[]
  situation?: 'open' | 'completed' | 'cancelled'
  client_id?: string
  collaborator_id?: string
  port_id?: string
  billing_completed?: boolean
  search?: string
  date_from?: string
  date_to?: string
  created_from?: string
  created_to?: string
  completed_from?: string
  completed_to?: string
  sort_by?: RecordSortField
  sort_dir?: 'asc' | 'desc'
}

export interface RecordSummary {
  total: number
  open: number
  completed: number
  cancelled: number
  billing_pending: number
  avg_completion_days: number | null
  by_type: CountItem[]
  by_status: { record_type: ReportRecordType; status: string; count: number }[]
  top_clients: CountItem[]
  by_collaborator: CountItem[]
}

export interface ProductivityRow {
  user_id: string
  user_name: string
  role: string
  is_active: boolean
  created: number
  created_by_type: Record<string, number>
  completed: number
  completed_by_type: Record<string, number>
  open_now: number
  billing_pending: number
  avg_completion_days: number | null
  changes: number
  status_changes: number
  notes: number
  files: number
  deletions: number
  logins: number
  last_login: string | null
  last_activity: string | null
}

export interface ProductivityReport {
  rows: ProductivityRow[]
  totals: ProductivityRow
}

export interface ProductivityParams {
  date_from?: string
  date_to?: string
  user_id?: string[]
  record_type?: string[]
  include_inactive?: boolean
}

// ── UI filter state (persisted in filterStore across navigation) ────────────

export interface ActivityFilterState {
  dateFrom: string
  dateTo: string
  userIds: string[]
  actions: string[]
  entityTypes: string[]
  recordTypes: string[]
  clientId: string
  fieldName: string
  search: string
  sort: 'asc' | 'desc'
}

export interface RecordFilterState {
  recordTypes: string[]
  statuses: string[]
  situation: '' | 'open' | 'completed' | 'cancelled'
  clientId: string
  collaboratorId: string
  portId: string
  billing: '' | 'true' | 'false'
  search: string
  dateFrom: string
  dateTo: string
  createdFrom: string
  createdTo: string
  completedFrom: string
  completedTo: string
  sortBy: RecordSortField
  sortDir: 'asc' | 'desc'
}

export interface ProductivityFilterState {
  dateFrom: string
  dateTo: string
  userIds: string[]
  recordTypes: string[]
  includeInactive: boolean
}

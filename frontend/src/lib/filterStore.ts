import type { ActivityFilterState, ProductivityFilterState, RecordFilterState } from '@/types/report'

// Simple module-level store to persist list filters across route navigation
export const filterStore = {
  // Export filters
  exportCollaboratorId: '',
  exportStatuses: null as string[] | null,
  exportSearch: '',
  exportVessel: '',
  exportDateFrom: '',
  exportDateTo: '',
  exportEtsFrom: '',
  exportEtsTo: '',

  // Import filters
  importCollaboratorId: '',
  importStatuses: null as string[] | null,
  importSearch: '',
  importVessel: '',
  importDateFrom: '',
  importDateTo: '',
  importEtbFrom: '',
  importEtbTo: '',

  // Deconsolidation filters
  deconsolidationCollaboratorId: '',
  deconsolidationStatuses: null as string[] | null,
  deconsolidationSearch: '',
  deconsolidationDateFrom: '',
  deconsolidationDateTo: '',

  // Completed filters
  completedTab: 'exports' as string,
  completedClientSearch: '',
  completedReferenceSearch: '',
  completedCollaboratorId: '',
  completedCompletedFrom: '',
  completedCompletedTo: '',
  completedCreatedFrom: '',
  completedCreatedTo: '',

  // Billing filters
  billingCollaboratorId: '',
  billingTab: 'exports' as string,
  billingClientSearch: '',
  billingReferenceSearch: '',
  billingCompletedFrom: '',
  billingCompletedTo: '',
  billingCreatedFrom: '',
  billingCreatedTo: '',

  // Reports (admin) — null = not visited yet, page applies its defaults
  reportsTab: 'activity' as string,
  reportActivity: null as ActivityFilterState | null,
  reportRecords: null as RecordFilterState | null,
  reportProductivity: null as ProductivityFilterState | null,
}

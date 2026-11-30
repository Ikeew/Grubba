import { keepPreviousData, useMutation, useQuery } from '@tanstack/react-query'
import { reportService } from '@/services/report.service'
import type { ActivityParams, ProductivityParams, RecordParams } from '@/types/report'

export const REPORT_KEYS = {
  all: ['reports'] as const,
  activity: (params: object) => ['reports', 'activity', params] as const,
  activitySummary: (params: object) => ['reports', 'activity-summary', params] as const,
  records: (params: object) => ['reports', 'records', params] as const,
  recordsSummary: (params: object) => ['reports', 'records-summary', params] as const,
  productivity: (params: object) => ['reports', 'productivity', params] as const,
}

export function useActivityReport(params: ActivityParams) {
  return useQuery({
    queryKey: REPORT_KEYS.activity(params),
    queryFn: () => reportService.activity(params),
    placeholderData: keepPreviousData,
  })
}

export function useActivitySummary(params: ActivityParams) {
  return useQuery({
    queryKey: REPORT_KEYS.activitySummary(params),
    queryFn: () => reportService.activitySummary(params),
    placeholderData: keepPreviousData,
  })
}

export function useRecordsReport(params: RecordParams) {
  return useQuery({
    queryKey: REPORT_KEYS.records(params),
    queryFn: () => reportService.records(params),
    placeholderData: keepPreviousData,
  })
}

export function useRecordsSummary(params: RecordParams) {
  return useQuery({
    queryKey: REPORT_KEYS.recordsSummary(params),
    queryFn: () => reportService.recordsSummary(params),
    placeholderData: keepPreviousData,
  })
}

export function useProductivityReport(params: ProductivityParams) {
  return useQuery({
    queryKey: REPORT_KEYS.productivity(params),
    queryFn: () => reportService.productivity(params),
    placeholderData: keepPreviousData,
  })
}

export function useExportActivity() {
  return useMutation({ mutationFn: (p: ActivityParams) => reportService.exportActivity(p) })
}

export function useExportRecords() {
  return useMutation({ mutationFn: (p: RecordParams) => reportService.exportRecords(p) })
}

export function useExportProductivity() {
  return useMutation({ mutationFn: (p: ProductivityParams) => reportService.exportProductivity(p) })
}

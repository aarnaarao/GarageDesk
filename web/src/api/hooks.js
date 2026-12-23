// Server data lives in TanStack Query. UI state (filters, dialogs) stays in React state.
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import { transition } from '../utils/transition'
const keep = { placeholderData: keepPreviousData }
export const useJobs = (params = {}) => useQuery({ queryKey: ['jobs', params], queryFn: () => api.jobs(params), ...keep })
export const useJob = (id) => useQuery({ queryKey: ['job', id], queryFn: () => api.job(id) })
export const useDashboard = () => useQuery({ queryKey: ['dashboard'], queryFn: api.dashboard })
export const useMechanics = (enabled = true) => useQuery({ queryKey: ['mechanics'], queryFn: api.mechanics, enabled })
export const useServices = () => useQuery({ queryKey: ['services'], queryFn: api.services })
export const useCustomers = () => useQuery({ queryKey: ['customers'], queryFn: api.customers })
export const useHistory = (id) => useQuery({ queryKey: ['history', id], queryFn: () => api.history(id) })
export const useActivity = (limit = 8) => useQuery({ queryKey: ['activity', limit], queryFn: () => api.activity(limit) })
export const useRevenue = (days = 7) => useQuery({ queryKey: ['revenue', days], queryFn: () => api.revenue(days) })
// ---- inventory
export const useParts = (params = {}) => useQuery({ queryKey: ['parts', params], queryFn: () => api.parts(params), ...keep })
export const usePart = (id) => useQuery({ queryKey: ['part', id], queryFn: () => api.part(id) })
export const useMovements = (id, params = {}) => useQuery({ queryKey: ['movements', id, params], queryFn: () => api.movements(id, params), ...keep })
export const useCategories = () => useQuery({ queryKey: ['categories'], queryFn: api.categories })
export const useSuppliers = () => useQuery({ queryKey: ['suppliers'], queryFn: api.suppliers })
export const useReorder = () => useQuery({ queryKey: ['reorder'], queryFn: api.reorder })
export const useRoles = () => useQuery({ queryKey: ['roles'], queryFn: api.roles })
export const usePermissionLabels = () => useQuery({ queryKey: ['permissionLabels'], queryFn: api.permissionLabels, staleTime: Infinity })
export const usePos = (params = {}) => useQuery({ queryKey: ['pos', params], queryFn: () => api.pos(params), ...keep })
export const usePo = (id) => useQuery({ queryKey: ['po', id], queryFn: () => api.po(id) })
export const useAppointments = (params = {}) => useQuery({ queryKey: ['appointments', params], queryFn: () => api.appointments(params), ...keep })
export const useOverview = (days = 30) => useQuery({ queryKey: ['overview', days], queryFn: () => api.overview(days), ...keep })
export const useUsers = (params = {}) => useQuery({ queryKey: ['users', params], queryFn: () => api.users(params), ...keep })
// While any document is still being processed the list refreshes itself every 1.5 seconds, so the stage pills move on their own.
const processing = (q) => (q.state.data?.rows ?? []).some((d) => d.status === 'processing')
export const useKbDocs = (params = {}) => useQuery({ queryKey: ['kbDocs', params], queryFn: () => api.kbDocs(params), refetchInterval: (q) => (processing(q) ? 1500 : false), ...keep })
export const useKbDoc = (id) => useQuery({ queryKey: ['kbDoc', id], queryFn: () => api.kbDoc(id), refetchInterval: (q) => (q.state.data?.status === 'processing' ? 1500 : false) })
export const useKbChunks = (id, params = {}) => useQuery({ queryKey: ['kbChunks', id, params], queryFn: () => api.kbChunks(id, params), ...keep })
export const useAudit = (params = {}) => useQuery({ queryKey: ['audit', params], queryFn: () => api.audit(params), ...keep })
function useRefresh() {
  const qc = useQueryClient()
  const sync = (withJob) => {
    const keys = ['jobs', 'dashboard', 'customers', 'history', 'activity', 'services', 'parts', 'part', 'movements', 'reorder', 'revenue', ...(withJob ? ['job'] : [])]
    keys.forEach((k) => qc.invalidateQueries({ queryKey: [k] }))
  }
  const done = (job) => {
    if (job) {
      qc.setQueryData(['job', job.id], job)
      transition(() => qc.setQueriesData({ queryKey: ['jobs'] }, (old) => (Array.isArray(old) ? old.map((j) => (j.id === job.id ? job : j)) : old)))
    }
    sync(false)
  }
  return { done, sync }
}
// On any failure (for example a version conflict or "not enough stock") we refetch, so the screen shows what the server really has.
function useJobMutation(fn) {
  const { done, sync } = useRefresh()
  return useMutation({ mutationFn: fn, onSuccess: done, onError: () => sync(true) })
}
export const useCreateJob = () => useJobMutation(({ key, ...body }) => api.createJob(body, key))
export const usePatchJob = () => useJobMutation(({ id, version, ...patch }) => api.patchJob(id, patch, version))
export const useAddLine = () => useJobMutation(({ id, version, ...body }) => api.addLine(id, body, version))
export const useRemoveLine = () => useJobMutation(({ id, lineId, version }) => api.removeLine(id, lineId, version))
export const usePay = () => useJobMutation(({ id, method, version, key }) => api.pay(id, method, version, key))
function useInvalidating(fn, keys) {
  const qc = useQueryClient()
  return useMutation({ mutationFn: fn, onSettled: () => keys.forEach((k) => qc.invalidateQueries({ queryKey: [k] })) })
}
const STOCK = ['parts', 'part', 'movements', 'reorder', 'services', 'categories', 'audit']
export const useCreatePart = () => useInvalidating(api.createPart, STOCK)
export const usePatchPart = () => useInvalidating(({ id, ...b }) => api.patchPart(id, b), STOCK)
export const useReceive = () => useInvalidating(({ id, ...b }) => api.receive(id, b), STOCK)
export const useAdjust = () => useInvalidating(({ id, ...b }) => api.adjust(id, b), STOCK)
export const useCreateSupplier = () => useInvalidating(api.createSupplier, ['suppliers', 'reorder'])
const PO = ['pos', 'po', 'parts', 'part', 'movements', 'reorder', 'audit', 'services']
export const useCreatePo = () => useInvalidating(api.createPo, PO)
export const usePoAction = () => useInvalidating(({ id, action, body }) => (action === 'order' ? api.orderPo(id) : action === 'cancel' ? api.cancelPo(id) : api.receivePo(id, body)), PO)
export const useCreateAppointment = () => useInvalidating(api.createAppointment, ['appointments', 'audit'])
export const usePatchAppointment = () => useInvalidating(({ id, ...b }) => api.patchAppointment(id, b), ['appointments', 'audit'])
export const useCheckIn = () => useInvalidating(api.checkIn, ['appointments', 'jobs', 'dashboard', 'customers', 'audit', 'activity'])
export const useSetRolePermissions = () => useInvalidating(({ id, permissions }) => api.setRolePermissions(id, permissions), ['roles', 'me', 'audit'])
export const useCreateUser = () => useInvalidating(api.createUser, ['users', 'audit', 'mechanics'])
export const usePatchUser = () => useInvalidating(({ id, ...b }) => api.patchUser(id, b), ['users', 'audit', 'mechanics'])
export const useResetPassword = () => useInvalidating(({ id, ...b }) => api.resetPassword(id, b), ['users', 'audit'])
// ---- who is logged in. The token is kept in localStorage (see api/client.js) so a refresh keeps the session.
export const useMe = () => useQuery({ queryKey: ['me'], queryFn: api.me, staleTime: Infinity, retry: false, refetchInterval: 60000 })
export const useLogin = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: api.login,
    onSuccess: (res) => { qc.removeQueries({ predicate: (q) => q.queryKey[0] !== 'me' }); qc.setQueryData(['sessionExpired'], false); qc.setQueryData(['me'], res.user) },
  })
}
export const useLogout = () => {
  const qc = useQueryClient()
  // Clear everything the last person could see, so the next login never shows stale data.
  return useMutation({ mutationFn: api.logout, onSettled: () => { qc.removeQueries({ predicate: (q) => q.queryKey[0] !== 'me' }); qc.setQueryData(['me'], null) } })
}
export const useChangePassword = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: api.changePassword, onSuccess: () => qc.invalidateQueries({ queryKey: ['me'] }) })
}

const KB = ['kbDocs', 'kbDoc', 'kbChunks', 'audit']
export const useKbUpload = () => useInvalidating(api.kbUpload, KB)
export const useKbDelete = () => useInvalidating(api.kbDelete, KB)
export const useKbReingest = () => useInvalidating(({ id, ...b }) => api.kbReingest(id, b), KB)

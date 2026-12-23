// The one place that talks to the server. The login token is kept in localStorage so a page refresh keeps you logged in,
// and is sent as "Authorization: Bearer <token>" on every request.
export class ApiError extends Error {
  constructor(status, message, fields = {}) { super(message); this.status = status; this.fields = fields }
}
const KEY = 'garagedesk.token'
export const token = {
  get() { try { return localStorage.getItem(KEY) } catch { return null } },
  set(t) { try { t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY) } catch { /* private mode: the login just will not survive a refresh */ } },
}
async function request(path, { method = 'GET', body, params, headers = {}, total = false, raw = false } = {}) {
  const qs = params ? new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')).toString() : ''
  const auth = token.get() ? { Authorization: `Bearer ${token.get()}` } : {}
  let res
  try {
    const form = typeof FormData !== 'undefined' && body instanceof FormData   // an upload: the browser sets the multipart header itself
    res = await fetch(`/api${path}${qs ? `?${qs}` : ''}`, { method, headers: { ...(body && !form ? { 'Content-Type': 'application/json' } : {}), ...auth, ...headers }, body: body ? (form ? body : JSON.stringify(body)) : undefined })
  } catch { throw new ApiError(0, 'Cannot reach the server. Check that it is running.') }
  if (raw && res.ok) return res.blob()
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    // No JSON error body means the dev proxy could not reach the server at all.
    if (!data?.error) throw new ApiError(0, 'Cannot reach the server. Check that it is running.')
    throw new ApiError(res.status, data.error.message, data.error.fields || {})
  }
  return total ? { rows: data, total: Number(res.headers.get('X-Total-Count') ?? data.length) } : data
}
const ifMatch = (version) => (version ? { 'If-Match': String(version) } : {})
export const api = {
  // jobs
  jobs: (params) => request('/jobs', { params }),
  job: (id) => request(`/jobs/${id}`),
  history: (id) => request(`/jobs/${id}/history`),
  createJob: (body, key) => request('/jobs', { method: 'POST', body, headers: key ? { 'Idempotency-Key': key } : {} }),
  patchJob: (id, body, version) => request(`/jobs/${id}`, { method: 'PATCH', body, headers: ifMatch(version) }),
  addLine: (id, body, version) => request(`/jobs/${id}/lines`, { method: 'POST', body, headers: ifMatch(version) }),
  removeLine: (id, lineId, version) => request(`/jobs/${id}/lines/${lineId}`, { method: 'DELETE', headers: ifMatch(version) }),
  pay: (id, method, version, key) => request(`/jobs/${id}/pay`, { method: 'POST', body: { method }, headers: { ...ifMatch(version), ...(key ? { 'Idempotency-Key': key } : {}) } }),
  mechanics: () => request('/mechanics'),
  services: () => request('/services'),
  customers: () => request('/customers'),
  dashboard: () => request('/dashboard'),
  activity: (limit) => request('/activity', { params: { limit } }),
  revenue: (days) => request('/reports/revenue', { params: { days } }),
  // account
  me: () => (token.get() ? request('/auth/me').catch((e) => { if (e.status === 401) { try { sessionStorage.setItem('garagedesk.returnTo', location.pathname + location.search) } catch { /* ignore */ } token.set(null); return null } throw e }) : Promise.resolve(null)),
  login: (body) => request('/auth/login', { method: 'POST', body }).then((r) => { token.set(r.token); return r }),
  logout: () => { token.set(null); return Promise.resolve({ ok: true }) },
  changePassword: (body) => request('/auth/change-password', { method: 'POST', body }),
  // users
  users: (params) => request('/users', { params, total: true }),
  createUser: (body) => request('/users', { method: 'POST', body }),
  patchUser: (id, body) => request(`/users/${id}`, { method: 'PATCH', body }),
  resetPassword: (id, body) => request(`/users/${id}/reset-password`, { method: 'POST', body }),
  audit: (params) => request('/audit', { params, total: true }),
  // knowledge base (Owner only)
  kbDocs: (params) => request('/kb/documents', { params, total: true }),
  kbDoc: (id) => request(`/kb/documents/${id}`),
  kbUpload: (form) => request('/kb/documents', { method: 'POST', body: form }),
  kbDelete: (id) => request(`/kb/documents/${id}`, { method: 'DELETE' }),
  kbReingest: (id, body) => request(`/kb/documents/${id}/reingest`, { method: 'POST', body }),
  kbChunks: (id, params) => request(`/kb/documents/${id}/chunks`, { params, total: true }),
  // inventory
  parts: (params) => request('/parts', { params, total: true }),
  part: (id) => request(`/parts/${id}`),
  categories: () => request('/parts/categories'),
  createPart: (body) => request('/parts', { method: 'POST', body }),
  patchPart: (id, body) => request(`/parts/${id}`, { method: 'PATCH', body }),
  movements: (id, params) => request(`/parts/${id}/movements`, { params, total: true }),
  receive: (id, body) => request(`/parts/${id}/receive`, { method: 'POST', body }),
  adjust: (id, body) => request(`/parts/${id}/adjust`, { method: 'POST', body }),
  suppliers: () => request('/suppliers'),
  createSupplier: (body) => request('/suppliers', { method: 'POST', body }),
  reorder: () => request('/reorder'),
  reorderCsv: () => request('/reorder.csv', { raw: true }),
  // roles and permissions
  roles: () => request('/roles'),
  permissionLabels: () => request('/permissions'),
  setRolePermissions: (id, permissions) => request(`/roles/${id}/permissions`, { method: 'PUT', body: { permissions } }),
  // purchase orders
  pos: (params) => request('/purchase-orders', { params, total: true }),
  po: (id) => request(`/purchase-orders/${id}`),
  createPo: (body) => request('/purchase-orders', { method: 'POST', body }),
  orderPo: (id) => request(`/purchase-orders/${id}/order`, { method: 'POST' }),
  receivePo: (id, body) => request(`/purchase-orders/${id}/receive`, { method: 'POST', body }),
  cancelPo: (id) => request(`/purchase-orders/${id}/cancel`, { method: 'POST' }),
  // appointments and reports
  appointments: (params) => request('/appointments', { params, total: true }),
  createAppointment: (body) => request('/appointments', { method: 'POST', body }),
  patchAppointment: (id, body) => request(`/appointments/${id}`, { method: 'PATCH', body }),
  checkIn: (id) => request(`/appointments/${id}/check-in`, { method: 'POST' }),
  overview: (days) => request('/reports/overview', { params: { days } }),
}

import { makeSeed } from '../data/seed'
const patchJob = (s, id, p) => ({ ...s, jobs: s.jobs.map((j) => (j.id === id ? { ...j, ...p } : j)) })
export function reducer(s, a) {
  switch (a.type) {
    case 'ADD_JOB': {
      const f = a.form
      let customer = s.customers.find((c) => c.phone === f.phone)
      let vehicle = s.vehicles.find((v) => v.registration === f.registration)
      const customers = customer ? s.customers : [...s.customers, (customer = { id: crypto.randomUUID(), name: f.name, phone: f.phone })]
      const vehicles = vehicle ? s.vehicles : [...s.vehicles, (vehicle = { id: crypto.randomUUID(), customerId: customer.id, registration: f.registration, make: f.make, model: f.model, year: Number(f.year) })]
      const job = { issues: f.issues || {}, id: a.id, number: a.number, vehicleId: vehicle.id, complaint: f.complaint, status: 'Received', priority: f.priority, promisedDate: f.promisedDate, mechanicId: null }
      return { ...s, customers, vehicles, jobs: [...s.jobs, job] }
    }
    case 'MOVE_JOB': {
      const cur = s.jobs.find((j) => j.id === a.id)
      const used = s.jobs.filter((j) => j.status === 'In progress' && j.bay && j.id !== a.id).map((j) => j.bay)
      const free = [1, 2, 3, 4, 5, 6].find((b) => !used.includes(b)) ?? null
      return patchJob(s, a.id, { status: a.status, bay: a.status === 'In progress' ? cur.bay || free : null })
    }
    case 'ASSIGN_BAY': return s.jobs.some((j) => j.id !== a.id && j.status === 'In progress' && j.bay === a.bay) ? s : patchJob(s, a.id, { bay: a.bay })
    case 'ASSIGN': return patchJob(s, a.id, { mechanicId: a.mechanicId || null })
    case 'ADD_LINE': return { ...s, lines: [...s.lines, { id: crypto.randomUUID(), jobId: a.jobId, description: a.description, qty: a.qty, unitPrice: a.unitPrice }] }
    case 'REMOVE_LINE': return { ...s, lines: s.lines.filter((l) => l.id !== a.id) }
    case 'PAY': return patchJob(s, a.id, { paymentMethod: a.method, paidAt: new Date().toISOString().slice(0, 10) })
    case 'TOGGLE_PARTS': return patchJob(s, a.id, { partsWaiting: !s.jobs.find((j) => j.id === a.id).partsWaiting })
    case 'SET_ISSUES': return patchJob(s, a.id, { issues: a.issues })
    case 'SET_ROLE': return { ...s, role: a.role, mechanicId: a.mechanicId }
    case 'RESET': return { ...makeSeed(), role: s.role, mechanicId: s.mechanicId }
    default: return s
  }
}

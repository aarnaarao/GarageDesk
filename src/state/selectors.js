import { GST_RATE } from '../data/constants'
export const lineTotal = (l) => l.qty * l.unitPrice
export const subtotal = (ls) => ls.reduce((a, l) => a + lineTotal(l), 0)
export const gstAmount = (ls) => Math.round(subtotal(ls) * GST_RATE * 100) / 100
export const grandTotal = (ls) => subtotal(ls) + gstAmount(ls)
export const today = () => new Date().toISOString().slice(0, 10)
export const daysLate = (j) => (j.status === 'Delivered' ? 0 : Math.max(0, Math.round((new Date(today()) - new Date(j.promisedDate)) / 864e5)))
export const isOverdue = (j) => daysLate(j) > 0
export const isUnpaid = (j) => (j.status === 'Ready' || j.status === 'Delivered') && !j.paidAt
export const inGarage = (j) => j.status !== 'Delivered'
export const withDetails = (s, j) => {
  const vehicle = s.vehicles.find((v) => v.id === j.vehicleId)
  return { ...j, vehicle, customer: s.customers.find((c) => c.id === vehicle.customerId),
    mechanic: s.mechanics.find((m) => m.id === j.mechanicId), lines: s.lines.filter((l) => l.jobId === j.id) }
}
export const jobTotal = (s, j) => grandTotal(s.lines.filter((l) => l.jobId === j.id))
export const outstanding = (s) => s.jobs.filter(isUnpaid).reduce((a, j) => a + jobTotal(s, j), 0)
export const collectedToday = (s) => s.jobs.filter((j) => j.paidAt === today()).reduce((a, j) => a + jobTotal(s, j), 0)
export const BAY_COUNT = 6
export const usedBays = (s) => s.jobs.filter((j) => j.status === 'In progress' && j.bay).map((j) => j.bay)
export const freeBays = (s) => Array.from({ length: BAY_COUNT }, (_, i) => i + 1).filter((b) => !usedBays(s).includes(b))

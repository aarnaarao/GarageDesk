import { describe, it, expect } from 'vitest'
import { reducer } from './reducer'
import { makeSeed } from '../data/seed'
import { gstAmount, grandTotal, isOverdue, isUnpaid, freeBays } from './selectors'
const seed = () => makeSeed()
describe('totals', () => {
  const lines = [{ qty: 2, unitPrice: 1000 }, { qty: 1, unitPrice: 500 }]
  it('computes 18% GST and the total', () => { expect(gstAmount(lines)).toBe(450); expect(grandTotal(lines)).toBe(2950) })
})
describe('status rules', () => {
  const s = seed()
  it('flags a late job in progress as overdue', () => expect(isOverdue(s.jobs.find((j) => j.id === 'j5'))).toBe(true))
  it('never flags a delivered job as overdue', () => expect(isOverdue(s.jobs.find((j) => j.id === 'j7'))).toBe(false))
  it('treats a ready, unpaid job as unpaid', () => expect(isUnpaid(s.jobs.find((j) => j.id === 'j6'))).toBe(true))
})
describe('bays', () => {
  it('assigns a free bay when work starts and frees it afterwards', () => {
    let s = seed(); const before = freeBays(s)
    s = reducer(s, { type: 'MOVE_JOB', id: 'j1', status: 'In progress' })
    const job = s.jobs.find((j) => j.id === 'j1')
    expect(before).toContain(job.bay); expect(freeBays(s)).not.toContain(job.bay)
    s = reducer(s, { type: 'MOVE_JOB', id: 'j1', status: 'Ready' })
    expect(freeBays(s)).toContain(job.bay)
  })
  it('refuses to double-book a bay', () => {
    const s = seed(); const taken = s.jobs.find((j) => j.id === 'j3').bay
    const next = reducer(s, { type: 'ASSIGN_BAY', id: 'j4', bay: taken })
    expect(next.jobs.find((j) => j.id === 'j4').bay).not.toBe(taken)
  })
})
describe('jobs and payment', () => {
  it('reuses an existing customer and vehicle', () => {
    const s = seed()
    const next = reducer(s, { type: 'ADD_JOB', id: 'x', number: 'GD-9999', form: { name: 'Arjun Nair', phone: '9845012345', registration: 'KA 01 MN 4521', make: 'Maruti', model: 'Swift', year: 2019, complaint: 'Test', priority: 'Normal', promisedDate: '2030-01-01', issues: {} } })
    expect(next.customers.length).toBe(s.customers.length); expect(next.vehicles.length).toBe(s.vehicles.length); expect(next.jobs.length).toBe(s.jobs.length + 1)
  })
  it('marks a job paid', () => {
    const next = reducer(seed(), { type: 'PAY', id: 'j6', method: 'UPI' })
    expect(isUnpaid(next.jobs.find((j) => j.id === 'j6'))).toBe(false)
  })
})

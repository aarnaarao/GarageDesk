const day = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10) }
const build = () => ({
  mechanics: [{ id: 'm1', name: 'Imran Sheikh' }, { id: 'm2', name: 'Suresh Kumar' }, { id: 'm3', name: 'Deepak Rao' }, { id: 'm4', name: 'Farhan Ali' }],
  customers: [
    { id: 'c1', name: 'Arjun Nair', phone: '9845012345' }, { id: 'c2', name: 'Priya Menon', phone: '9886098860' },
    { id: 'c3', name: 'Sameer Khan', phone: '9900112233' }, { id: 'c4', name: 'Lakshmi Iyer', phone: '9741055667' },
    { id: 'c5', name: 'Rohit Verma', phone: '9620044556' }],
  vehicles: [
    { id: 'v1', customerId: 'c1', registration: 'KA 01 MN 4521', make: 'Maruti', model: 'Swift', year: 2019 },
    { id: 'v2', customerId: 'c1', registration: 'KA 03 AB 7788', make: 'Honda', model: 'City', year: 2021 },
    { id: 'v3', customerId: 'c2', registration: 'KA 05 JK 1209', make: 'Hyundai', model: 'i20', year: 2018 },
    { id: 'v4', customerId: 'c3', registration: 'MH 12 DE 1433', make: 'Tata', model: 'Nexon', year: 2022 },
    { id: 'v5', customerId: 'c4', registration: 'KA 51 EQ 9034', make: 'Toyota', model: 'Innova', year: 2016 },
    { id: 'v6', customerId: 'c5', registration: 'TN 09 BX 3310', make: 'Kia', model: 'Seltos', year: 2020 }],
  jobs: [
    { id: 'j1', number: 'GD-1001', vehicleId: 'v1', complaint: 'Grinding noise when braking', status: 'Received', priority: 'Urgent', promisedDate: day(1), mechanicId: null },
    { id: 'j2', number: 'GD-1002', vehicleId: 'v3', complaint: 'Periodic service due at 40,000 km', status: 'Received', priority: 'Normal', promisedDate: day(3), mechanicId: null },
    { id: 'j3', number: 'GD-1003', vehicleId: 'v4', complaint: 'AC not cooling', status: 'In progress', priority: 'Urgent', promisedDate: day(-1), mechanicId: 'm1' },
    { id: 'j4', number: 'GD-1004', vehicleId: 'v5', complaint: 'Steering pulls to the left', status: 'In progress', priority: 'Normal', promisedDate: day(1), mechanicId: 'm2' },
    { id: 'j5', number: 'GD-1005', vehicleId: 'v2', complaint: 'Battery drains overnight', status: 'In progress', priority: 'Low', promisedDate: day(-2), mechanicId: 'm3' },
    { id: 'j6', number: 'GD-1006', vehicleId: 'v6', complaint: 'Oil change and general check', status: 'Ready', priority: 'Normal', promisedDate: day(0), mechanicId: 'm1' },
    { id: 'j7', number: 'GD-1007', vehicleId: 'v3', complaint: 'Wiper replacement', status: 'Delivered', priority: 'Low', promisedDate: day(-3), mechanicId: 'm2', paymentMethod: 'UPI', paidAt: day(-3) },
    { id: 'j8', number: 'GD-1008', vehicleId: 'v1', complaint: 'Wheel alignment', status: 'Ready', priority: 'Normal', promisedDate: day(-1), mechanicId: 'm4' }],
  lines: [
    { id: 'l1', jobId: 'j3', description: 'AC gas top-up', qty: 1, unitPrice: 1800 },
    { id: 'l2', jobId: 'j4', description: 'Wheel alignment and balancing', qty: 1, unitPrice: 1100 },
    { id: 'l3', jobId: 'j6', description: 'Oil and filter change', qty: 1, unitPrice: 1200 },
    { id: 'l4', jobId: 'j6', description: 'Part: engine oil 4L', qty: 1, unitPrice: 1900 },
    { id: 'l5', jobId: 'j7', description: 'General service', qty: 1, unitPrice: 2500 },
    { id: 'l6', jobId: 'j8', description: 'Wheel alignment and balancing', qty: 1, unitPrice: 1100 }],
})
const SEED_BAYS = { j3: 2, j4: 4, j5: 5 }
const SEED_ISSUES = { j1: { br: 'Grinding noise' }, j3: { ac: 'AC not cooling' }, j4: { su: 'Steering pulls' }, j5: { ba: 'Not holding charge' }, j8: { fl: 'Wheel wobble', fr: 'Worn tread' } }
export const makeSeed = () => { const s = build(); s.jobs = s.jobs.map((j) => ({ ...j, issues: SEED_ISSUES[j.id] || {}, partsWaiting: j.id === 'j5', bay: SEED_BAYS[j.id] || null })); return s }

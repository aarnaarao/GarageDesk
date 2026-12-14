const today = () => new Date().toISOString().slice(0, 10)
const REG = /^([A-Z]{2})\s?(\d{2})\s?([A-Z]{1,3})\s?(\d{4})$/
export const normaliseReg = (v) => { const m = v.trim().toUpperCase().match(REG); return m ? `${m[1]} ${m[2]} ${m[3]} ${m[4]}` : null }
export function validateJob(f) {
  const e = {}
  if (!f.name.trim()) e.name = 'Enter the customer name.'
  if (!/^\d{10}$/.test(f.phone)) e.phone = 'Enter a 10-digit mobile number, digits only.'
  if (!normaliseReg(f.registration)) e.registration = 'Use the format KA 01 AB 1234.'
  if (!f.make.trim()) e.make = 'Enter the make, for example Maruti.'
  if (!f.model.trim()) e.model = 'Enter the model, for example Swift.'
  const y = Number(f.year)
  if (!(y >= 1980 && y <= new Date().getFullYear() + 1)) e.year = 'Enter a year between 1980 and now.'
  if (f.complaint.trim().length < 5) e.complaint = 'Describe the complaint in a few words.'
  if (!f.promisedDate) e.promisedDate = 'Pick the date you promised the customer.'
  else if (f.promisedDate < today()) e.promisedDate = 'The promised date cannot be in the past.'
  return e
}

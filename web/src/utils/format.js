const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2 })
export const money = (n) => inr.format(n)
export const fmtDate = (iso) => new Date(iso + 'T00:00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
export const fmtTime = (iso) => new Date(iso).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })
export const describeEvent = (e) => ({
  created: `Job created (${e.detail})`, status: `Moved ${e.detail}`, mechanic: `Mechanic: ${e.detail}`, bay: `Bay ${e.detail}`, priority: `Priority set to ${e.detail}`,
  promisedDate: `Promised date set to ${e.detail}`, partsWaiting: e.detail === 'True' ? 'Flagged as waiting for parts' : 'Parts have arrived', issues: `Problem map updated (${e.detail})`,
  line_added: `Added ${e.detail}`, line_removed: `Removed ${e.detail}`, paid: `Payment recorded: ${e.detail}`,
}[e.action] || `${e.action}: ${e.detail}`)

export const STATUSES = ['Received', 'In progress', 'Ready', 'Delivered']
export const STATUS_GLYPH = { Received: '○', 'In progress': '◐', Ready: '●', Delivered: '✓' }
export const PRIORITIES = ['Low', 'Normal', 'Urgent']
export const PAYMENT_METHODS = ['Cash', 'UPI', 'Card']
export const GST_RATE = 0.18

const TYRE = ['Puncture', 'Worn tread', 'Low pressure', 'Wheel wobble']
export const PARTS = [
  { id: 'hl', label: 'Headlights', x: 120, y: 38, issues: ['Bulb out', 'Dim or flickering'] },
  { id: 'en', label: 'Engine', x: 92, y: 80, issues: ['Overheating', 'Oil leak', 'Strange noise', "Won't start"] },
  { id: 'ba', label: 'Battery', x: 148, y: 80, issues: ['Not holding charge', 'Dead battery', 'Terminal corrosion'] },
  { id: 'fl', label: 'Front-left tyre', x: 53, y: 116, issues: TYRE },
  { id: 'fr', label: 'Front-right tyre', x: 187, y: 116, issues: TYRE },
  { id: 'br', label: 'Brakes', x: 120, y: 112, issues: ['Grinding noise', 'Soft pedal', 'Pulls to one side'] },
  { id: 'ac', label: 'Cabin and AC', x: 120, y: 226, issues: ['AC not cooling', 'Heater not working', 'Window or lock fault'] },
  { id: 'rl', label: 'Rear-left tyre', x: 53, y: 326, issues: TYRE },
  { id: 'rr', label: 'Rear-right tyre', x: 187, y: 326, issues: TYRE },
  { id: 'su', label: 'Suspension', x: 120, y: 344, issues: ['Clunking over bumps', 'Uneven ride', 'Steering pulls'] },
  { id: 'tl', label: 'Tail lights', x: 92, y: 404, issues: ['Bulb out', 'Indicator fault'] },
  { id: 'ex', label: 'Exhaust', x: 148, y: 404, issues: ['Loud noise', 'Smoke', 'Bad smell'] },
]

export const PERMISSION_LABELS = {
  'dashboard.view': 'View the dashboard', 'jobs.read_all': 'View all jobs', 'jobs.read_own': 'View your own jobs', 'jobs.write': 'Create and edit jobs, customers and vehicles',
  'jobs.assign': 'Assign a mechanic', 'jobs.status': 'Change job status', 'lines.write': 'Add or remove job lines', 'payments.write': 'Take payment and print invoices',
  'inventory.read': 'View inventory', 'inventory.write': 'Receive or adjust stock and manage suppliers', 'users.manage': 'Manage users', 'audit.read': 'View the audit log', 'kb.manage': 'Manage the knowledge base (manuals and policies)',
}
export const ROLES = ['Owner', 'Advisor', 'Mechanic']

// Knowledge base (phase 3A)
export const DOC_TYPES = [['owner_manual', "Owner's manual"], ['service_manual', 'Service manual'], ['policy', 'Internal policy'], ['warranty', 'Warranty'], ['other', 'Other']]
export const DOC_TYPE_LABEL = Object.fromEntries(DOC_TYPES)
export const STRATEGIES = [['fixed', 'Fixed size', 'Every N tokens, cutting anywhere. Simple, but can split a sentence or a procedure.'],
  ['recursive', 'Recursive', 'Splits on paragraph, then line, then sentence, until the pieces fit.'],
  ['structure', 'Structure-aware', 'Splits on headings and keeps a warning or table with its procedure.']]
export const PARSERS = [['pypdf', 'pypdf'], ['pdfplumber', 'pdfplumber']]

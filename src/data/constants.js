export const STATUSES = ['Received', 'In progress', 'Ready', 'Delivered']
export const STATUS_GLYPH = { Received: '○', 'In progress': '◐', Ready: '●', Delivered: '✓' }
export const PRIORITIES = ['Low', 'Normal', 'Urgent']
export const PAYMENT_METHODS = ['Cash', 'UPI', 'Card']
export const GST_RATE = 0.18
export const CATALOGUE = [
  { id: 's1', description: 'General service', unitPrice: 2500 },
  { id: 's2', description: 'Oil and filter change', unitPrice: 1200 },
  { id: 's3', description: 'Brake inspection and adjustment', unitPrice: 800 },
  { id: 's4', description: 'Wheel alignment and balancing', unitPrice: 1100 },
  { id: 's5', description: 'AC gas top-up', unitPrice: 1800 },
  { id: 'p1', description: 'Part: brake pads (set)', unitPrice: 2200 },
  { id: 'p2', description: 'Part: engine oil 4L', unitPrice: 1900 },
  { id: 'p3', description: 'Part: air filter', unitPrice: 450 },
  { id: 'p4', description: 'Part: battery 55Ah', unitPrice: 5200 },
]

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

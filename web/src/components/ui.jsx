import { useEffect, useId, useRef } from 'react'
import { STATUSES, STATUS_GLYPH } from '../data/constants'
export const Plate = ({ children }) => <span className="plate" aria-label={`Registration ${children}`}>{children}</span>
export const StatusChip = ({ status }) => <span className="chip plain"><span aria-hidden="true">{STATUS_GLYPH[status]}</span>{status}</span>
export const PriorityChip = ({ priority }) => <span className={`chip ${priority === 'Urgent' ? 'late' : 'plain'}`}>{priority}</span>
export const LateBadge = ({ days }) => <span className="chip late">Late by {days} {days === 1 ? 'day' : 'days'}</span>
export const Button = ({ variant = '', size = '', ...p }) => <button type="button" className={`btn ${variant} ${size}`} {...p} />
export function Field({ id, label, error, hint, as: As = 'input', children, className = '', ...p }) {
  const desc = error ? `${id}-e` : hint ? `${id}-h` : undefined
  return (
    <div className={`field ${className}`}>
      <label htmlFor={id}>{label}</label>
      <As id={id} name={id} aria-invalid={!!error} aria-describedby={desc} {...p}>{children}</As>
      {error ? <p className="err" id={`${id}-e`}>{error}</p> : hint && <p className="hint" id={`${id}-h`}>{hint}</p>}
    </div>)
}
export const Empty = ({ title, children }) => (
  <div className="empty">
    <svg className="empty-art" viewBox="0 0 64 64" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M44 8a12 12 0 0 0-11 16L10 47a5 5 0 0 0 7 7l23-23A12 12 0 0 0 56 20l-8 8-8-4-4-8z" /><circle cx="14" cy="50" r="1.5" fill="currentColor" /></svg>
    <strong>{title}</strong>{children}
  </div>)
export function ConfirmDialog({ open, title, body, confirmLabel, onConfirm, onCancel }) {
  const ref = useRef(null)
  useEffect(() => { const d = ref.current; if (open && !d.open) d.showModal(); if (!open && d.open) d.close() }, [open])
  return (
    <dialog ref={ref} onCancel={onCancel} aria-labelledby="dlg-t">
      <h3 id="dlg-t">{title}</h3><p className="sub" style={{ marginTop: 8 }}>{body}</p>
      <div className="row"><Button onClick={onCancel}>Keep it</Button><Button variant="primary" onClick={onConfirm}>{confirmLabel}</Button></div>
    </dialog>)
}
export const Avatar = ({ name }) => <span className="avatar" aria-hidden="true">{name.split(' ').map((w) => w[0]).join('').slice(0, 2)}</span>
export function Stepper({ status }) {
  const i = STATUSES.indexOf(status)
  return (
    <ol className="stepper" aria-label="Job progress">
      {STATUSES.map((s, k) => (
        <li key={s} className={k < i ? 'done' : k === i ? 'now' : ''} aria-current={k === i ? 'step' : undefined}>
          <span className="dot" aria-hidden="true">{k < i ? '✓' : k + 1}</span><span>{s}</span></li>))}
    </ol>)
}
const ICONS = { grid: 'M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z', board: 'M4 4h4v16H4zM10 4h4v10h-4zM16 4h4v13h-4z', plus: 'M12 5v14M5 12h14',
  users: 'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0zM4 21c0-4 3-6 8-6s8 2 8 6', clip: 'M9 3h6v3H9zM6 5h12v16H6zM9 11h6M9 15h6', alert: 'M12 3l10 18H2zM12 10v5M12 18h.01', receipt: 'M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6', box: 'M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10', cal: 'M4 6h16v14H4zM4 10h16M8 3v5M16 3v5', key: 'M15 3a6 6 0 1 0 0 12 6 6 0 0 0 0-12zM9 12l-6 6v3h3v-2h2v-2h2', truck: 'M2 6h12v10H2zM14 9h4l4 4v3h-8zM7 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM18 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z', book: 'M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 19a2 2 0 0 1 2-2h13M9 8h6', coin: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9 10h6M9 14h6' }
export const Icon = ({ name }) => <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={ICONS[name]} /></svg>

// A dialog for forms. The browser's own <dialog> traps focus inside it and puts focus back on the button that opened it when it closes.
export function Modal({ open, title, onClose, children }) {
  const ref = useRef(null), id = useId()
  useEffect(() => { const d = ref.current; if (open && !d.open) d.showModal(); if (!open && d.open) d.close() }, [open])
  return (
    <dialog ref={ref} className="modal" onCancel={(e) => { e.preventDefault(); onClose() }} aria-labelledby={id}>
      <h3 id={id}>{title}</h3>{open && children}
    </dialog>)
}
export function Pager({ total, limit, offset, onChange }) {
  if (total <= limit) return null
  const from = offset + 1, to = Math.min(offset + limit, total)
  return (
    <nav className="pager" aria-label="Pages">
      <span className="sub" role="status">{from}–{to} of {total}</span>
      <Button size="sm" disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - limit))}>Previous</Button>
      <Button size="sm" disabled={to >= total} onClick={() => onChange(offset + limit)}>Next</Button>
    </nav>)
}
export const when = (iso) => (iso ? new Date(iso).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : 'Never')
// A column header that sorts the table. aria-sort tells screen readers which column is sorted and which way.
export function SortTh({ label, field, sort, order, onSort, className = '' }) {
  const on = sort === field
  return (
    <th scope="col" className={className} aria-sort={on ? (order === 'asc' ? 'ascending' : 'descending') : 'none'}>
      <button type="button" className="sortbtn" onClick={() => onSort(field, on && order === 'asc' ? 'desc' : 'asc')}>{label}<span aria-hidden="true">{on ? (order === 'asc' ? ' ▲' : ' ▼') : ' ↕'}</span></button>
    </th>)
}

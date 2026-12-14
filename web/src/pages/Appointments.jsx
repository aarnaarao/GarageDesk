import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAppointments, useCheckIn, useCreateAppointment, usePatchAppointment } from '../api/hooks'
import { useUI } from '../state/ui'
import { useToast } from '../components/Toast'
import { Async, Skeleton } from '../components/Async'
import { Button, ConfirmDialog, Empty, Field, Modal, Plate } from '../components/ui'
const today = () => new Date().toLocaleDateString('en-CA')
const hhmm = (iso) => new Date(iso).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })
const tone = { Booked: 'plain', Arrived: 'ok', Cancelled: 'late', 'No-show': 'late' }
const errs = (err) => (Object.keys(err.fields || {}).length ? err.fields : { form: err.message })
function BookForm({ onClose, day }) {
  const create = useCreateAppointment(), toast = useToast()
  const [f, setF] = useState({ customerName: '', phone: '', registration: '', make: '', model: '', year: '', complaint: '', scheduledAt: `${day}T10:00` }), [errors, setErrors] = useState({})
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const submit = (e) => {
    e.preventDefault()
    const er = {}
    if (!f.customerName.trim()) er.customerName = 'Enter the customer name.'
    if (!/^\d{10}$/.test(f.phone)) er.phone = 'Enter a 10-digit mobile number, digits only.'
    if (!/^[A-Za-z]{2}\s?\d{2}\s?[A-Za-z]{1,3}\s?\d{4}$/.test(f.registration.trim())) er.registration = 'Use the format KA 01 AB 1234.'
    if (!f.make.trim()) er.make = 'This field is required.'
    if (!f.model.trim()) er.model = 'This field is required.'
    if (!(Number(f.year) >= 1980)) er.year = 'Enter a year between 1980 and now.'
    if (f.complaint.trim().length < 5) er.complaint = 'Describe the complaint in a few words.'
    if (!f.scheduledAt || new Date(f.scheduledAt) <= new Date()) er.scheduledAt = 'Pick a time in the future.'
    setErrors(er)
    if (Object.keys(er).length) return document.getElementById(Object.keys(er)[0])?.focus()
    create.mutate({ ...f, year: Number(f.year), scheduledAt: new Date(f.scheduledAt).toISOString() }, {
      onSuccess: () => { toast('Appointment booked'); onClose() }, onError: (err) => { const e2 = errs(err); setErrors(e2); const k = Object.keys(e2).find((x) => x !== 'form'); if (k) document.getElementById(k)?.focus() } })
  }
  return (
    <form onSubmit={submit} noValidate className="auth-form">
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <div className="two"><Field id="customerName" label="Customer name" value={f.customerName} onChange={on} error={errors.customerName} /><Field id="phone" label="Mobile number" inputMode="numeric" value={f.phone} onChange={on} error={errors.phone} /></div>
      <Field id="registration" label="Registration" placeholder="KA 01 AB 1234" value={f.registration} onChange={on} error={errors.registration} />
      <div className="two"><Field id="make" label="Make" value={f.make} onChange={on} error={errors.make} /><Field id="model" label="Model" value={f.model} onChange={on} error={errors.model} /></div>
      <div className="two"><Field id="year" label="Year" type="number" value={f.year} onChange={on} error={errors.year} /><Field id="scheduledAt" label="Date and time" type="datetime-local" value={f.scheduledAt} onChange={on} error={errors.scheduledAt} hint="At most six cars can be booked for the same hour (one per bay)." /></div>
      <Field as="textarea" id="complaint" label="What needs doing?" rows="3" value={f.complaint} onChange={on} error={errors.complaint} />
      <div className="row"><Button onClick={onClose}>Cancel</Button><Button variant="primary" type="submit" disabled={create.isPending}>{create.isPending ? 'Booking…' : 'Book appointment'}</Button></div>
    </form>)
}
function MoveForm({ a, onClose }) {
  const patch = usePatchAppointment(), toast = useToast()
  const [v, setV] = useState(''), [err, setErr] = useState('')
  const submit = (e) => { e.preventDefault(); if (!v || new Date(v) <= new Date()) return setErr('Pick a time in the future.'); patch.mutate({ id: a.id, scheduledAt: new Date(v).toISOString() }, { onSuccess: () => { toast('Appointment moved'); onClose() }, onError: (e2) => setErr(e2.fields?.scheduledAt || e2.message) }) }
  return (<form onSubmit={submit} noValidate className="auth-form"><Field id="when" label="New date and time" type="datetime-local" value={v} onChange={(e) => { setV(e.target.value); setErr('') }} error={err} />
    <div className="row"><Button onClick={onClose}>Cancel</Button><Button variant="primary" type="submit" disabled={patch.isPending}>Move appointment</Button></div></form>)
}
export default function Appointments() {
  const { can } = useUI(), toast = useToast()
  const w = can('jobs.write')
  const [day, setDay] = useState(today()), [dlg, setDlg] = useState(null)
  const list = useAppointments({ day, limit: 100 })
  const checkIn = useCheckIn(), patch = usePatchAppointment()
  const close = () => setDlg(null)
  return (
    <>
      <div className="head"><div><h1>Appointments</h1><p className="sub">Bookings for the day. When the car arrives, check it in to create its job card.</p></div>{w && <Button variant="primary" onClick={() => setDlg({ kind: 'book' })}>Book appointment</Button>}</div>
      <div className="bar"><Field id="day" label="Day" type="date" value={day} onChange={(e) => setDay(e.target.value)} /><Button onClick={() => setDay(today())}>Today</Button></div>
      <Async queries={list} skeleton={<Skeleton rows={3} height={64} />}>{({ rows }) => rows.length === 0 ? <div className="card"><Empty title="No appointments this day">{w ? 'Book one with the button above.' : 'Nothing is booked.'}</Empty></div> : (
        <div className="card tablewrap"><table><caption className="sr">Appointments for {day}</caption><thead><tr><th scope="col">Time</th><th scope="col">Customer</th><th scope="col">Car</th><th scope="col">Needs</th><th scope="col">Status</th><th scope="col"><span className="sr">Actions</span></th></tr></thead>
          <tbody>{rows.map((a) => (
            <tr key={a.id}><th scope="row">{hhmm(a.scheduledAt)}</th><td>{a.customerName}<br /><span className="sub">{a.phone}</span></td><td><Plate>{a.registration}</Plate><br /><span className="sub">{a.make} {a.model}</span></td><td>{a.complaint}</td>
              <td><span className={`chip ${tone[a.status]}`}>{a.status}</span>{a.jobNumber && <> <Link to={`/jobs/${a.jobId}`}>{a.jobNumber}</Link></>}</td>
              <td className="actions">{w && a.status === 'Booked' && <>
                <Button size="sm" variant="primary" disabled={checkIn.isPending} aria-label={`Check in ${a.customerName}`} onClick={() => checkIn.mutate(a.id, { onSuccess: (r) => toast(`Checked in. Job ${r.jobNumber} created`), onError: (e) => toast(e.message) })}>Check in</Button>
                <Button size="sm" aria-label={`Move ${a.customerName}'s appointment`} onClick={() => setDlg({ kind: 'move', a })}>Move</Button>
                <Button size="sm" aria-label={`Mark ${a.customerName} as no-show`} onClick={() => patch.mutate({ id: a.id, status: 'No-show' }, { onSuccess: () => toast('Marked as no-show'), onError: (e) => toast(e.message) })}>No-show</Button>
                <Button size="sm" variant="danger" aria-label={`Cancel ${a.customerName}'s appointment`} onClick={() => setDlg({ kind: 'cancel', a })}>Cancel</Button></>}</td></tr>))}</tbody></table></div>)}</Async>
      <Modal open={dlg?.kind === 'book'} title="Book appointment" onClose={close}>{dlg?.kind === 'book' && <BookForm day={day} onClose={close} />}</Modal>
      <Modal open={dlg?.kind === 'move'} title="Move appointment" onClose={close}>{dlg?.kind === 'move' && <MoveForm a={dlg.a} onClose={close} />}</Modal>
      <ConfirmDialog open={dlg?.kind === 'cancel'} title="Cancel this appointment?" body={dlg?.a ? `${dlg.a.customerName}'s booking for ${dlg.a.registration} will be cancelled.` : ''} confirmLabel="Cancel appointment" onCancel={close}
        onConfirm={() => { patch.mutate({ id: dlg.a.id, status: 'Cancelled' }, { onSuccess: () => toast('Appointment cancelled'), onError: (e) => toast(e.message) }); close() }} />
    </>)
}

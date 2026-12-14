import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { PRIORITIES } from '../data/constants'
import { useCreateJob, useCustomers } from '../api/hooks'
import { normaliseReg, validateJob } from '../utils/validate'
import { Button, Field } from '../components/ui'
import CarMap from '../components/CarMap'
const blank = { name: '', phone: '', registration: '', make: '', model: '', year: '', complaint: '', priority: 'Normal', promisedDate: '', issues: {} }
export default function NewJob() {
  const create = useCreateJob()
  const keyRef = useRef(crypto.randomUUID()) // same key on a retry, so a double click cannot create two jobs
  const customers = useCustomers().data || []
  const [f, setF] = useState(blank)
  const [errors, setErrors] = useState({})
  const [done, setDone] = useState(null)
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const known = customers.find((c) => c.phone === f.phone)
  const focusFirst = (errs) => { const k = Object.keys(errs).find((x) => x !== 'form'); if (k) document.getElementById(k)?.focus() }
  const submit = (e) => {
    e.preventDefault()
    const errs = validateJob(f); setErrors(errs); setDone(null)
    if (Object.keys(errs).length) return focusFirst(errs)
    create.mutate({
      customer: { name: f.name.trim(), phone: f.phone },
      vehicle: { registration: normaliseReg(f.registration), make: f.make.trim(), model: f.model.trim(), year: Number(f.year) },
      complaint: f.complaint.trim(), priority: f.priority, promisedDate: f.promisedDate, issues: f.issues, key: keyRef.current,
    }, {
      onSuccess: (job) => { keyRef.current = crypto.randomUUID(); setDone({ id: job.id, number: job.number }); setF(blank); setErrors({}) },
      onError: (err) => { const e2 = Object.keys(err.fields || {}).length ? err.fields : { form: err.message }; setErrors(e2); focusFirst(e2) },
    })
  }
  const p = (id) => ({ id, value: f[id], onChange: on, error: errors[id] })
  const fieldErrors = Object.keys(errors).filter((k) => k !== 'form')
  return (
    <>
      <div className="head"><div><h1>New job</h1><p className="sub">Customer, vehicle and complaint in one go.</p></div></div>
      {done && <div className="banner ok" role="status"><strong>{done.number} is on the board in Received.</strong>{' '}<Link to={`/jobs/${done.id}`}>Open the job</Link> or fill the form again for the next car.</div>}
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      {fieldErrors.length > 0 && <div className="banner bad" role="alert">Fix {fieldErrors.length} {fieldErrors.length === 1 ? 'field' : 'fields'} below, then save again.</div>}
      <form className="card form" onSubmit={submit} noValidate>
        <Field label="Customer name" autoComplete="off" {...p('name')} />
        <Field label="Mobile number" inputMode="numeric" maxLength={10} hint={known ? `Existing customer: ${known.name}. Their record will be reused.` : 'Used to find returning customers.'} {...p('phone')} />
        <Field label="Registration number" placeholder="KA 01 AB 1234" autoComplete="off" {...p('registration')} />
        <Field label="Year" inputMode="numeric" maxLength={4} {...p('year')} />
        <Field label="Make" {...p('make')} /><Field label="Model" {...p('model')} />
        <Field className="full" as="textarea" rows={3} label="Complaint" hint="What the customer reports, in their words." {...p('complaint')} />
        <div className="full"><p className="lbl">Where is the problem? <span className="sub">Optional. Tap the car to flag parts.</span></p><CarMap value={f.issues} onChange={(issues) => setF({ ...f, issues })} /></div>
        <Field as="select" label="Priority" {...p('priority')}>{PRIORITIES.map((x) => <option key={x}>{x}</option>)}</Field>
        <Field type="date" label="Promised date" {...p('promisedDate')} />
        <div className="full"><Button variant="primary" type="submit" disabled={create.isPending}>{create.isPending ? 'Saving…' : 'Save job'}</Button></div>
      </form>
    </>)
}

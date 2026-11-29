import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useStore } from '../state/store'
import { PRIORITIES } from '../data/constants'
import { normaliseReg, validateJob } from '../utils/validate'
import { Button, Field } from '../components/ui'
import CarMap from '../components/CarMap'
const blank = { name: '', phone: '', registration: '', make: '', model: '', year: '', complaint: '', priority: 'Normal', promisedDate: '', issues: {} }
export default function NewJob() {
  const { state, dispatch } = useStore()
  const [f, setF] = useState(blank)
  const [errors, setErrors] = useState({})
  const [done, setDone] = useState(null)
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const known = state.customers.find((c) => c.phone === f.phone)
  const submit = (e) => {
    e.preventDefault()
    const errs = validateJob(f); setErrors(errs)
    if (Object.keys(errs).length) { document.getElementById(Object.keys(errs)[0])?.focus(); return }
    const id = crypto.randomUUID(), number = `GD-${1001 + state.jobs.length}`
    dispatch({ type: 'ADD_JOB', id, number, form: { ...f, registration: normaliseReg(f.registration) } })
    setDone({ id, number }); setF(blank)
  }
  const p = (id) => ({ id, value: f[id], onChange: on, error: errors[id] })
  return (
    <>
      <div className="head"><div><h1>New job</h1><p className="sub">Customer, vehicle and complaint in one go.</p></div></div>
      {done && <div className="banner ok" role="status"><strong>{done.number} is on the board in Received.</strong>{' '}
        <Link to={`/jobs/${done.id}`}>Open the job</Link> or fill the form again for the next car.</div>}
      {Object.keys(errors).length > 0 && <div className="banner bad" role="alert">Fix {Object.keys(errors).length} {Object.keys(errors).length === 1 ? 'field' : 'fields'} below, then save again.</div>}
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
        <div className="full"><Button variant="primary" type="submit">Save job</Button></div>
      </form>
    </>)
}

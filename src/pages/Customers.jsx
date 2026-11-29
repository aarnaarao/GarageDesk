import { useState } from 'react'
import { Link } from '../components/TLink'
import { useStore } from '../state/store'
import { Empty, Field, Plate, StatusChip } from '../components/ui'
import { fmtDate } from '../utils/format'
export default function Customers() {
  const { state } = useStore()
  const [q, setQ] = useState('')
  const n = q.trim().toLowerCase()
  const rows = state.customers.map((c) => ({ c, vs: state.vehicles.filter((v) => v.customerId === c.id) }))
    .filter(({ c, vs }) => !n || [c.name, c.phone, ...vs.map((v) => v.registration)].join(' ').toLowerCase().includes(n))
  return (
    <>
      <div className="head"><div><h1>Customers</h1><p className="sub">Find a returning customer by name, phone or registration.</p></div></div>
      <div className="bar"><Field className="grow" id="cq" label="Search customers" type="search" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      {rows.length === 0 ? <div className="card"><Empty title="No customer found">Try another name, number or registration.<Link to="/new">Raise a job for a new customer</Link></Empty></div> : (
        <ul className="list card">{rows.map(({ c, vs }) => (
          <li key={c.id} style={{ alignItems: 'flex-start' }}>
            <div className="grow"><strong>{c.name}</strong><p className="sub">{c.phone}</p></div>
            <div className="grow" style={{ flex: 3 }}>{vs.map((v) => (
              <div key={v.id} style={{ marginBottom: 12 }}><Plate>{v.registration}</Plate> <span className="sub">{v.make} {v.model}</span>
                {state.jobs.filter((j) => j.vehicleId === v.id).map((j) => <p key={j.id} className="sub" style={{ marginTop: 4 }}><Link to={`/jobs/${j.id}`}>{j.number}</Link> · {j.complaint} · {fmtDate(j.promisedDate)} · <StatusChip status={j.status} /></p>)}</div>))}</div>
          </li>))}</ul>)}
    </>)
}

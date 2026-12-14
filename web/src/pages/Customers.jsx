import { useState } from 'react'
import { Link } from '../components/TLink'
import { useCustomers } from '../api/hooks'
import { Async, Skeleton } from '../components/Async'
import { Empty, Field, Plate, StatusChip } from '../components/ui'
import { fmtDate } from '../utils/format'
export default function Customers() {
  const q = useCustomers()
  const [text, setText] = useState('')
  const n = text.trim().toLowerCase()
  return (
    <>
      <div className="head"><div><h1>Customers</h1><p className="sub">Find a returning customer by name, phone or registration.</p></div></div>
      <div className="bar"><Field className="grow" id="cq" label="Search customers" type="search" value={text} onChange={(e) => setText(e.target.value)} /></div>
      <Async queries={q} skeleton={<Skeleton rows={4} height={96} />}>{(all) => {
        const rows = all.filter((c) => !n || [c.name, c.phone, ...c.vehicles.map((v) => v.registration)].join(' ').toLowerCase().includes(n))
        return rows.length === 0 ? <div className="card"><Empty title="No customer found">Try another name, number or registration.<Link to="/new">Raise a job for a new customer</Link></Empty></div> : (
          <ul className="list card">{rows.map((c) => (
            <li key={c.id} style={{ alignItems: 'flex-start' }}>
              <div className="grow"><strong>{c.name}</strong><p className="sub">{c.phone}</p></div>
              <div className="grow" style={{ flex: 3 }}>{c.vehicles.map((v) => (
                <div key={v.id} style={{ marginBottom: 12 }}><Plate>{v.registration}</Plate> <span className="sub">{v.make} {v.model}</span>
                  {v.jobs.map((j) => <p key={j.id} className="sub" style={{ marginTop: 4 }}><Link to={`/jobs/${j.id}`}>{j.number}</Link> · {j.complaint} · {fmtDate(j.promisedDate)} · <StatusChip status={j.status} /></p>)}</div>))}</div>
            </li>))}</ul>)
      }}</Async>
    </>)
}

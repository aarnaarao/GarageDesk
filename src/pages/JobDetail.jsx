import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useStore } from '../state/store'
import { CATALOGUE, GST_RATE, PAYMENT_METHODS, STATUSES } from '../data/constants'
import { daysLate, freeBays, grandTotal, gstAmount, isUnpaid, lineTotal, subtotal, today, withDetails } from '../state/selectors'
import { fmtDate, money } from '../utils/format'
import CarMap from '../components/CarMap'
import { useToast } from '../components/Toast'
import { useMove } from '../utils/useMove'
import { Stepper, Button, ConfirmDialog, Empty, Field, LateBadge, Plate, PriorityChip, StatusChip } from '../components/ui'
export default function JobDetail() {
  const { id } = useParams()
  const { state, dispatch } = useStore(), mech = state.role === 'Mechanic'
  const toast = useToast()
  const moveJob = useMove()
  const raw = state.jobs.find((j) => j.id === id)
  const [item, setItem] = useState(CATALOGUE[0].id), [qty, setQty] = useState(1)
  const [method, setMethod] = useState('UPI'), [drop, setDrop] = useState(null), [payAsk, setPayAsk] = useState(false)
  if (!raw) return <div className="card"><Empty title="This job does not exist">It may have been cleared by a data reset.<Link className="btn" to="/board">Back to the board</Link></Empty></div>
  const j = withDetails(state, raw), paid = !!j.paidAt, i = STATUSES.indexOf(j.status), late = daysLate(j)
  const sub = subtotal(j.lines), gst = gstAmount(j.lines), total = grandTotal(j.lines)
  const move = (st) => moveJob(j, st)
    const add = () => { const c = CATALOGUE.find((x) => x.id === item); dispatch({ type: 'ADD_LINE', jobId: j.id, description: c.description, qty: Math.max(1, Number(qty) || 1), unitPrice: c.unitPrice }); toast(`Added ${c.description}`) }
  return (
    <>
      <div className="head noprint"><div><Link to="/board">← Job board</Link>
        <h1 style={{ marginTop: 8 }}>{j.number} · {j.vehicle.make} {j.vehicle.model}</h1></div>
        <div className="row" style={{ display: 'flex', gap: 8 }}>
          {i > 0 && i < 3 && <Button onClick={() => move(STATUSES[i - 1])}>Back to {STATUSES[i - 1]}</Button>}
          {i < 3 && !(mech && i === 2) && <Button variant="primary" disabled={j.status === 'Ready' && isUnpaid(j)} onClick={() => move(STATUSES[i + 1])}>Move to {STATUSES[i + 1]}</Button>}
        </div></div>
      <div className="noprint" style={{ marginBottom: 24 }}><Stepper status={j.status} /></div>
      <div className="detail" style={mech ? { gridTemplateColumns: '1fr' } : undefined}>
        <div className="stack noprint">
          <section className="card" style={{ viewTransitionName: `job-${j.id}` }}><div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 16 }}>
            <Plate>{j.vehicle.registration}</Plate><StatusChip status={j.status} /><PriorityChip priority={j.priority} />{late > 0 && <LateBadge days={late} />}{j.partsWaiting && <span className="chip warn">Waiting for parts</span>}</div>
            <dl className="facts"><dt>Customer</dt><dd>{j.customer.name} · {j.customer.phone}</dd><dt>Vehicle</dt><dd>{j.vehicle.year} {j.vehicle.make} {j.vehicle.model}</dd>
              <dt>Complaint</dt><dd>{j.complaint}</dd><dt>Promised</dt><dd>{fmtDate(j.promisedDate)}</dd></dl>
            <Field className="" as="select" id="mech" label="Mechanic" disabled={paid} value={j.mechanicId || ''} onChange={(e) => dispatch({ type: 'ASSIGN', id: j.id, mechanicId: e.target.value })}>
              <option value="">Unassigned</option>{state.mechanics.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</Field>
            {j.status === 'In progress' && !paid && <Field as="select" id="bay" label="Service bay" value={j.bay || ''} onChange={(e) => dispatch({ type: 'ASSIGN_BAY', id: j.id, bay: Number(e.target.value) })}>
              {!j.bay && <option value="">Choose a bay</option>}{[...new Set([j.bay, ...freeBays(state)].filter(Boolean))].sort().map((b) => <option key={b} value={b}>Bay {b}</option>)}</Field>}
            {!paid && <div style={{ marginTop: 16 }}><Button onClick={() => dispatch({ type: 'TOGGLE_PARTS', id: j.id })}>{j.partsWaiting ? 'Parts have arrived' : 'Flag part shortage'}</Button></div>}
          </section>
          <section className="card" aria-labelledby="prob"><h2 id="prob" style={{ marginBottom: 16 }}>Reported problems</h2>
            <CarMap value={j.issues || {}} readOnly={paid} onChange={(issues) => dispatch({ type: 'SET_ISSUES', id: j.id, issues })} /></section>
          <section className="card" aria-labelledby="est"><h2 id="est">Estimate</h2>
            {j.lines.length === 0 ? <Empty title="No service or part lines yet">Add one from the catalogue below to start the estimate.</Empty> : (
              <div style={{ overflowX: 'auto' }}><table><thead><tr><th>Item</th><th className="n">Qty</th><th className="n">Price</th><th className="n">Amount</th>{!paid && <th><span className="sr">Remove</span></th>}</tr></thead>
                <tbody>{j.lines.map((l) => <tr key={l.id}><td>{l.description}</td><td className="n">{l.qty}</td><td className="n">{money(l.unitPrice)}</td><td className="n">{money(lineTotal(l))}</td>
                  {!paid && <td><Button size="sm" variant="danger" aria-label={`Remove ${l.description}`} onClick={() => setDrop(l)}>Remove</Button></td>}</tr>)}</tbody></table></div>)}
            {paid ? <div className="banner ok" style={{ marginTop: 16 }}>Paid, so this job is read-only.</div> : (
              <div className="add"><Field as="select" id="item" label="Add from catalogue" value={item} onChange={(e) => setItem(e.target.value)}>{CATALOGUE.map((c) => <option key={c.id} value={c.id}>{c.description} ({money(c.unitPrice)})</option>)}</Field>
                <Field className="q" id="qty" label="Qty" type="number" min="1" value={qty} onChange={(e) => setQty(e.target.value)} /><Button variant="primary" onClick={add}>Add line</Button></div>)}
          </section>
        </div>
        {!mech && <section className="card invoice" aria-labelledby="inv">
          <div className="inv-head"><div><p className="eyebrow">Tax invoice</p><h2 id="inv">GarageDesk Auto Care</h2><p className="sub">Bengaluru, Karnataka</p></div>
            <div className="inv-no"><b>INV-{j.number.slice(3)}</b><span className="sub">{fmtDate(j.paidAt || today())}</span>{paid && <span className="stamp">PAID</span>}</div></div>
          <div className="inv-bill"><div><p className="eyebrow">Bill to</p><strong>{j.customer.name}</strong><p className="sub">{j.customer.phone}</p></div>
            <div><p className="eyebrow">Vehicle</p><strong>{j.vehicle.registration}</strong><p className="sub">{j.vehicle.year} {j.vehicle.make} {j.vehicle.model}</p></div></div>
          {j.lines.length === 0 ? <Empty title="Nothing to bill yet">Add at least one line to generate the invoice.</Empty> : (<>
            <table className="inv-table"><thead><tr><th>Item</th><th className="n">Qty</th><th className="n">Amount</th></tr></thead>
              <tbody>{j.lines.map((l) => <tr key={l.id}><td>{l.description}</td><td className="n">{l.qty}</td><td className="n">{money(lineTotal(l))}</td></tr>)}</tbody></table>
            <table className="tot"><tbody><tr><td>Subtotal</td><td className="n">{money(sub)}</td></tr><tr><td>GST ({GST_RATE * 100}%)</td><td className="n">{money(gst)}</td></tr><tr><td>Total</td><td className="n">{money(total)}</td></tr></tbody></table></>)}
          {paid ? <p style={{ marginTop: 16 }}>Paid by {j.paymentMethod} on {fmtDate(j.paidAt)}. Thank you.</p> : j.lines.length > 0 && (
            <div className="noprint add"><Field as="select" id="pm" label="Payment method" value={method} onChange={(e) => setMethod(e.target.value)}>{PAYMENT_METHODS.map((m) => <option key={m}>{m}</option>)}</Field>
              <Button variant="primary" onClick={() => setPayAsk(true)}>Record payment</Button></div>)}
          {j.lines.length > 0 && <div className="noprint" style={{ marginTop: 16 }}><Button onClick={() => window.print()}>Print invoice</Button></div>}
        </section>}
      </div>
      <ConfirmDialog open={!!drop} title="Remove this line?" body={drop ? `${drop.description} will come off the estimate and the total updates.` : ''} confirmLabel="Remove line"
        onCancel={() => setDrop(null)} onConfirm={() => { dispatch({ type: 'REMOVE_LINE', id: drop.id }); toast(`Removed ${drop.description}`); setDrop(null) }} />
      <ConfirmDialog open={payAsk} title={`Record ${money(total)} by ${method}?`} body="Once paid, the job and invoice become read-only." confirmLabel="Record payment"
        onCancel={() => setPayAsk(false)} onConfirm={() => { dispatch({ type: 'PAY', id: j.id, method }); toast(`Payment of ${money(total)} recorded by ${method}`); setPayAsk(false) }} />
    </>)
}

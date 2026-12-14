import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { GST_RATE, PAYMENT_METHODS, STATUSES } from '../data/constants'
import { useAddLine, useHistory, useJob, useJobs, useMechanics, usePatchJob, usePay, useRemoveLine, useServices } from '../api/hooks'
import { useUI } from '../state/ui'
import { useToast } from '../components/Toast'
import { useMove } from '../utils/useMove'
import { describeEvent, fmtDate, fmtTime, money } from '../utils/format'
import { Async, Skeleton } from '../components/Async'
import CarMap from '../components/CarMap'
import { Button, ConfirmDialog, Empty, Field, LateBadge, Plate, PriorityChip, Stepper, StatusChip } from '../components/ui'
const BAYS = [1, 2, 3, 4, 5, 6]
function History({ id }) {
  const q = useHistory(id)
  return (
    <section className="card" aria-labelledby="hist"><h2 id="hist" style={{ marginBottom: 'var(--s1)' }}>Activity</h2>
      <Async queries={q} skeleton={<Skeleton rows={2} height={36} />}>{(ev) => ev.length === 0
        ? <Empty title="No activity yet">Changes to this job appear here.</Empty>
        : <ul className="list">{ev.map((e) => <li key={e.id}><span className="chip plain">{e.actor}</span><div className="grow">{describeEvent(e)}</div><span className="sub">{fmtTime(e.at)}</span></li>)}</ul>}</Async>
    </section>)
}
function JobView({ j, mechanics, services, jobs }) {
  const { ui, can } = useUI()
  const toast = useToast(), move = useMove()
  const patch = usePatchJob(), addLine = useAddLine(), removeLine = useRemoveLine(), pay = usePay()
  const catalogue = can('jobs.write') ? services : services.filter((s) => s.kind === 'part')   // mechanics may add parts only
  const [item, setItem] = useState(catalogue[0]?.id || ''), [qty, setQty] = useState(1)
  const [method, setMethod] = useState('UPI'), [drop, setDrop] = useState(null), [payAsk, setPayAsk] = useState(false)
  const [issues, setIssues] = useState(j.issues || {})
  const payKey = useRef(crypto.randomUUID()) // a retried payment is recognised, not refused
  useEffect(() => setIssues(j.issues || {}), [j.issues])
  const mech = !can('jobs.read_all'), ro = !can('jobs.status'), paid = j.paid, i = STATUSES.indexOf(j.status)
  const usedBays = jobs.filter((x) => x.id !== j.id && x.status === 'In progress' && x.bay).map((x) => x.bay)
  const fail = (e) => toast(e.message)
  const save = (body, msg) => patch.mutate({ id: j.id, version: j.version, ...body }, { onSuccess: () => msg && toast(msg), onError: fail })
  const busy = patch.isPending || addLine.isPending || removeLine.isPending || pay.isPending
  return (
    <>
      <div className="head noprint"><div><Link to="/board">← Job board</Link><h1 style={{ marginTop: 8 }}>{j.number} · {j.vehicle.make} {j.vehicle.model}</h1></div>
        <div className="row" style={{ display: 'flex', gap: 8 }}>
          {i > 0 && i < 3 && !ro && !mech && <Button disabled={move.pending} onClick={() => move(j, STATUSES[i - 1])}>Back to {STATUSES[i - 1]}</Button>}
          {i < 3 && !ro && !(mech && i !== 1) && <Button variant="primary" disabled={(j.status === 'Ready' && j.unpaid) || move.pending} onClick={() => move(j, STATUSES[i + 1])}>Move to {STATUSES[i + 1]}</Button>}
        </div></div>
      <div className="noprint" style={{ marginBottom: 24 }}><Stepper status={j.status} /></div>
      <div className="detail" style={!can('payments.write') ? { gridTemplateColumns: '1fr' } : undefined}>
        <div className="stack noprint">
          <section className="card" style={{ viewTransitionName: `job-${j.id}` }}><div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 16 }}>
            <Plate>{j.vehicle.registration}</Plate><StatusChip status={j.status} /><PriorityChip priority={j.priority} />{j.overdue && <LateBadge days={j.daysLate} />}{j.partsWaiting && <span className="chip warn">Waiting for parts</span>}</div>
            <dl className="facts"><dt>Customer</dt><dd>{j.customer.name} · {j.customer.phone}</dd><dt>Vehicle</dt><dd>{j.vehicle.year} {j.vehicle.make} {j.vehicle.model}</dd>
              <dt>Complaint</dt><dd>{j.complaint}</dd><dt>Promised</dt><dd>{fmtDate(j.promisedDate)}</dd></dl>
            <Field as="select" id="mech" label="Mechanic" disabled={paid || patch.isPending || !can('jobs.assign')} hint={can('jobs.assign') ? undefined : 'Only an advisor or owner can assign a mechanic.'} value={j.mechanicId || ''} onChange={(e) => save({ mechanicId: e.target.value || null }, 'Mechanic updated')}>
              <option value="">Unassigned</option>{(j.mechanic && !mechanics.some((m) => m.id === j.mechanic.id) ? [...mechanics, j.mechanic] : mechanics).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</Field>
            {j.status === 'In progress' && !paid && can('jobs.write') && <Field as="select" id="bay" label="Service bay" disabled={patch.isPending} value={j.bay || ''} onChange={(e) => save({ bay: Number(e.target.value) }, `Moved to bay ${e.target.value}`)}>
              {!j.bay && <option value="">Choose a bay</option>}{BAYS.filter((b) => !usedBays.includes(b)).map((b) => <option key={b} value={b}>Bay {b}</option>)}</Field>}
            {!paid && can('jobs.write') && <div style={{ marginTop: 16 }}><Button disabled={patch.isPending} onClick={() => save({ partsWaiting: !j.partsWaiting }, j.partsWaiting ? 'Parts marked as arrived' : 'Flagged as waiting for parts')}>{j.partsWaiting ? 'Parts have arrived' : 'Flag part shortage'}</Button></div>}
          </section>
          <section className="card" aria-labelledby="prob"><h2 id="prob" style={{ marginBottom: 16 }}>Reported problems</h2>
            <CarMap value={issues} readOnly={paid} onChange={(next) => { setIssues(next); patch.mutate({ id: j.id, version: j.version, issues: next }, { onError: (e) => { setIssues(j.issues || {}); fail(e) } }) }} /></section>
          <section className="card" aria-labelledby="est"><h2 id="est">Estimate</h2>
            {j.lines.length === 0 ? <Empty title="No service or part lines yet">Add one from the catalogue below to start the estimate.</Empty> : (
              <div style={{ overflowX: 'auto' }}><table><thead><tr><th>Item</th><th className="n">Qty</th><th className="n">Price</th><th className="n">Amount</th>{!paid && <th><span className="sr">Remove</span></th>}</tr></thead>
                <tbody>{j.lines.map((l) => <tr key={l.id}><td>{l.description}</td><td className="n">{l.qty}</td><td className="n">{money(l.unitPrice)}</td><td className="n">{money(l.amount)}</td>
                  {!paid && <td><Button size="sm" variant="danger" aria-label={`Remove ${l.description}`} disabled={busy} onClick={() => setDrop(l)}>Remove</Button></td>}</tr>)}</tbody></table></div>)}
            {paid ? <div className="banner ok" style={{ marginTop: 16 }}>Paid, so this job is read-only.</div> : (
              <div className="add"><Field as="select" id="item" label="Add from catalogue" value={item} onChange={(e) => setItem(e.target.value)}>{catalogue.map((c) => <option key={c.id} value={c.id} disabled={c.stock === 0}>{c.name} ({money(c.price)}{c.stock != null ? `, ${c.stock === 0 ? 'out of stock' : `${c.stock} left`}` : ''})</option>)}</Field>
                <Field className="q" id="qty" label="Qty" type="number" min="1" value={qty} onChange={(e) => setQty(e.target.value)} />
                <Button variant="primary" disabled={busy} onClick={() => addLine.mutate({ id: j.id, version: j.version, ...(catalogue.find((c) => c.id === item)?.kind === 'part' ? { partId: item } : { serviceId: item }), qty: Math.max(1, Number(qty) || 1) }, { onSuccess: () => toast('Line added'), onError: fail })}>{addLine.isPending ? 'Adding…' : 'Add line'}</Button></div>)}
          </section>
          <History id={j.id} />
        </div>
        {can('payments.write') && <section className="card invoice" aria-labelledby="inv">
          <div className="inv-head"><div><p className="eyebrow">Tax invoice</p><h2 id="inv">GarageDesk Auto Care</h2><p className="sub">Bengaluru, Karnataka</p></div>
            <div className="inv-no"><b>INV-{j.number.slice(3)}</b><span className="sub">{fmtDate(j.paidAt || new Date().toISOString().slice(0, 10))}</span>{paid && <span className="stamp">PAID</span>}</div></div>
          <div className="inv-bill"><div><p className="eyebrow">Bill to</p><strong>{j.customer.name}</strong><p className="sub">{j.customer.phone}</p></div>
            <div><p className="eyebrow">Vehicle</p><strong>{j.vehicle.registration}</strong><p className="sub">{j.vehicle.year} {j.vehicle.make} {j.vehicle.model}</p></div></div>
          {j.lines.length === 0 ? <Empty title="Nothing to bill yet">Add at least one line to generate the invoice.</Empty> : (<>
            <table className="inv-table"><thead><tr><th>Item</th><th className="n">Qty</th><th className="n">Amount</th></tr></thead>
              <tbody>{j.lines.map((l) => <tr key={l.id}><td>{l.description}</td><td className="n">{l.qty}</td><td className="n">{money(l.amount)}</td></tr>)}</tbody></table>
            <table className="tot"><tbody><tr><td>Subtotal</td><td className="n">{money(j.subtotal)}</td></tr><tr><td>GST ({GST_RATE * 100}%)</td><td className="n">{money(j.gst)}</td></tr><tr><td>Total</td><td className="n">{money(j.total)}</td></tr></tbody></table></>)}
          {paid ? <p style={{ marginTop: 16 }}>Paid by {j.paymentMethod} on {fmtDate(j.paidAt)}. Thank you.</p> : j.lines.length > 0 && (
            <div className="noprint add"><Field as="select" id="pm" label="Payment method" value={method} onChange={(e) => setMethod(e.target.value)}>{PAYMENT_METHODS.map((m) => <option key={m}>{m}</option>)}</Field>
              <Button variant="primary" disabled={busy} onClick={() => setPayAsk(true)}>Record payment</Button></div>)}
          {j.lines.length > 0 && <div className="noprint" style={{ marginTop: 16 }}><Button onClick={() => window.print()}>Print invoice</Button></div>}
        </section>}
      </div>
      <ConfirmDialog open={!!drop} title="Remove this line?" body={drop ? `${drop.description} will come off the estimate and the total updates.` : ''} confirmLabel="Remove line"
        onCancel={() => setDrop(null)} onConfirm={() => { removeLine.mutate({ id: j.id, version: j.version, lineId: drop.id }, { onSuccess: () => toast('Line removed'), onError: fail }); setDrop(null) }} />
      <ConfirmDialog open={payAsk} title={`Record ${money(j.total)} by ${method}?`} body="Once paid, the job and invoice become read-only." confirmLabel="Record payment"
        onCancel={() => setPayAsk(false)} onConfirm={() => { pay.mutate({ id: j.id, version: j.version, key: payKey.current, method }, { onSuccess: () => toast(`Payment of ${money(j.total)} recorded by ${method}`), onError: fail }); setPayAsk(false) }} />
    </>)
}
export default function JobDetail() {
  const { id } = useParams()
  const { can } = useUI()
  const job = useJob(id), mechs = useMechanics(can('jobs.assign')), svcs = useServices(), jobs = useJobs()
  if (job.isError && job.error.status === 404) return <div className="card"><Empty title="This job does not exist">It may have been cleared by a data reset.<Link className="btn" to="/board">Back to the board</Link></Empty></div>
  return <Async queries={[job, svcs, jobs]} skeleton={<Skeleton rows={3} height={200} />}>{(j, s, all) => <JobView j={j} mechanics={mechs.data || []} services={s} jobs={all} />}</Async>
}

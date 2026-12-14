import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAdjust, useMovements, usePart, usePatchPart, useReceive, useSuppliers } from '../api/hooks'
import { useUI } from '../state/ui'
import { useToast } from '../components/Toast'
import { Async, Skeleton } from '../components/Async'
import { Button, ConfirmDialog, Empty, Field, Modal, Pager, when } from '../components/ui'
import { money } from '../utils/format'
import { PartForm, StockChip } from './Inventory'
const LIMIT = 10
const TYPE = { receive: 'Received', issue: 'Used on job', return: 'Returned from job', adjust: 'Adjusted' }
const sign = (n) => (n > 0 ? `+${n}` : `−${Math.abs(n)}`)
const errs = (err) => (Object.keys(err.fields || {}).length ? err.fields : { form: err.message })
function ReceiveForm({ part, onClose }) {
  const receive = useReceive(), toast = useToast(), suppliers = useSuppliers()
  const [f, setF] = useState({ qty: '', supplierId: part.supplier?.id || '', note: '' }), [errors, setErrors] = useState({})
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const submit = (e) => {
    e.preventDefault()
    if (!(Number(f.qty) >= 1)) { setErrors({ qty: 'Enter a quantity of 1 or more.' }); return document.getElementById('qty')?.focus() }
    receive.mutate({ id: part.id, qty: Number(f.qty), supplierId: f.supplierId || null, note: f.note.trim() || null }, {
      onSuccess: (p) => { toast(`${sign(Number(f.qty))} ${part.unit} received. Stock is now ${p.stockQty}`); onClose() }, onError: (err) => setErrors(errs(err)) })
  }
  return (
    <form onSubmit={submit} noValidate className="auth-form">
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <p className="sub">Stock now: {part.stockQty} {part.unit}</p>
      <Field id="qty" label={`Quantity received (${part.unit})`} type="number" min="1" value={f.qty} onChange={on} error={errors.qty} />
      <Field as="select" id="supplierId" label="Supplier" value={f.supplierId} onChange={on}><option value="">Not recorded</option>{(suppliers.data || []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</Field>
      <Field id="note" label="Note (optional)" value={f.note} onChange={on} hint="For example the invoice number." />
      <div className="row"><Button onClick={onClose}>Cancel</Button><Button variant="primary" type="submit" disabled={receive.isPending}>{receive.isPending ? 'Saving…' : 'Receive stock'}</Button></div>
    </form>)
}
function AdjustForm({ part, onClose }) {
  const adjust = useAdjust(), toast = useToast()
  const [f, setF] = useState({ qty: '', reason: '' }), [errors, setErrors] = useState({}), [confirm, setConfirm] = useState(false)
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const n = Number(f.qty)
  const check = (e) => {
    e.preventDefault()
    const er = {}
    if (!n || !Number.isInteger(n)) er.qty = 'Enter a change other than zero, such as -2 or 5.'
    else if (part.stockQty + n < 0) er.qty = `Stock cannot go below zero. You have ${part.stockQty} ${part.unit}.`
    if (f.reason.trim().length < 3) er.reason = 'A reason is required.'
    setErrors(er)
    if (Object.keys(er).length) return document.getElementById(Object.keys(er)[0])?.focus()
    setConfirm(true)
  }
  const go = () => { setConfirm(false); adjust.mutate({ id: part.id, qty: n, reason: f.reason.trim() }, { onSuccess: (p) => { toast(`Stock adjusted ${sign(n)}. Now ${p.stockQty} ${p.unit}`); onClose() }, onError: (err) => setErrors(errs(err)) }) }
  return (
    <form onSubmit={check} noValidate className="auth-form">
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <p className="sub">Stock now: {part.stockQty} {part.unit}. Use a plus number to add and a minus number to remove.</p>
      <Field id="qty" label="Change (+ or −)" type="number" value={f.qty} onChange={on} error={errors.qty} hint={n ? `Result: ${part.stockQty + n} ${part.unit}` : undefined} />
      <Field id="reason" label="Reason" value={f.reason} onChange={on} error={errors.reason} hint="For example: damaged in storage, cycle count." />
      <div className="row"><Button onClick={onClose}>Cancel</Button><Button variant="primary" type="submit" disabled={adjust.isPending}>Review adjustment</Button></div>
      <ConfirmDialog open={confirm} title={`Adjust stock by ${sign(n)}?`} body={`${part.name} will go from ${part.stockQty} to ${part.stockQty + n} ${part.unit}. Reason: ${f.reason.trim()}. This is recorded in the history and the audit log.`} confirmLabel="Adjust stock" onCancel={() => setConfirm(false)} onConfirm={go} />
    </form>)
}
function History({ id }) {
  const [offset, setOffset] = useState(0), [type, setType] = useState('')
  const q = useMovements(id, { type, limit: LIMIT, offset })
  return (
    <section className="card" aria-labelledby="mh"><div className="bar" style={{ marginBottom: 8 }}><h2 id="mh" className="grow">Movement history</h2>
      <Field as="select" id="mt" label="Type" value={type} onChange={(e) => { setType(e.target.value); setOffset(0) }}><option value="">All movements</option>{Object.entries(TYPE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Field></div>
      <Async queries={q} skeleton={<Skeleton rows={3} height={40} />}>{({ rows, total }) => rows.length === 0 ? <Empty title="No movements">Stock changes appear here.</Empty> : (<>
        <div className="tablewrap"><table><caption className="sr">Stock movements, newest first</caption>
          <thead><tr><th scope="col">When</th><th scope="col">Movement</th><th scope="col" className="n">Change</th><th scope="col" className="n">Balance</th><th scope="col">By</th><th scope="col">Note</th></tr></thead>
          <tbody>{rows.map((m) => <tr key={m.id}><td>{when(m.at)}</td><td>{TYPE[m.type]}{m.jobNumber ? ` ${m.jobNumber}` : ''}</td><td className="n"><strong>{sign(m.qty)}</strong></td><td className="n">{m.balanceAfter}</td><td>{m.user}</td><td>{m.note || '–'}</td></tr>)}</tbody></table></div>
        <Pager total={total} limit={LIMIT} offset={offset} onChange={setOffset} /></>)}</Async>
    </section>)
}
function PartView({ p }) {
  const { can } = useUI(), toast = useToast(), patch = usePatchPart()
  const w = can('inventory.write')
  const [dlg, setDlg] = useState(null)
  const close = () => setDlg(null)
  return (
    <>
      <div className="head"><div><Link to="/inventory">← Inventory</Link><h1 style={{ marginTop: 8 }}>{p.name}</h1><p className="sub"><code>{p.sku}</code> · {p.category}{!p.isActive && ' · Not sold any more'}</p></div>
        {w ? <div className="row" style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}><Button variant="primary" onClick={() => setDlg('receive')}>Receive stock</Button><Button onClick={() => setDlg('adjust')}>Adjust stock</Button><Button onClick={() => setDlg('edit')}>Edit part</Button>
          <Button variant={p.isActive ? 'danger' : ''} onClick={() => setDlg('toggle')}>{p.isActive ? 'Stop selling' : 'Sell again'}</Button></div>
          : <p className="hint">Read only: receiving and adjusting stock needs the Owner.</p>}</div>
      <div className="detail">
        <div className="stack">
          <section className="card"><p className="eyebrow">In stock</p><p style={{ fontSize: 'var(--t-xl)', fontWeight: 700, margin: '4px 0 8px' }}>{p.stockQty} {p.unit}</p><StockChip p={p} />
            <dl className="facts" style={{ marginTop: 16 }}><dt>Sale price</dt><dd>{money(p.salePrice)}</dd>{p.costPrice != null && <><dt>Cost price</dt><dd>{money(p.costPrice)}</dd></>}
              <dt>Reorder level</dt><dd>{p.reorderLevel} {p.unit}</dd><dt>Supplier</dt><dd>{p.supplier ? `${p.supplier.name}${p.supplier.phone ? ` · ${p.supplier.phone}` : ''}` : 'None'}</dd></dl></section>
          <History id={p.id} />
        </div>
      </div>
      <Modal open={dlg === 'receive'} title={`Receive ${p.name}`} onClose={close}><ReceiveForm part={p} onClose={close} /></Modal>
      <Modal open={dlg === 'edit'} title={`Edit ${p.name}`} onClose={close}>{dlg === 'edit' && <PartForm part={p} onClose={close} />}</Modal>
      <Modal open={dlg === 'adjust'} title={`Adjust ${p.name}`} onClose={close}><AdjustForm part={p} onClose={close} /></Modal>
      <ConfirmDialog open={dlg === 'toggle'} title={p.isActive ? `Stop selling ${p.name}?` : `Sell ${p.name} again?`} body={p.isActive ? 'It disappears from the catalogue for new jobs. Old invoices and history stay.' : 'It returns to the catalogue.'}
        confirmLabel={p.isActive ? 'Stop selling' : 'Sell again'} onCancel={close} onConfirm={() => { patch.mutate({ id: p.id, isActive: !p.isActive }, { onSuccess: () => toast('Saved'), onError: (e) => toast(e.message) }); close() }} />
    </>)
}
export default function PartDetail() {
  const { id } = useParams()
  const q = usePart(id)
  if (q.isError && q.error.status === 404) return <div className="card"><Empty title="This part does not exist"><Link className="btn" to="/inventory">Back to inventory</Link></Empty></div>
  return <Async queries={q} skeleton={<Skeleton rows={3} height={160} />}>{(p) => <PartView p={p} />}</Async>
}

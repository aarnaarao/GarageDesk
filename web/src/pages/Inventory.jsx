import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useNavigate } from 'react-router-dom'
import { useCategories, useCreatePart, useCreatePo, useCreateSupplier, useParts, usePatchPart, usePos, useReorder, useSuppliers } from '../api/hooks'
import { api } from '../api/client'
import { useUI } from '../state/ui'
import { useDebounce } from '../utils/useDebounce'
import { useToast } from '../components/Toast'
import { Async, Skeleton } from '../components/Async'
import { Button, Empty, Field, Modal, Pager, SortTh } from '../components/ui'
import { money } from '../utils/format'
const LIMIT = 10
export const StockChip = ({ p }) => p.stockQty === 0
  ? <span className="chip late"><span aria-hidden="true">✕</span>Out of stock · reorder at {p.reorderLevel}</span>
  : p.lowStock ? <span className="chip warn"><span aria-hidden="true">▼</span>Low · {p.stockQty} {p.unit} left, reorder at {p.reorderLevel}</span>
    : <span className="chip plain">{p.stockQty} {p.unit}</span>
const errs = (err) => (Object.keys(err.fields || {}).length ? err.fields : { form: err.message })
export function PartForm({ onClose, part }) {
  const create = useCreatePart(), patch = usePatchPart(), toast = useToast(), suppliers = useSuppliers(), cats = useCategories()
  const [f, setF] = useState(part ? { sku: part.sku, name: part.name, category: part.category, unit: part.unit, costPrice: String(part.costPrice ?? ''), salePrice: String(part.salePrice), reorderLevel: String(part.reorderLevel), openingStock: '0', supplierId: part.supplier?.id || '' }
    : { sku: '', name: '', category: '', unit: 'pcs', costPrice: '', salePrice: '', reorderLevel: '0', openingStock: '0', supplierId: '' })
  const [errors, setErrors] = useState({})
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const submit = (e) => {
    e.preventDefault()
    const er = {}
    for (const k of ['sku', 'name', 'category', 'unit']) if (!f[k].trim()) er[k] = 'This field is required.'
    for (const k of ['costPrice', 'salePrice']) if (f[k] === '' || Number(f[k]) < 0) er[k] = 'Enter a price of 0 or more.'
    setErrors(er)
    if (Object.keys(er).length) return document.getElementById(Object.keys(er)[0])?.focus()
    const done = (msg) => ({ onSuccess: (p) => { toast(`${p.name} ${msg}`); onClose() }, onError: (err) => { const e2 = errs(err); setErrors(e2); const k = Object.keys(e2).find((x) => x !== 'form'); if (k) document.getElementById(k)?.focus() } })
    if (part) return patch.mutate({ id: part.id, name: f.name.trim(), category: f.category.trim(), unit: f.unit.trim(), costPrice: Number(f.costPrice), salePrice: Number(f.salePrice), reorderLevel: Number(f.reorderLevel) || 0, supplierId: f.supplierId || null }, done('saved'))
    create.mutate({ ...f, sku: f.sku.trim().toUpperCase(), costPrice: Number(f.costPrice), salePrice: Number(f.salePrice), reorderLevel: Number(f.reorderLevel) || 0, openingStock: Number(f.openingStock) || 0, supplierId: f.supplierId || null }, {
      onSuccess: (p) => { toast(`${p.name} added`); onClose() }, onError: (err) => { const e2 = errs(err); setErrors(e2); const k = Object.keys(e2).find((x) => x !== 'form'); if (k) document.getElementById(k)?.focus() } })
  }
  return (
    <form onSubmit={submit} noValidate className="auth-form">
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <Field id="sku" label="SKU" value={f.sku} onChange={on} error={errors.sku} disabled={!!part} hint={part ? 'The SKU cannot be changed.' : 'A unique code, for example BRK-PAD-02.'} />
      <Field id="name" label="Name" value={f.name} onChange={on} error={errors.name} />
      <div className="two"><Field id="category" label="Category" list="cats" value={f.category} onChange={on} error={errors.category} /><datalist id="cats">{(cats.data || []).map((c) => <option key={c} value={c} />)}</datalist>
        <Field id="unit" label="Unit" value={f.unit} onChange={on} error={errors.unit} hint="pcs, set, can…" /></div>
      <div className="two"><Field id="costPrice" label="Cost price (₹)" type="number" min="0" step="0.01" value={f.costPrice} onChange={on} error={errors.costPrice} />
        <Field id="salePrice" label="Sale price (₹)" type="number" min="0" step="0.01" value={f.salePrice} onChange={on} error={errors.salePrice} /></div>
      <div className="two"><Field id="reorderLevel" label="Reorder level" type="number" min="0" value={f.reorderLevel} onChange={on} error={errors.reorderLevel} />
        {part ? <p className="hint" style={{ alignSelf: 'end' }}>Change stock with Receive or Adjust.</p> : <Field id="openingStock" label="Opening stock" type="number" min="0" value={f.openingStock} onChange={on} error={errors.openingStock} />}</div>
      <Field as="select" id="supplierId" label="Supplier" value={f.supplierId} onChange={on} error={errors.supplierId}><option value="">No supplier</option>{(suppliers.data || []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</Field>
      <div className="row"><Button onClick={onClose}>Cancel</Button><Button variant="primary" type="submit" disabled={create.isPending || patch.isPending}>{create.isPending || patch.isPending ? 'Saving…' : part ? 'Save changes' : 'Add part'}</Button></div>
    </form>)
}
function SupplierForm({ onClose }) {
  const create = useCreateSupplier(), toast = useToast()
  const [f, setF] = useState({ name: '', phone: '', email: '' }), [errors, setErrors] = useState({})
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const submit = (e) => {
    e.preventDefault()
    if (!f.name.trim()) { setErrors({ name: 'Enter the supplier name.' }); return document.getElementById('name')?.focus() }
    create.mutate(f, { onSuccess: (s) => { toast(`${s.name} added`); onClose() }, onError: (err) => setErrors(errs(err)) })
  }
  return (
    <form onSubmit={submit} noValidate className="auth-form">
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <Field id="name" label="Supplier name" value={f.name} onChange={on} error={errors.name} />
      <Field id="phone" label="Phone" value={f.phone} onChange={on} error={errors.phone} />
      <Field id="email" label="Email" type="email" value={f.email} onChange={on} error={errors.email} />
      <div className="row"><Button onClick={onClose}>Cancel</Button><Button variant="primary" type="submit" disabled={create.isPending}>Add supplier</Button></div>
    </form>)
}
function PartsTab({ canWrite }) {
  const [q, setQ] = useState(''), [category, setCategory] = useState(''), [low, setLow] = useState(false), [offset, setOffset] = useState(0), [show, setShow] = useState(false), [sort, setSort] = useState('name'), [order, setOrder] = useState('asc')
  const cats = useCategories()
  const list = useParts({ q: useDebounce(q.trim(), 300), category, low_stock: low ? 'true' : '', sort, order, limit: LIMIT, offset })
  const onSort = (f, o) => { setSort(f); setOrder(o); setOffset(0) }
  const filtering = q || category || low
  return (
    <>
      <div className="bar">
        <Field className="grow" id="pq" label="Search" type="search" placeholder="Name or SKU" value={q} onChange={(e) => { setQ(e.target.value); setOffset(0) }} />
        <Field as="select" id="pc" label="Category" value={category} onChange={(e) => { setCategory(e.target.value); setOffset(0) }}><option value="">All categories</option>{(cats.data || []).map((c) => <option key={c}>{c}</option>)}</Field>
        <label className="check"><input type="checkbox" checked={low} onChange={(e) => { setLow(e.target.checked); setOffset(0) }} /> Low stock only</label>
        {filtering && <Button onClick={() => { setQ(''); setCategory(''); setLow(false); setOffset(0) }}>Clear</Button>}
        {canWrite && <Button variant="primary" onClick={() => setShow(true)}>Add part</Button>}
      </div>
      <Async queries={list} skeleton={<Skeleton rows={5} height={48} />}>{({ rows, total }) => rows.length === 0 ? (
        <div className="card"><Empty title={filtering ? 'No parts match' : 'No parts yet'}>{filtering ? 'Check the spelling or clear the filters.' : canWrite ? 'Add the first part.' : 'An Owner can add parts.'}</Empty></div>) : (<>
        <div className="card tablewrap"><table><caption className="sr">Parts and stock levels</caption>
          <thead><tr><SortTh label="Part" field="name" {...{ sort, order, onSort }} /><SortTh label="SKU" field="sku" {...{ sort, order, onSort }} /><SortTh label="Category" field="category" {...{ sort, order, onSort }} /><SortTh label="Stock" field="stockQty" {...{ sort, order, onSort }} /><SortTh label="Price" field="salePrice" className="n" {...{ sort, order, onSort }} /><th scope="col">Supplier</th></tr></thead>
          <tbody>{rows.map((p) => <tr key={p.id}><th scope="row"><Link to={`/inventory/${p.id}`}>{p.name}</Link></th><td><code>{p.sku}</code></td><td>{p.category}</td><td><StockChip p={p} /></td><td className="n">{money(p.salePrice)}</td><td>{p.supplier?.name || '–'}</td></tr>)}</tbody></table></div>
        <Pager total={total} limit={LIMIT} offset={offset} onChange={setOffset} /></>)}</Async>
      {canWrite && <Modal open={show} title="Add part" onClose={() => setShow(false)}><PartForm onClose={() => setShow(false)} /></Modal>}
    </>)
}
function ReorderTab({ canWrite }) {
  const q = useReorder(), toast = useToast(), nav = useNavigate(), createPo = useCreatePo()
  const raise = (g) => createPo.mutate({ supplierId: g.supplier.id, note: 'Raised from the reorder list', lines: g.parts.map((p) => ({ partId: p.id, qty: g.suggestedQty[p.id] })) }, { onSuccess: (po) => { toast(`${po.number} created as a draft`); nav(`/orders/${po.id}`) }, onError: (e) => toast(e.message) })
  const download = () => api.reorderCsv().then((blob) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'reorder-list.csv'; a.click(); URL.revokeObjectURL(a.href) }).catch((e) => toast(e.message))
  return (
    <Async queries={q} skeleton={<Skeleton rows={3} height={100} />}>{(groups) => groups.length === 0 ? <div className="card"><Empty title="Nothing to reorder">Every part is above its reorder level.</Empty></div> : (<>
      <div className="bar"><p className="sub grow">Low-stock parts grouped by supplier. Suggested quantity brings stock back up to twice the reorder level.</p><Button onClick={download}>Export CSV</Button></div>
      <div className="stack">{groups.map((g) => (
        <section key={g.supplier?.id || 'none'} className="card tablewrap" aria-label={g.supplier?.name || 'No supplier'}>
          <div className="bar" style={{ marginBottom: 8 }}><h2 className="grow">{g.supplier?.name || 'No supplier set'}</h2>{canWrite && g.supplier && <Button variant="primary" disabled={createPo.isPending} onClick={() => raise(g)}>Create purchase order</Button>}</div>{g.supplier && <p className="sub">{[g.supplier.phone, g.supplier.email].filter(Boolean).join(' · ')}</p>}
          <table><thead><tr><th scope="col">Part</th><th scope="col">In stock</th><th scope="col" className="n">Suggested order</th></tr></thead>
            <tbody>{g.parts.map((p) => <tr key={p.id}><th scope="row"><Link to={`/inventory/${p.id}`}>{p.name}</Link></th><td><StockChip p={p} /></td><td className="n">{g.suggestedQty[p.id]} {p.unit}</td></tr>)}</tbody></table>
        </section>))}</div></>)}</Async>)
}
function SuppliersTab({ canWrite }) {
  const q = useSuppliers(), [show, setShow] = useState(false)
  return (
    <>
      {canWrite && <div className="bar"><Button variant="primary" onClick={() => setShow(true)}>Add supplier</Button></div>}
      <Async queries={q} skeleton={<Skeleton rows={3} height={48} />}>{(rows) => rows.length === 0 ? <div className="card"><Empty title="No suppliers yet">{canWrite ? 'Add the first supplier.' : 'An Owner can add suppliers.'}</Empty></div> : (
        <div className="card tablewrap"><table><caption className="sr">Suppliers</caption><thead><tr><th scope="col">Name</th><th scope="col">Phone</th><th scope="col">Email</th></tr></thead>
          <tbody>{rows.map((s) => <tr key={s.id}><th scope="row">{s.name}</th><td>{s.phone || '–'}</td><td>{s.email || '–'}</td></tr>)}</tbody></table></div>)}</Async>
      {canWrite && <Modal open={show} title="Add supplier" onClose={() => setShow(false)}><SupplierForm onClose={() => setShow(false)} /></Modal>}
    </>)
}
function OrdersTab() {
  const [status, setStatus] = useState(''), [offset, setOffset] = useState(0)
  const list = usePos({ status, limit: LIMIT, offset })
  return (
    <>
      <div className="bar"><Field as="select" id="os" label="Status" value={status} onChange={(e) => { setStatus(e.target.value); setOffset(0) }}><option value="">All orders</option>{['Draft', 'Ordered', 'Received', 'Cancelled'].map((s) => <option key={s}>{s}</option>)}</Field>
        <p className="sub grow">Raise an order from the Reorder list tab.</p></div>
      <Async queries={list} skeleton={<Skeleton rows={3} height={48} />}>{({ rows, total }) => rows.length === 0 ? <div className="card"><Empty title="No purchase orders">Create one from the Reorder list tab.</Empty></div> : (<>
        <div className="card tablewrap"><table><caption className="sr">Purchase orders</caption><thead><tr><th scope="col">Order</th><th scope="col">Supplier</th><th scope="col">Status</th><th scope="col" className="n">Lines</th><th scope="col" className="n">Total</th></tr></thead>
          <tbody>{rows.map((o) => <tr key={o.id}><th scope="row"><Link to={`/orders/${o.id}`}>{o.number}</Link></th><td>{o.supplier.name}</td><td><span className="chip plain">{o.status}</span></td><td className="n">{o.lines.length}</td><td className="n">{money(o.total)}</td></tr>)}</tbody></table></div>
        <Pager total={total} limit={LIMIT} offset={offset} onChange={setOffset} /></>)}</Async>
    </>)
}
const TABS = [['parts', 'Parts'], ['reorder', 'Reorder list'], ['orders', 'Purchase orders'], ['suppliers', 'Suppliers']]
export default function Inventory() {
  const { can } = useUI()
  const canWrite = can('inventory.write')
  const [tab, setTab] = useState('parts')
  return (
    <>
      <div className="head"><div><h1>Inventory</h1><p className="sub">Parts, stock levels and suppliers. {canWrite ? 'Stock changes are recorded as movements.' : 'You can view stock but not change it.'}</p></div></div>
      <div className="tabs" role="tablist" aria-label="Inventory sections">{TABS.map(([k, l]) => (
        <button key={k} type="button" role="tab" id={`tab-${k}`} aria-selected={tab === k} aria-controls="panel" tabIndex={tab === k ? 0 : -1} className="tab" onClick={() => setTab(k)}
          onKeyDown={(e) => { const i = TABS.findIndex(([x]) => x === tab); if (e.key === 'ArrowRight') { setTab(TABS[(i + 1) % TABS.length][0]); e.preventDefault() } if (e.key === 'ArrowLeft') { setTab(TABS[(i + TABS.length - 1) % TABS.length][0]); e.preventDefault() } }}>{l}</button>))}</div>
      <div id="panel" role="tabpanel" aria-labelledby={`tab-${tab}`}>
        {tab === 'parts' && <PartsTab canWrite={canWrite} />}{tab === 'reorder' && <ReorderTab canWrite={canWrite} />}{tab === 'orders' && <OrdersTab />}{tab === 'suppliers' && <SuppliersTab canWrite={canWrite} />}
      </div>
    </>)
}

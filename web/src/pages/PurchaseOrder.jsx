import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { usePo, usePoAction } from '../api/hooks'
import { useUI } from '../state/ui'
import { useToast } from '../components/Toast'
import { Async, Skeleton } from '../components/Async'
import { Button, ConfirmDialog, Empty, Field, when } from '../components/ui'
import { money } from '../utils/format'
const tone = { Draft: 'plain', Ordered: 'warn', Received: 'ok', Cancelled: 'late' }
function View({ po }) {
  const { can } = useUI(), toast = useToast(), act = usePoAction()
  const w = can('inventory.write')
  const [qty, setQty] = useState({}), [ask, setAsk] = useState(null), [err, setErr] = useState('')
  const run = (action, body, msg) => act.mutate({ id: po.id, action, body }, { onSuccess: () => { toast(msg); setQty({}); setErr('') }, onError: (e) => setErr(e.message) })
  const left = (l) => l.qtyOrdered - l.qtyReceived
  const chosen = po.lines.filter((l) => Number(qty[l.id]) > 0).map((l) => ({ lineId: l.id, qty: Number(qty[l.id]) }))
  return (
    <>
      <div className="head"><div><Link to="/inventory">← Inventory</Link><h1 style={{ marginTop: 8 }}>{po.number} · {po.supplier.name}</h1>
        <p className="sub"><span className={`chip ${tone[po.status]}`}>{po.status}</span> Created by {po.createdBy}, {when(po.createdAt)}{po.orderedAt && ` · ordered ${when(po.orderedAt)}`}{po.receivedAt && ` · received ${when(po.receivedAt)}`}</p></div>
        {w && <div style={{ display: 'flex', gap: 8 }}>
          {po.status === 'Draft' && <Button variant="primary" disabled={act.isPending} onClick={() => run('order', null, `${po.number} marked as ordered`)}>Mark as ordered</Button>}
          {['Draft', 'Ordered'].includes(po.status) && !po.lines.some((l) => l.qtyReceived) && <Button variant="danger" onClick={() => setAsk('cancel')}>Cancel order</Button>}</div>}</div>
      {err && <div className="banner bad" role="alert">{err}</div>}
      {po.note && <p className="sub" style={{ marginBottom: 12 }}>Note: {po.note}</p>}
      <div className="card tablewrap"><table><caption className="sr">Order lines</caption>
        <thead><tr><th scope="col">Part</th><th scope="col" className="n">Ordered</th><th scope="col" className="n">Received</th><th scope="col" className="n">Unit cost</th><th scope="col" className="n">Amount</th>{w && po.status === 'Ordered' && <th scope="col">Receive now</th>}</tr></thead>
        <tbody>{po.lines.map((l) => (
          <tr key={l.id}><th scope="row">{l.partName}<br /><code className="hint">{l.sku}</code></th><td className="n">{l.qtyOrdered} {l.unit}</td><td className="n">{l.qtyReceived}{left(l) === 0 && ' ✓'}</td><td className="n">{money(l.unitCost)}</td><td className="n">{money(l.amount)}</td>
            {w && po.status === 'Ordered' && <td>{left(l) > 0 ? <Field id={`q-${l.id}`} label={`Receive ${l.partName} (up to ${left(l)})`} type="number" min="0" max={left(l)} value={qty[l.id] ?? ''} onChange={(e) => setQty({ ...qty, [l.id]: e.target.value })} className="qty" /> : <span className="sub">Complete</span>}</td>}</tr>))}
          <tr><th scope="row">Total</th><td /><td /><td /><td className="n"><strong>{money(po.total)}</strong></td>{w && po.status === 'Ordered' && <td />}</tr></tbody></table></div>
      {w && po.status === 'Ordered' && <div className="bar" style={{ marginTop: 16 }}>
        <Button onClick={() => setQty(Object.fromEntries(po.lines.filter((l) => left(l) > 0).map((l) => [l.id, left(l)])))}>Fill all outstanding</Button>
        <Button variant="primary" disabled={!chosen.length || act.isPending} onClick={() => run('receive', { lines: chosen }, 'Stock received')}>{act.isPending ? 'Saving…' : 'Receive stock'}</Button></div>}
      {po.status === 'Draft' && <p className="hint" style={{ marginTop: 12 }}>This is a draft. Mark it as ordered after you send it to the supplier. Then you can receive stock against it, in parts if the delivery is split.</p>}
      <ConfirmDialog open={ask === 'cancel'} title={`Cancel ${po.number}?`} body="The order is closed and nothing can be received against it." confirmLabel="Cancel order" onCancel={() => setAsk(null)} onConfirm={() => { run('cancel', null, `${po.number} cancelled`); setAsk(null) }} />
    </>)
}
export default function PurchaseOrder() {
  const { id } = useParams()
  const q = usePo(id)
  if (q.isError && q.error.status === 404) return <div className="card"><Empty title="This order does not exist"><Link className="btn" to="/inventory">Back to inventory</Link></Empty></div>
  return <Async queries={q} skeleton={<Skeleton rows={3} height={120} />}>{(po) => <View po={po} />}</Async>
}

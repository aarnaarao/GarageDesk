import { useState } from 'react'
import { useOverview } from '../api/hooks'
import { Async, Skeleton } from '../components/Async'
import { Empty, Field } from '../components/ui'
import { money } from '../utils/format'
export default function Reports() {
  const [days, setDays] = useState('30')
  const q = useOverview(Number(days))
  return (
    <>
      <div className="head"><div><h1>Reports</h1><p className="sub">Paid jobs only. Revenue includes GST. {q.isFetching && !q.isLoading && <span className="syncing" role="status">Updating…</span>}</p></div>
        <Field as="select" id="days" label="Period" value={days} onChange={(e) => setDays(e.target.value)}><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="90">Last 90 days</option></Field></div>
      <Async queries={q} skeleton={<Skeleton rows={3} height={120} />}>{(r) => {
        const top = Math.max(1, ...r.topItems.map((i) => i.revenue)), best = Math.max(1, ...r.byMechanic.map((m) => m.revenue))
        return (<>
          <div className="kpis">
            <div className="card kpi"><span className="eyebrow">Revenue</span><b>{money(r.revenue)}</b><small>{r.jobsPaid} paid {r.jobsPaid === 1 ? 'job' : 'jobs'}</small></div>
            <div className="card kpi"><span className="eyebrow">Avg turnaround</span><b>{r.avgTurnaroundDays} days</b><small>Drop-off to payment</small></div>
            <div className="card kpi"><span className="eyebrow">Open jobs</span><b>{r.byStatus.Received + r.byStatus['In progress'] + r.byStatus.Ready}</b><small>{r.byStatus.Delivered} delivered in total</small></div>
            <div className="card kpi"><span className="eyebrow">Low-stock parts</span><b>{r.lowStockParts}</b><small>See the Reorder list</small></div>
          </div>
          <div className="stack" style={{ marginTop: 24 }}>
            <section className="card tablewrap" aria-labelledby="ti"><h2 id="ti" style={{ marginBottom: 8 }}>Top items by revenue (before GST)</h2>
              {r.topItems.length === 0 ? <Empty title="No paid jobs in this period">Take a payment on a job to see it here.</Empty> : <table><thead><tr><th scope="col">Item</th><th scope="col" className="n">Qty</th><th scope="col" className="n">Revenue</th><th scope="col"><span className="sr">Share</span></th></tr></thead>
                <tbody>{r.topItems.map((i) => <tr key={i.description}><th scope="row">{i.description}</th><td className="n">{i.qty}</td><td className="n">{money(i.revenue)}</td><td style={{ width: '25%' }}><div className="bar2"><i style={{ width: `${(i.revenue / top) * 100}%` }} /></div></td></tr>)}</tbody></table>}</section>
            <section className="card tablewrap" aria-labelledby="bm"><h2 id="bm" style={{ marginBottom: 8 }}>By mechanic</h2>
              {r.byMechanic.length === 0 ? <Empty title="No paid jobs in this period">Nothing to compare yet.</Empty> : <table><thead><tr><th scope="col">Mechanic</th><th scope="col" className="n">Jobs paid</th><th scope="col" className="n">Revenue</th><th scope="col"><span className="sr">Share</span></th></tr></thead>
                <tbody>{r.byMechanic.map((m) => <tr key={m.mechanic}><th scope="row">{m.mechanic}</th><td className="n">{m.jobsDone}</td><td className="n">{money(m.revenue)}</td><td style={{ width: '25%' }}><div className="bar2"><i style={{ width: `${(m.revenue / best) * 100}%` }} /></div></td></tr>)}</tbody></table>}</section>
          </div></>)
      }}</Async>
    </>)
}

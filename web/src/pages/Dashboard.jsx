import { useEffect, useState } from 'react'
import { Link } from '../components/TLink'
import Workshop from '../components/Workshop'
import { useCountUp } from '../utils/useCountUp'
import { useMove } from '../utils/useMove'
import { useUI } from '../state/ui'
import { useActivity, useDashboard, useJobs, useParts, useRevenue } from '../api/hooks'
import { Async, Skeleton } from '../components/Async'
import { Avatar, Button, Empty, Icon, LateBadge, Plate, PriorityChip } from '../components/ui'
import { describeEvent, fmtTime, money } from '../utils/format'
const BAYS = 6
const STAGES = ['Received', 'In progress', 'Ready']
const TABS = ['floor', 'overdue', 'insights']
const COLOR = { Urgent: '#FF5A52', Normal: '#F5C518', Low: '#C9D1D8' }
function LiveClock() {
  const [t, setT] = useState(() => new Date())
  useEffect(() => { const id = setInterval(() => setT(new Date()), 1000); return () => clearInterval(id) }, [])
  return <p className="live"><i aria-hidden="true" />Live · {t.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</p>
}
function MiniCar({ color }) {
  return (
    <svg className="minicar" viewBox="0 0 60 110" aria-hidden="true">
      {[[3, 18], [3, 70], [49, 18], [49, 70]].map(([x, y]) => <rect key={`${x}${y}`} x={x} y={y} width="8" height="22" rx="3" fill="#111" />)}
      <rect x="10" y="4" width="40" height="102" rx="18" fill={color} stroke="#0B1219" strokeWidth="2" />
      <path d="M16 34 Q30 28 44 34 L42 46 L18 46 Z M18 76 L42 76 L44 86 Q30 92 16 86 Z" fill="#17212B" />
      <rect x="18" y="48" width="24" height="26" rx="4" fill="#17212B" opacity=".5" /><rect x="14" y="6" width="8" height="3" fill="#fff" /><rect x="38" y="6" width="8" height="3" fill="#fff" />
    </svg>)
}
function Ring({ value, label }) {
  const c = 2 * Math.PI * 34
  return (
    <figure className="ring">
      <svg viewBox="0 0 84 84" role="img" aria-label={`${label}: ${value} percent`}>
        <circle className="trk" cx="42" cy="42" r="34" />
        <circle className="val" cx="42" cy="42" r="34" transform="rotate(-90 42 42)" style={{ strokeDasharray: c, strokeDashoffset: c * (1 - value / 100), '--c': c }} />
        <text x="42" y="48" textAnchor="middle">{value}%</text>
      </svg>
      <figcaption>{label}</figcaption>
    </figure>)
}
function Extras() {
  const rev = useRevenue(7), parts = useParts({ limit: 200 }), act = useActivity(8)
  const compact = new Intl.NumberFormat('en-IN', { notation: 'compact', maximumFractionDigits: 1 })
  return (
    <>
      <section className="card" aria-labelledby="rv"><h2 id="rv">Revenue, last 7 days</h2><p className="sub">Paid invoices, including GST</p>
        <Async queries={rev} skeleton={<Skeleton rows={1} height={150} />}>{(days) => {
          const m = Math.max(1, ...days.map((x) => x.revenue))
          return <ul className="due" style={{ gridTemplateColumns: `repeat(${days.length}, minmax(0, 1fr))` }}>{days.map((x) => (
            <li key={x.date} aria-label={`${x.label}: ${money(x.revenue)}`}><span className="n">{x.revenue ? `₹${compact.format(x.revenue)}` : '–'}</span><span className="b" style={{ height: x.revenue ? 14 + (x.revenue / m) * 76 : 4 }} /><span>{x.label}</span></li>))}</ul>
        }}</Async></section>
      <section className="card" aria-labelledby="ps"><h2 id="ps" style={{ marginBottom: 'var(--s1)' }}>Parts stock</h2>
        <Async queries={parts} skeleton={<Skeleton rows={2} height={40} />}>{({ rows: ps }) => (
          <ul className="list">{ps.map((p) => (
            <li key={p.id}><div className="grow">{p.name}</div>
              <span className={`chip ${p.stockQty === 0 ? 'late' : p.lowStock ? 'warn' : 'plain'}`}>{p.stockQty === 0 ? 'Out of stock' : p.lowStock ? `Low: ${p.stockQty} ${p.unit} left` : `${p.stockQty} ${p.unit} in stock`}</span></li>))}</ul>)}</Async></section>
      <section className="card span" aria-labelledby="ac"><h2 id="ac" style={{ marginBottom: 'var(--s1)' }}>Recent activity</h2>
        <Async queries={act} skeleton={<Skeleton rows={2} height={36} />}>{(ev) => ev.length === 0
          ? <Empty title="No activity yet">Actions on jobs appear here as they happen.</Empty>
          : <ul className="list">{ev.map((e) => <li key={e.id}><span className="chip plain">{e.actor}</span><div className="grow"><strong>{e.jobNumber}</strong> · {describeEvent(e)}</div><span className="sub">{fmtTime(e.at)}</span></li>)}</ul>}</Async></section>
    </>)
}
function DashboardView({ d, jobs }) {
  const { ui, can } = useUI()
  const moveJob = useMove()
  const working = jobs.filter((j) => j.status === 'In progress')
  const inProg = [...working].sort((a, b) => b.daysLate - a.daysLate)
  const bays = Array.from({ length: BAYS }, (_, i) => working.find((j) => j.bay === i + 1) || null)
  const PR = { Urgent: 2, Normal: 1, Low: 0 }
  const queue = jobs.filter((j) => j.status === 'Received').sort((a, b) => PR[b.priority] - PR[a.priority]).slice(0, 3)
  const bayFree = bays.some((b) => !b)
  const live = STAGES.map((s, i) => ({ s, i, n: d.counts[s] }))
  const max = Math.max(1, ...d.workload.map((x) => x.open))
  const cols = [{ label: 'Late', count: d.overdue.length, late: true }, ...d.dueByDay]
  const dmax = Math.max(1, ...cols.map((c) => c.count))
  const nOpen = useCountUp(d.inGarage), nOver = useCountUp(d.overdue.length), nUnpaid = useCountUp(d.unpaid.length), nWait = useCountUp(d.waitingParts)
  const [tab, setTab] = useState('floor')
  const glow = (e) => { const c = e.target.closest('.kpi'); if (!c) return; const r = c.getBoundingClientRect(); c.style.setProperty('--mx', `${e.clientX - r.left}px`); c.style.setProperty('--my', `${e.clientY - r.top}px`) }
  const first = d.overdue[0]
  return (
    <>
      <section className="banner-hero" aria-label="Garage overview">
        <div>
          <LiveClock />
          <p className="eyebrow">Cars in the garage</p><b className="big">{nOpen}</b>
          <div className="segbar" role="img" aria-label={live.map((x) => `${x.n} ${x.s}`).join(', ')}>{live.filter((x) => x.n > 0).map((x) => <i key={x.s} className={`s${x.i}`} style={{ flex: x.n }} />)}</div>
          <ul className="legend">{live.map((x) => <li key={x.s}><Link to={`/board?show=${encodeURIComponent(x.s)}`}><span className={`sw s${x.i}`} aria-hidden="true" />{x.s} <strong>{x.n}</strong></Link></li>)}</ul>
          <p className="focus">{first ? <><strong>{d.overdue.length} {d.overdue.length === 1 ? 'job is' : 'jobs are'} late.</strong> Start with {first.number} for {first.customer.name}, {first.daysLate} {first.daysLate === 1 ? 'day' : 'days'} behind.</> : 'Everything is on track today.'}</p>
        </div>
        <Workshop jobs={inProg} />
      </section>

      <div className="kpis" onMouseMove={glow}>
        <Link className={`card kpi ${d.overdue.length ? 'alert' : ''}`} to="/board?show=overdue"><span className="eyebrow"><Icon name="alert" />Overdue</span><b>{nOver}</b><small>{d.overdue.length ? 'Needs attention first' : 'All on track'}</small></Link>
        <Link className={`card kpi ${d.unpaid.length ? 'alert' : ''}`} to="/board?show=unpaid"><span className="eyebrow"><Icon name="receipt" />Unpaid invoices</span><b>{nUnpaid}</b><small>{money(d.outstanding)} outstanding</small></Link>
        <Link className="card kpi" to="/board?show=parts"><span className="eyebrow"><Icon name="box" />Waiting for parts</span><b>{nWait}</b><small>{d.waitingParts ? 'Jobs on hold' : 'No part shortages'}</small></Link>
        <div className="card kpi"><span className="eyebrow"><Icon name="coin" />Collected today</span><b className="money">{money(d.collectedToday)}</b><small>Payments recorded today</small></div>
      </div>

      <div className="tabs" style={{ '--i': TABS.indexOf(tab) }} role="tablist" aria-label="Dashboard sections" onKeyDown={(e) => {
        if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return
        const n = TABS[(TABS.indexOf(tab) + (e.key === 'ArrowRight' ? 1 : 2)) % 3]; setTab(n); document.getElementById(`tab-${n}`)?.focus()
      }}>
        <i className="pill" aria-hidden="true" />
        {[['floor', 'Service floor'], ['overdue', 'Overdue'], ['insights', 'Insights']].map(([id, label]) => (
          <button key={id} id={`tab-${id}`} role="tab" type="button" aria-selected={tab === id} aria-controls="panel" tabIndex={tab === id ? 0 : -1} onClick={() => setTab(id)}>
            {label}{id === 'overdue' && d.overdue.length > 0 && <span className="cnt">{d.overdue.length}</span>}</button>))}
      </div>

      <div id="panel" role="tabpanel" aria-labelledby={`tab-${tab}`} key={tab} className="panel">
        {tab === 'floor' && <>
          <p className="sub" style={{ marginBottom: 'var(--s2)' }}>Live floor plan of the {BAYS} bays. Starting work gives a car the first free bay, and a bay can never hold two cars.</p>
          <ul className="bays">
            {bays.map((j, i) => (
              <li key={i} className={`bay ${j ? (j.overdue ? 'late' : 'busy') : 'idle'}`}>
                <span className="bn">Bay {i + 1}{j ? (j.overdue ? ' · Late' : ' · In progress') : ' · Free'}</span>
                {j ? <div className="bay-body"><MiniCar color={COLOR[j.priority]} />
                  <div className="bay-info"><Plate>{j.vehicle.registration}</Plate>
                    <Link to={`/jobs/${j.id}`}><strong>{j.number}</strong> · {j.vehicle.make} {j.vehicle.model}</Link>
                    <div className="who">{j.mechanic ? <><Avatar name={j.mechanic.name} />{j.mechanic.name}</> : <span className="sub">No mechanic yet</span>}</div>
                    <div className="who"><PriorityChip priority={j.priority} />{j.overdue && <LateBadge days={j.daysLate} />}</div></div></div>
                  : <div className="bay-body"><div className="bay-info"><p className="idle-t">Bay free</p>{can('jobs.write') && <Link to="/new">Raise a job</Link>}</div></div>}
              </li>))}
          </ul>
          <div className="queue"><h3>Waiting for a bay</h3>
            {queue.length === 0 ? <p className="sub">No cars waiting.</p> : (
              <ul className="list">{queue.map((j) => (
                <li key={j.id}><Plate>{j.vehicle.registration}</Plate>
                  <div className="grow"><Link to={`/jobs/${j.id}`}><strong>{j.number}</strong> · {j.vehicle.make} {j.vehicle.model}</Link><p className="sub">{j.complaint}</p></div>
                  <PriorityChip priority={j.priority} />
                  <Button size="sm" variant="primary" disabled={!bayFree || moveJob.pending} onClick={() => moveJob(j, 'In progress')}>Start work</Button></li>))}</ul>)}
          </div>
        </>}
        {tab === 'overdue' && (
          <section className="card" aria-labelledby="od">
            <h2 id="od" style={{ marginBottom: 'var(--s1)' }}>Overdue jobs</h2>
            {d.overdue.length === 0 ? <Empty title="Nothing is overdue">Every car is on track for its promised date.</Empty> : (
              <ul className="list">{d.overdue.map((j) => (
                <li key={j.id}><Plate>{j.vehicle.registration}</Plate>
                  <div className="grow"><Link to={`/jobs/${j.id}`}><strong>{j.number}</strong> · {j.customer.name}</Link><p className="sub">{j.complaint}</p></div>
                  <span className="chip plain">{j.status}</span><LateBadge days={j.daysLate} /></li>))}</ul>)}
          </section>)}
        {tab === 'insights' && (
          <div className="insights">
            <section className="card span" aria-label="Key rates"><div className="ring-card"><Ring value={d.bayUtilisation} label="Bay utilisation" /><Ring value={d.onTimeRate} label="On-time jobs" /><Ring value={d.collectionRate} label="Billed amount collected" /></div></section>
            <section className="card" aria-labelledby="dw"><h2 id="dw">Due this week</h2><p className="sub">Open jobs by promised date</p>
              <ul className="due">{cols.map((c) => <li key={c.label} className={c.late ? 'late' : ''}><span className="n">{c.count}</span><span className="b" style={{ height: c.count ? 14 + (c.count / dmax) * 76 : 4 }} /><span>{c.label}</span></li>)}</ul></section>
            <section className="card" aria-labelledby="wl"><h2 id="wl" style={{ marginBottom: 'var(--s1)' }}>Mechanic workload</h2>
              <ul className="list">{d.workload.map(({ mechanic: m, open }) => (
                <li key={m.id}><Avatar name={m.name} /><div className="grow" style={{ minWidth: 100 }}><span>{m.name}</span><div className="bar2" aria-hidden="true"><i style={{ width: `${(open / max) * 100}%` }} /></div></div>
                  <span className={`chip ${open === 0 ? 'warn' : 'plain'}`}>{open === 0 ? 'Idle' : `${open} open`}</span></li>))}</ul></section>
            <Extras />
          </div>)}
      </div>
    </>)
}
export default function Dashboard() {
  const { ui, can } = useUI()
  const dash = useDashboard(), jobs = useJobs()
  const hour = new Date().getHours()
  const greet = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
  const date = new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long' })
  return (
    <>
      <div className="head"><div><h1>{greet}, {ui.name.split(' ')[0]}</h1><p className="sub">{date}{dash.data ? ` · ${dash.data.counts.Delivered} delivered so far` : ''}</p></div>
        <div style={{ display: 'flex', gap: 8 }}>{can('jobs.write') && <Link className="btn primary" to="/new">New job</Link>}<Link className="btn" to="/board">Open job board</Link></div></div>
      <Async queries={[dash, jobs]} skeleton={<Skeleton rows={3} height={170} />}>{(d, js) => <DashboardView d={d} jobs={js} />}</Async>
    </>)
}

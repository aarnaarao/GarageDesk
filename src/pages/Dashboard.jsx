import { useEffect, useState } from 'react'
import { Link } from '../components/TLink'
import Workshop from '../components/Workshop'
import { useCountUp } from '../utils/useCountUp'
import { useMove } from '../utils/useMove'
import { useStore } from '../state/store'
import { collectedToday, daysLate, freeBays, inGarage, isOverdue, isUnpaid, jobTotal, outstanding, today, withDetails } from '../state/selectors'
import { Avatar, Button, Empty, Icon, LateBadge, Plate, PriorityChip } from '../components/ui'
import { money } from '../utils/format'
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
export default function Dashboard() {
  const { state } = useStore()
  const moveJob = useMove()
  const jobs = state.jobs
  const open = jobs.filter(inGarage), unpaid = jobs.filter(isUnpaid), waiting = open.filter((j) => j.partsWaiting)
  const overdue = jobs.filter(isOverdue).map((j) => withDetails(state, j)).sort((a, b) => daysLate(b) - daysLate(a))
  const live = STAGES.map((s, i) => ({ s, i, n: jobs.filter((j) => j.status === s).length }))
  const load = state.mechanics.map((m) => ({ m, n: open.filter((j) => j.mechanicId === m.id).length }))
  const max = Math.max(1, ...load.map((x) => x.n))
  const detailed = jobs.map((j) => withDetails(state, j))
  const working = detailed.filter((j) => j.status === 'In progress')
  const inProg = [...working].sort((a, b) => daysLate(b) - daysLate(a))
  const bays = Array.from({ length: BAYS }, (_, i) => working.find((j) => j.bay === i + 1) || null)
  const util = Math.round((bays.filter(Boolean).length / BAYS) * 100)
  const PR = { Urgent: 2, Normal: 1, Low: 0 }
  const queue = detailed.filter((j) => j.status === 'Received').sort((a, b) => PR[b.priority] - PR[a.priority]).slice(0, 3)
  const onTime = open.length ? Math.round(((open.length - overdue.length) / open.length) * 100) : 100
  const paidVal = jobs.filter((j) => j.paidAt).reduce((a, j) => a + jobTotal(state, j), 0)
  const billed = paidVal + outstanding(state)
  const collect = billed ? Math.round((paidVal / billed) * 100) : 100
  const days = Array.from({ length: 7 }, (_, k) => {
    const d = new Date(today()); d.setUTCDate(d.getUTCDate() + k); const iso = d.toISOString().slice(0, 10)
    return { label: k === 0 ? 'Today' : d.toLocaleDateString('en-IN', { weekday: 'short', timeZone: 'UTC' }), n: open.filter((j) => j.promisedDate === iso).length }
  })
  const cols = [{ label: 'Late', n: overdue.length, late: true }, ...days]
  const dmax = Math.max(1, ...cols.map((c) => c.n))
  const nOpen = useCountUp(open.length), nOver = useCountUp(overdue.length), nUnpaid = useCountUp(unpaid.length), nWait = useCountUp(waiting.length)
  const [tab, setTab] = useState('floor')
  const hour = new Date().getHours()
  const greet = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
  const date = new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long' })
  const glow = (e) => { const c = e.target.closest('.kpi'); if (!c) return; const r = c.getBoundingClientRect(); c.style.setProperty('--mx', `${e.clientX - r.left}px`); c.style.setProperty('--my', `${e.clientY - r.top}px`) }
  return (
    <>
      <div className="head"><div><h1>{greet}, {state.role === 'Owner' ? 'Ravi' : 'Meera'}</h1><p className="sub">{date} · {jobs.filter((j) => j.status === 'Delivered').length} delivered so far</p></div>
        <div style={{ display: 'flex', gap: 8 }}>{state.role === 'Advisor' && <Link className="btn primary" to="/new">New job</Link>}<Link className="btn" to="/board">Open job board</Link></div></div>

      <section className="banner-hero" aria-label="Garage overview">
        <div>
          <LiveClock />
          <p className="eyebrow">Cars in the garage</p><b className="big">{nOpen}</b>
          <div className="segbar" role="img" aria-label={live.map((x) => `${x.n} ${x.s}`).join(', ')}>{live.filter((x) => x.n > 0).map((x) => <i key={x.s} className={`s${x.i}`} style={{ flex: x.n }} />)}</div>
          <ul className="legend">{live.map((x) => <li key={x.s}><Link to={`/board?show=${encodeURIComponent(x.s)}`}><span className={`sw s${x.i}`} aria-hidden="true" />{x.s} <strong>{x.n}</strong></Link></li>)}</ul>
          <p className="focus">{overdue.length ? <><strong>{overdue.length} {overdue.length === 1 ? 'job is' : 'jobs are'} late.</strong> Start with {overdue[0].number} for {overdue[0].customer.name}, {daysLate(overdue[0])} {daysLate(overdue[0]) === 1 ? 'day' : 'days'} behind.</> : 'Everything is on track today.'}</p>
        </div>
        <Workshop jobs={inProg} />
      </section>

      <div className="kpis" onMouseMove={glow}>
        <Link className={`card kpi ${overdue.length ? 'alert' : ''}`} to="/board?show=overdue"><span className="eyebrow"><Icon name="alert" />Overdue</span><b>{nOver}</b><small>{overdue.length ? 'Needs attention first' : 'All on track'}</small></Link>
        <Link className={`card kpi ${unpaid.length ? 'alert' : ''}`} to="/board?show=unpaid"><span className="eyebrow"><Icon name="receipt" />Unpaid invoices</span><b>{nUnpaid}</b><small>{money(outstanding(state))} outstanding</small></Link>
        <Link className="card kpi" to="/board?show=parts"><span className="eyebrow"><Icon name="box" />Waiting for parts</span><b>{nWait}</b><small>{waiting.length ? 'Jobs on hold' : 'No part shortages'}</small></Link>
        <div className="card kpi"><span className="eyebrow"><Icon name="coin" />Collected today</span><b className="money">{money(collectedToday(state))}</b><small>Payments recorded today</small></div>
      </div>

      <div className="tabs" style={{ '--i': TABS.indexOf(tab) }} role="tablist" aria-label="Dashboard sections" onKeyDown={(e) => {
        if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return
        const n = TABS[(TABS.indexOf(tab) + (e.key === 'ArrowRight' ? 1 : 2)) % 3]; setTab(n); document.getElementById(`tab-${n}`)?.focus()
      }}>
        <i className="pill" aria-hidden="true" />
        {[['floor', 'Service floor'], ['overdue', 'Overdue'], ['insights', 'Insights']].map(([id, label]) => (
          <button key={id} id={`tab-${id}`} role="tab" type="button" aria-selected={tab === id} aria-controls="panel" tabIndex={tab === id ? 0 : -1} onClick={() => setTab(id)}>
            {label}{id === 'overdue' && overdue.length > 0 && <span className="cnt">{overdue.length}</span>}</button>))}
      </div>

      <div id="panel" role="tabpanel" aria-labelledby={`tab-${tab}`} key={tab} className="panel">
        {tab === 'floor' && <>
          <p className="sub" style={{ marginBottom: 'var(--s2)' }}>Live floor plan of the {BAYS} bays. Starting work gives a car the first free bay, and a bay can never hold two cars.</p>
          <ul className="bays">
            {bays.map((j, i) => (
              <li key={i} className={`bay ${j ? (isOverdue(j) ? 'late' : 'busy') : 'idle'}`}>
                <span className="bn">Bay {i + 1}{j ? (isOverdue(j) ? ' · Late' : ' · In progress') : ' · Free'}</span>
                {j ? <div className="bay-body"><MiniCar color={COLOR[j.priority]} />
                  <div className="bay-info"><Plate>{j.vehicle.registration}</Plate>
                    <Link to={`/jobs/${j.id}`}><strong>{j.number}</strong> · {j.vehicle.make} {j.vehicle.model}</Link>
                    <div className="who">{j.mechanic ? <><Avatar name={j.mechanic.name} />{j.mechanic.name}</> : <span className="sub">No mechanic yet</span>}</div>
                    <div className="who"><PriorityChip priority={j.priority} />{isOverdue(j) && <LateBadge days={daysLate(j)} />}</div></div></div>
                  : <div className="bay-body"><div className="bay-info"><p className="idle-t">Bay free</p>{state.role === 'Advisor' && <Link to="/new">Raise a job</Link>}</div></div>}
              </li>))}
          </ul>
          {working.some((j) => !j.bay) && <p className="sub">{working.filter((j) => !j.bay).length} in progress without a bay. Open the job to choose one.</p>}
          <div className="queue"><h3>Waiting for a bay</h3>
            {queue.length === 0 ? <p className="sub">No cars waiting.</p> : (
              <ul className="list">{queue.map((j) => (
                <li key={j.id}><Plate>{j.vehicle.registration}</Plate>
                  <div className="grow"><Link to={`/jobs/${j.id}`}><strong>{j.number}</strong> · {j.vehicle.make} {j.vehicle.model}</Link><p className="sub">{j.complaint}</p></div>
                  <PriorityChip priority={j.priority} />
                  <Button size="sm" variant="primary" disabled={freeBays(state).length === 0} onClick={() => moveJob(j, 'In progress')}>Start work</Button></li>))}</ul>)}
          </div>
        </>}
        {tab === 'overdue' && (
          <section className="card" aria-labelledby="od">
            <h2 id="od" style={{ marginBottom: 'var(--s1)' }}>Overdue jobs</h2>
            {overdue.length === 0 ? <Empty title="Nothing is overdue">Every car is on track for its promised date.</Empty> : (
              <ul className="list">{overdue.map((j) => (
                <li key={j.id}><Plate>{j.vehicle.registration}</Plate>
                  <div className="grow"><Link to={`/jobs/${j.id}`}><strong>{j.number}</strong> · {j.customer.name}</Link><p className="sub">{j.complaint}</p></div>
                  <span className="chip plain">{j.status}</span><LateBadge days={daysLate(j)} /></li>))}</ul>)}
          </section>)}
        {tab === 'insights' && (
          <div className="insights">
            <section className="card span" aria-label="Key rates"><div className="ring-card"><Ring value={util} label="Bay utilisation" /><Ring value={onTime} label="On-time jobs" /><Ring value={collect} label="Billed amount collected" /></div></section>
            <section className="card" aria-labelledby="dw"><h2 id="dw">Due this week</h2><p className="sub">Open jobs by promised date</p>
              <ul className="due">{cols.map((c) => <li key={c.label} className={c.late ? 'late' : ''}><span className="n">{c.n}</span><span className="b" style={{ height: c.n ? 14 + (c.n / dmax) * 76 : 4 }} /><span>{c.label}</span></li>)}</ul></section>
            <section className="card" aria-labelledby="wl"><h2 id="wl" style={{ marginBottom: 'var(--s1)' }}>Mechanic workload</h2>
              <ul className="list">{load.map(({ m, n }) => (
                <li key={m.id}><Avatar name={m.name} /><div className="grow" style={{ minWidth: 100 }}><span>{m.name}</span><div className="bar2" aria-hidden="true"><i style={{ width: `${(n / max) * 100}%` }} /></div></div>
                  <span className={`chip ${n === 0 ? 'warn' : 'plain'}`}>{n === 0 ? 'Idle' : `${n} open`}</span></li>))}</ul></section>
          </div>)}
      </div>
    </>)
}

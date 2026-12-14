import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Link } from '../components/TLink'
import { useUI } from '../state/ui'
import { useJobs } from '../api/hooks'
import { PRIORITIES, STATUSES, STATUS_GLYPH } from '../data/constants'
import { useMove } from '../utils/useMove'
import { useDebounce } from '../utils/useDebounce'
import JobCard from '../components/JobCard'
import { Async, Skeleton } from '../components/Async'
import { Button, Empty, Field } from '../components/ui'
const FILTERS = { garage: ['Cars in the garage', (j) => j.status !== 'Delivered'], parts: ['Waiting for parts', (j) => j.partsWaiting && j.status !== 'Delivered'], unpaid: ['Unpaid invoices', (j) => j.unpaid], overdue: ['Overdue jobs', (j) => j.overdue] }
export default function Board() {
  const { can } = useUI()
  const move = useMove()
  const [params] = useSearchParams()
  const [q, setQ] = useState(''), [status, setStatus] = useState(''), [prio, setPrio] = useState(''), [over, setOver] = useState(null), [sort, setSort] = useState('number')
  const list = useJobs({ q: useDebounce(q.trim(), 300), status, sort, order: sort === 'priority' ? 'desc' : 'asc', limit: 200 })
  const show = params.get('show')
  const named = FILTERS[show], byStatus = STATUSES.includes(show)
  const base = named ? named[1] : byStatus ? (j) => j.status === show : () => true
  const label = named ? named[0] : byStatus ? `Status: ${show}` : null
  const filtering = q || status || prio
  return (
    <>
      <div className="head"><div><h1>Job board</h1><p className="sub">Drag a card to another column, or use its buttons. {list.isFetching && !list.isLoading && <span className="syncing" role="status">Updating…</span>}</p></div>
        {can('jobs.write') && <Link className="btn primary" to="/new">New job</Link>}</div>
      <div className="bar">
        <Field className="grow" id="q" label="Search" type="search" placeholder="Registration, customer or mechanic" autoFocus={params.get('focus') === '1'} value={q} onChange={(e) => setQ(e.target.value)} />
        <Field as="select" id="st" label="Status" value={status} onChange={(e) => setStatus(e.target.value)}><option value="">All statuses</option>{STATUSES.map((s) => <option key={s}>{s}</option>)}</Field>
        <Field as="select" id="pr" label="Priority" value={prio} onChange={(e) => setPrio(e.target.value)}><option value="">All priorities</option>{PRIORITIES.map((s) => <option key={s}>{s}</option>)}</Field>
        <Field as="select" id="so" label="Sort by" value={sort} onChange={(e) => setSort(e.target.value)}><option value="number">Job number</option><option value="promisedDate">Promised date</option><option value="priority">Priority (urgent first)</option></Field>
        {filtering && <Button onClick={() => { setQ(''); setStatus(''); setPrio('') }}>Clear</Button>}
      </div>
      {label && <div className="banner info" role="status">Showing: <strong>{label}</strong>. <Link to="/board">Clear filter</Link></div>}
      <Async queries={list} skeleton={<Skeleton rows={4} height={160} />}>{(all) => {
        const jobs = all.filter(base).filter((j) => !prio || j.priority === prio)
        const drop = (e, s) => { e.preventDefault(); setOver(null); const job = all.find((j) => j.id === e.dataTransfer.getData('text/plain')); if (job) move(job, s) }
        return (<>
          <p className="sub" role="status" style={{ marginBottom: 12 }}>{jobs.length} {jobs.length === 1 ? 'job' : 'jobs'} shown</p>
          {filtering && jobs.length === 0 && <div className="card" style={{ marginBottom: 16 }}><Empty title="No jobs match">Check the spelling or clear the search.</Empty></div>}
          <div className="board">
            {STATUSES.map((s, i) => {
              const col = jobs.filter((j) => j.status === s)
              return (
                <section key={s} className={`col c${i}${over === s ? ' over' : ''}`} aria-label={s}
                  onDragOver={(e) => { e.preventDefault(); setOver(s) }} onDragLeave={() => setOver(null)} onDrop={(e) => drop(e, s)}>
                  <h3><span><span aria-hidden="true">{STATUS_GLYPH[s]}</span> {s}</span><span className="chip plain">{col.length}</span></h3>
                  {col.length ? col.map((j) => <JobCard key={j.id} job={j} />) : (
                    <Empty title="No jobs here">{i === 0 && can('jobs.write') ? <Link to="/new">Raise a new job</Link> : i === 0 ? 'New jobs arrive here.' : `Move a job in from ${STATUSES[i - 1]}.`}</Empty>)}
                </section>)
            })}
          </div></>)
      }}</Async>
    </>)
}

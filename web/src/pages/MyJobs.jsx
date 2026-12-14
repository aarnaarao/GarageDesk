import { useUI } from '../state/ui'
import { useJobs } from '../api/hooks'
import JobCard from '../components/JobCard'
import { Async, Skeleton } from '../components/Async'
import { Empty } from '../components/ui'
export default function MyJobs() {
  const { ui } = useUI()
  const jobs = useJobs()
  return (
    <div style={{ maxWidth: 520 }}>
      <Async queries={jobs} skeleton={<Skeleton rows={3} height={150} />}>{(all) => {
        const mine = all.filter((j) => j.status !== 'Delivered')   // the server already sends only this person's jobs
        return (<>
          <div className="head"><div><h1>My jobs</h1><p className="sub">{ui.name} · {mine.length} open</p></div></div>
          {mine.length === 0 && <div className="card"><Empty title="No jobs assigned to you">Ask the service advisor to assign one.</Empty></div>}
          {['In progress', 'Received', 'Ready'].map((g) => { const js = mine.filter((j) => j.status === g); return js.length ? <section key={g} aria-label={g}><h2 style={{ margin: '16px 0 8px' }}>{g}</h2>{js.map((j) => <JobCard key={j.id} job={j} />)}</section> : null })}
        </>)
      }}</Async>
    </div>)
}

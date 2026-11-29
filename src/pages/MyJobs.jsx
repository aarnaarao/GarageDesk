import { useStore } from '../state/store'
import { inGarage, withDetails } from '../state/selectors'
import JobCard from '../components/JobCard'
import { Empty } from '../components/ui'
export default function MyJobs() {
  const { state } = useStore()
  const me = state.mechanics.find((m) => m.id === state.mechanicId)
  const jobs = state.jobs.filter((j) => j.mechanicId === me.id && inGarage(j)).map((j) => withDetails(state, j))
  const groups = ['In progress', 'Received', 'Ready']
  return (
    <div style={{ maxWidth: 520 }}>
      <div className="head"><div><h1>My jobs</h1><p className="sub">{me.name} · {jobs.length} open</p></div></div>
      {jobs.length === 0 && <div className="card"><Empty title="No jobs assigned to you">Ask the service advisor to assign one.</Empty></div>}
      {groups.map((g) => { const js = jobs.filter((j) => j.status === g); return js.length ? <section key={g} aria-label={g}><h2 style={{ margin: '16px 0 8px' }}>{g}</h2>{js.map((j) => <JobCard key={j.id} job={j} />)}</section> : null })}
    </div>)
}

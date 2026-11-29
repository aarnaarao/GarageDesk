import { Link } from './TLink'
import { useStore } from '../state/store'
import { useMove } from '../utils/useMove'
import { PARTS, STATUSES } from '../data/constants'
import { daysLate, freeBays, isUnpaid } from '../state/selectors'
import { fmtDate } from '../utils/format'
import { Avatar, Button, LateBadge, Plate, PriorityChip } from './ui'
const FWD = { Received: 'Start work', 'In progress': 'Mark ready', Ready: 'Hand over' }
export default function JobCard({ job }) {
  const { state } = useStore(), moveJob = useMove(), mech = state.role === 'Mechanic'
  const i = STATUSES.indexOf(job.status), late = daysLate(job)
  const blocked = job.status === 'Ready' && isUnpaid(job)
  const noBay = job.status === 'Received' && freeBays(state).length === 0
  const issues = Object.entries(job.issues || {})
  return (
    <article className={`job ${job.priority}`} style={{ viewTransitionName: `job-${job.id}` }} draggable
      onDragStart={(e) => { e.dataTransfer.setData('text/plain', job.id); e.dataTransfer.effectAllowed = 'move' }}>
      <div className="top"><Plate>{job.vehicle.registration}</Plate><PriorityChip priority={job.priority} /></div>
      <Link className="t" to={`/jobs/${job.id}`}>{job.number} · {job.vehicle.make} {job.vehicle.model}</Link>
      <p className="sub">{job.customer.name} · {job.complaint}</p>
      <div className="row">{late > 0 && <LateBadge days={late} />}<span className="chip plain">Due {fmtDate(job.promisedDate)}</span>
        {job.bay && <span className="chip plain">Bay {job.bay}</span>}
        {issues.slice(0, 2).map(([k, v]) => <span key={k} className="chip warn">{PARTS.find((x) => x.id === k).label}: {v}</span>)}
        {issues.length > 2 && <span className="chip plain">+{issues.length - 2} more</span>}
        {job.partsWaiting && <span className="chip warn">Waiting for parts</span>}</div>
      <p className="sub who">{job.mechanic ? <><Avatar name={job.mechanic.name} />{job.mechanic.name}</> : 'No mechanic assigned'}</p>
      <div className="row noprint">
        {i > 0 && i < 3 && <Button size="sm" onClick={() => moveJob(job, STATUSES[i - 1])}>Back</Button>}
        {i < 3 && !(mech && i === 2) && <Button size="sm" variant="primary" disabled={blocked || noBay} onClick={() => moveJob(job, STATUSES[i + 1])}>{FWD[job.status]}</Button>}
      </div>
      {blocked && <p className="hint">Record payment on the job before handing over.</p>}
      {noBay && <p className="hint">All six bays are busy.</p>}
    </article>)
}

import { Link } from './TLink'
import { useUI } from '../state/ui'
import { useMove } from '../utils/useMove'
import { PARTS, STATUSES } from '../data/constants'
import { fmtDate } from '../utils/format'
import { Avatar, Button, LateBadge, Plate, PriorityChip } from './ui'
const FWD = { Received: 'Start work', 'In progress': 'Mark ready', Ready: 'Hand over' }
export default function JobCard({ job }) {
  const { can } = useUI(), move = useMove(), mech = !can('jobs.read_all'), canMove = can('jobs.status')
  const i = STATUSES.indexOf(job.status)
  const blocked = job.status === 'Ready' && job.unpaid
  const issues = Object.entries(job.issues || {})
  return (
    <article className={`job ${job.priority}`} style={{ viewTransitionName: `job-${job.id}` }} draggable
      onDragStart={(e) => { e.dataTransfer.setData('text/plain', job.id); e.dataTransfer.effectAllowed = 'move' }}>
      <div className="top"><Plate>{job.vehicle.registration}</Plate><PriorityChip priority={job.priority} /></div>
      <Link className="t" to={`/jobs/${job.id}`}>{job.number} · {job.vehicle.make} {job.vehicle.model}</Link>
      <p className="sub">{job.customer.name} · {job.complaint}</p>
      <div className="row">{job.overdue && <LateBadge days={job.daysLate} />}<span className="chip plain">Due {fmtDate(job.promisedDate)}</span>
        {job.bay && <span className="chip plain">Bay {job.bay}</span>}
        {issues.slice(0, 2).map(([k, v]) => <span key={k} className="chip warn">{PARTS.find((x) => x.id === k)?.label}: {v}</span>)}
        {issues.length > 2 && <span className="chip plain">+{issues.length - 2} more</span>}
        {job.partsWaiting && <span className="chip warn">Waiting for parts</span>}</div>
      <p className="sub who">{job.mechanic ? <><Avatar name={job.mechanic.name} />{job.mechanic.name}</> : 'No mechanic assigned'}</p>
      <div className="row noprint">
        {i > 0 && i < 3 && canMove && !mech && <Button size="sm" disabled={move.pending} onClick={() => move(job, STATUSES[i - 1])}>Back</Button>}
        {i < 3 && canMove && !(mech && i !== 1) && <Button size="sm" variant="primary" disabled={blocked || move.pending} onClick={() => move(job, STATUSES[i + 1])}>{FWD[job.status]}</Button>}
      </div>
      {blocked && <p className="hint">Record payment on the job before handing over.</p>}
    </article>)
}

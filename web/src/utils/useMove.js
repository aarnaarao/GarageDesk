import { useUI } from '../state/ui'
import { useToast } from '../components/Toast'
import { usePatchJob } from '../api/hooks'
import { confetti } from './confetti'
// Moves a job through the API. The server enforces the rules (payment before hand-over, six bays); we show its message.
export function useMove() {
  const patch = usePatchJob()
  const toast = useToast()
  const { can } = useUI()
  const move = (job, status) => {
    if (job.status === status) return
    if (status === 'Delivered' && !can('jobs.write')) return toast('You do not have permission to hand a car over')
    const prev = job.status
    patch.mutate({ id: job.id, version: job.version, status }, {
      onSuccess: (j) => {
        if (status === 'Delivered') confetti()
        toast(`${j.number} moved to ${status}`, { label: 'Undo', run: () => patch.mutate({ id: j.id, version: j.version, status: prev }, { onError: (e) => toast(e.message) }) })
      },
      onError: (e) => toast(e.message),
    })
  }
  move.pending = patch.isPending
  return move
}

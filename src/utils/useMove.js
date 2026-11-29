import { useStore } from '../state/store'
import { useToast } from '../components/Toast'
import { transition } from './transition'
import { confetti } from './confetti'
import { freeBays } from '../state/selectors'
export function useMove() {
  const { state, dispatch } = useStore()
  const toast = useToast()
  return (job, status) => {
    if (job.status === status) return
    if (status === 'Delivered' && state.role === 'Mechanic') return toast('Only the service advisor can hand a car over')
    if (status === 'Delivered' && !job.paidAt) return toast('Record payment before handing the car over')
    if (status === 'In progress' && !job.bay && freeBays(state).length === 0) return toast('All six bays are busy. Finish a job to free one.')
    const prev = job.status
    transition(() => dispatch({ type: 'MOVE_JOB', id: job.id, status }))
    if (status === 'Delivered') confetti()
    toast(`${job.number} moved to ${status}`, { label: 'Undo', run: () => transition(() => dispatch({ type: 'MOVE_JOB', id: job.id, status: prev })) })
  }
}

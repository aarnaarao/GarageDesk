import { Link } from 'react-router-dom'
import { PERMISSION_LABELS } from '../data/constants'
import { useUI } from '../state/ui'
// The 403 state: say what is missing and what to do, never a blank page.
export default function Forbidden({ code }) {
  const { ui } = useUI()
  return (
    <div className="card forbidden" role="alert">
      <p className="eyebrow">Error 403</p>
      <h1>You do not have access to this page</h1>
      <p>This page needs the permission <strong>{PERMISSION_LABELS[code] || code}</strong> (<code>{code}</code>). Your role, <strong>{ui.role}</strong>, does not include it.</p>
      <p className="sub">If you need it, ask a garage Owner. They can change your role in Users.</p>
      <Link className="btn primary" to="/">Go to your home page</Link>
    </div>)
}

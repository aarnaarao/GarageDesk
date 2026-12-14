import { Link as L, NavLink as N, useNavigate } from 'react-router-dom'
import { transition } from '../utils/transition'
const hook = (to, nav) => (e) => {
  if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return
  e.preventDefault(); transition(() => nav(to))
}
export const Link = (p) => { const nav = useNavigate(); return <L {...p} onClick={hook(p.to, nav)} /> }
export const NavLink = (p) => { const nav = useNavigate(); return <N {...p} onClick={hook(p.to, nav)} /> }

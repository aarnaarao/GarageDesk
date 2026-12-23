import { useEffect, useState } from 'react'
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { NavLink } from './components/TLink'
import { flushSync } from 'react-dom'
import { useUI } from './state/ui'
import { useLogout } from './api/hooks'
import { Avatar, Button, Icon } from './components/ui'
import { useToast } from './components/Toast'
import Dashboard from './pages/Dashboard'
import Board from './pages/Board'
import NewJob from './pages/NewJob'
import JobDetail from './pages/JobDetail'
import Customers from './pages/Customers'
import MyJobs from './pages/MyJobs'
import Inventory from './pages/Inventory'
import PartDetail from './pages/PartDetail'
import Users from './pages/Users'
import Audit from './pages/Audit'
import ChangePassword from './pages/ChangePassword'
import Roles from './pages/Roles'
import PurchaseOrder from './pages/PurchaseOrder'
import Appointments from './pages/Appointments'
import Reports from './pages/Reports'
import Forbidden from './pages/Forbidden'
import KnowledgeBase from './pages/KnowledgeBase'
import KbDocument from './pages/KbDocument'
// The sidebar is built from permissions, not from role names: [path, label, icon, permission needed]
const NAV = [
  ['/', 'Dashboard', 'grid', 'dashboard.view'], ['/board', 'Job board', 'board', 'jobs.read_all'], ['/new', 'New job', 'plus', 'jobs.write'], ['/customers', 'Customers', 'users', 'jobs.read_all'], ['/appointments', 'Appointments', 'cal', 'jobs.read_all'], ['/reports', 'Reports', 'coin', 'dashboard.view'],
  ['/mine', 'My jobs', 'clip', 'jobs.read_own', true], ['/inventory', 'Inventory', 'box', 'inventory.read'], ['/users', 'Users', 'users', 'users.manage'], ['/roles', 'Roles', 'key', 'users.manage'], ['/audit', 'Audit log', 'receipt', 'audit.read'], ['/knowledge', 'Knowledge base', 'book', 'kb.manage'],
]
export default function App() {
  const { ui, can } = useUI()
  const nav = useNavigate()
  const toast = useToast()
  const logout = useLogout()
  const [dark, setDark] = useState(() => window.matchMedia('(prefers-color-scheme: dark)').matches)
  useEffect(() => { document.documentElement.dataset.theme = dark ? 'dark' : 'light' }, [dark])
  // After a "session expired" login, put the person back where they were.
  useEffect(() => { try { const r = sessionStorage.getItem('garagedesk.returnTo'); if (r) { sessionStorage.removeItem('garagedesk.returnTo'); nav(r, { replace: true }) } } catch { /* ignore */ } }, [nav])
  useEffect(() => {
    const h = (e) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return
      const t = e.target
      if (/INPUT|TEXTAREA|SELECT/.test(t.tagName) || t.isContentEditable) return
      if (e.key === '/') { e.preventDefault(); const el = document.getElementById('q') || document.getElementById('cq') || document.getElementById('pq'); if (el) el.focus(); else if (can('jobs.read_all')) nav('/board?focus=1') }
      if ((e.key === 'n' || e.key === 'N') && can('jobs.write')) nav('/new')
    }
    window.addEventListener('keydown', h); return () => window.removeEventListener('keydown', h)
  })
  const link = ({ isActive }) => `nav${isActive ? ' active' : ''}`
  const toggleTheme = (e) => {
    const x = e.clientX, y = e.clientY, r = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y))
    if (typeof document.startViewTransition !== 'function' || matchMedia('(prefers-reduced-motion: reduce)').matches) { setDark(!dark); return }
    document.documentElement.dataset.vt = 'theme'
    const t = document.startViewTransition(() => flushSync(() => setDark((d) => !d)))
    t.ready.then(() => document.documentElement.animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${r}px at ${x}px ${y}px)`] }, { duration: 550, easing: 'ease-in', pseudoElement: '::view-transition-new(root)' }))
    t.finished.finally(() => { delete document.documentElement.dataset.vt })
  }
  const signOut = () => logout.mutate(undefined, { onSuccess: () => toast('You are logged out') })
  const home = can('dashboard.view') ? '/' : can('jobs.read_own') ? '/mine' : '/inventory'
  const items = NAV.filter(([, , , code, ownOnly]) => can(code) && (!ownOnly || !can('jobs.read_all')))
  const guard = (code, el) => (can(code) ? el : <Forbidden code={code} />)
  return (
    <div className="shell">
      <a className="skip" href="#main">Skip to content</a>
      <header className="mtop"><div className="brand"><i>GD</i>GarageDesk</div>
        <span className="mwho">{ui.name} · {ui.role}</span>
        <button type="button" className="btn sm" aria-pressed={dark} onClick={toggleTheme}>{dark ? 'Light' : 'Dark'}</button>
        <button type="button" className="btn sm" onClick={signOut}>Log out</button></header>
      <nav className="side" aria-label="Main">
        <div className="brand"><i>GD</i>GarageDesk</div>
        {items.map(([to, label, ic]) => <NavLink key={to} to={to} end={to === '/'} className={link}><Icon name={ic} />{label}</NavLink>)}
        <p className="kbd-hint"><kbd>/</kbd> search{can('jobs.write') && <> · <kbd>N</kbd> new job</>}</p>
        <div className="spacer" />
        <div className="user-chip"><Avatar name={ui.name} /><div><strong>{ui.name}</strong><small>{ui.role}</small></div></div>
        <NavLink to="/account" className={link}>Change password</NavLink>
        <Button size="sm" aria-pressed={dark} onClick={toggleTheme}>{dark ? 'Switch to light theme' : 'Switch to dark theme'}</Button>
        <Button size="sm" disabled={logout.isPending} onClick={signOut}>Log out</Button>
      </nav>
      <main id="main" className="main">
        <Routes>
          <Route path="/" element={can('dashboard.view') ? <Dashboard /> : <Navigate to={home} replace />} />
          <Route path="/board" element={guard('jobs.read_all', <Board />)} /><Route path="/new" element={guard('jobs.write', <NewJob />)} />
          <Route path="/customers" element={guard('jobs.read_all', <Customers />)} /><Route path="/mine" element={guard('jobs.read_own', <MyJobs />)} />
          <Route path="/jobs/:id" element={<JobDetail />} />
          <Route path="/inventory" element={guard('inventory.read', <Inventory />)} /><Route path="/inventory/:id" element={guard('inventory.read', <PartDetail />)} />
          <Route path="/users" element={guard('users.manage', <Users />)} /><Route path="/audit" element={guard('audit.read', <Audit />)} />
          <Route path="/appointments" element={guard('jobs.read_all', <Appointments />)} /><Route path="/reports" element={guard('dashboard.view', <Reports />)} />
          <Route path="/roles" element={guard('users.manage', <Roles />)} /><Route path="/orders/:id" element={guard('inventory.read', <PurchaseOrder />)} />
          <Route path="/knowledge" element={guard('kb.manage', <KnowledgeBase />)} /><Route path="/knowledge/:id" element={guard('kb.manage', <KbDocument />)} />
          <Route path="/account" element={<ChangePassword />} />
          <Route path="/login" element={<Navigate to="/" replace />} />
          <Route path="*" element={<p>Page not found. <a href={home}>Go home</a>.</p>} />
        </Routes>
      </main>
    </div>)
}

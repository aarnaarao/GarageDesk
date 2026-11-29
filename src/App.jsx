import { useEffect, useState } from 'react'
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { NavLink } from './components/TLink'
import { flushSync } from 'react-dom'
import { useStore } from './state/store'
import { Button, ConfirmDialog, Field, Icon } from './components/ui'
import { useToast } from './components/Toast'
import Dashboard from './pages/Dashboard'
import Board from './pages/Board'
import NewJob from './pages/NewJob'
import JobDetail from './pages/JobDetail'
import Customers from './pages/Customers'
import MyJobs from './pages/MyJobs'
const NAV = {
  Advisor: [['/', 'Dashboard', 'grid'], ['/board', 'Job board', 'board'], ['/new', 'New job', 'plus'], ['/customers', 'Customers', 'users']],
  Owner: [['/', 'Dashboard', 'grid'], ['/board', 'Job board', 'board'], ['/customers', 'Customers', 'users']],
  Mechanic: [['/mine', 'My jobs', 'clip']],
}
export default function App() {
  const { state, dispatch } = useStore()
  const nav = useNavigate()
  const toast = useToast()
  const [ask, setAsk] = useState(false)
  const [dark, setDark] = useState(() => window.matchMedia('(prefers-color-scheme: dark)').matches)
  useEffect(() => { document.documentElement.dataset.theme = dark ? 'dark' : 'light' }, [dark])
  useEffect(() => {
    const h = (e) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return
      const t = e.target
      if (/INPUT|TEXTAREA|SELECT/.test(t.tagName) || t.isContentEditable) return
      if (e.key === '/') { e.preventDefault(); const el = document.getElementById('q') || document.getElementById('cq'); if (el) el.focus(); else nav('/board?focus=1') }
      if ((e.key === 'n' || e.key === 'N') && state.role === 'Advisor') nav('/new')
    }
    window.addEventListener('keydown', h); return () => window.removeEventListener('keydown', h)
  }, [nav, state.role])
  const link = ({ isActive }) => `nav${isActive ? ' active' : ''}`
  const toggleTheme = (e) => {
    const x = e.clientX, y = e.clientY, r = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y))
    if (typeof document.startViewTransition !== 'function' || matchMedia('(prefers-reduced-motion: reduce)').matches) { setDark(!dark); return }
    document.documentElement.dataset.vt = 'theme'
    const t = document.startViewTransition(() => flushSync(() => setDark((d) => !d)))
    t.ready.then(() => document.documentElement.animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${r}px at ${x}px ${y}px)`] }, { duration: 550, easing: 'ease-in', pseudoElement: '::view-transition-new(root)' }))
    t.finished.finally(() => { delete document.documentElement.dataset.vt })
  }
  const setRole = (role, mechanicId = state.mechanicId) => { dispatch({ type: 'SET_ROLE', role, mechanicId }); nav(role === 'Mechanic' ? '/mine' : '/') }
  const home = state.role === 'Mechanic' ? '/mine' : '/'
  return (
    <div className="shell">
      <a className="skip" href="#main">Skip to content</a>
      <header className="mtop"><div className="brand"><i>GD</i>GarageDesk</div>
        <select aria-label="View as" value={state.role} onChange={(e) => setRole(e.target.value)}><option>Advisor</option><option>Mechanic</option><option>Owner</option></select>
        {state.role === 'Mechanic' && <select aria-label="Mechanic" value={state.mechanicId} onChange={(e) => setRole('Mechanic', e.target.value)}>{state.mechanics.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</select>}
        <button type="button" className="btn sm" aria-pressed={dark} onClick={toggleTheme}>{dark ? 'Light' : 'Dark'}</button>
        <button type="button" className="btn sm" onClick={() => setAsk(true)}>Reset</button></header>
      <nav className="side" aria-label="Main">
        <div className="brand"><i>GD</i>GarageDesk</div>
        {NAV[state.role].map(([to, label, ic]) => <NavLink key={to} to={to} end={to === '/'} className={link}><Icon name={ic} />{label}</NavLink>)}
        <p className="kbd-hint"><kbd>/</kbd> search · <kbd>N</kbd> new job</p>
        <div className="spacer" />
        <Field as="select" id="role" label="View as" value={state.role} onChange={(e) => setRole(e.target.value)}>
          <option>Advisor</option><option>Mechanic</option><option>Owner</option></Field>
        {state.role === 'Mechanic' && <Field as="select" id="who" label="Mechanic" value={state.mechanicId} onChange={(e) => setRole('Mechanic', e.target.value)}>
          {state.mechanics.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</Field>}
        <Button size="sm" aria-pressed={dark} onClick={toggleTheme}>{dark ? 'Switch to light theme' : 'Switch to dark theme'}</Button>
        <Button size="sm" onClick={() => setAsk(true)}>Reset demo data</Button>
      </nav>
      <main id="main" className="main">
        <Routes>
          <Route path="/" element={state.role === 'Mechanic' ? <Navigate to="/mine" replace /> : <Dashboard />} />
          <Route path="/board" element={<Board />} /><Route path="/new" element={<NewJob />} />
          <Route path="/customers" element={<Customers />} /><Route path="/mine" element={<MyJobs />} />
          <Route path="/jobs/:id" element={<JobDetail />} />
          <Route path="*" element={<p>Page not found. <a href={home}>Go home</a>.</p>} />
        </Routes>
      </main>
      <ConfirmDialog open={ask} title="Reset demo data?" body="Every job, customer and payment you added goes back to the starting set."
        confirmLabel="Reset data" onCancel={() => setAsk(false)} onConfirm={() => { dispatch({ type: 'RESET' }); setAsk(false); toast('Demo data reset') }} />
    </div>)
}

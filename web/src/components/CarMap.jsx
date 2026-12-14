import { Component, lazy, Suspense, useState } from 'react'
import { PARTS } from '../data/constants'
const Car3D = lazy(() => import('./Car3D'))
const canGL = () => { try { return !!document.createElement('canvas').getContext('webgl') } catch { return false } }
class Guard extends Component {
  state = { bad: false }
  static getDerivedStateFromError() { return { bad: true } }
  render() { return this.state.bad ? this.props.fallback : this.props.children }
}
export default function CarMap({ value = {}, onChange, readOnly = false }) {
  const [gl] = useState(canGL)
  const [mode, setMode] = useState(gl ? '3d' : '2d')
  const set = (id, issue) => onChange({ ...value, [id]: issue })
  const clear = (id) => { const n = { ...value }; delete n[id]; onChange(n) }
  const toggle = (p) => { if (!readOnly) (value[p.id] ? clear(p.id) : set(p.id, p.issues[0])) }
  const flagged = PARTS.filter((p) => value[p.id])
  const flat = (
    <svg viewBox="0 0 240 440" role="group" aria-label="Top view of the car. Select a part to flag a problem.">
      {[[42, 90], [176, 90], [42, 300], [176, 300]].map(([x, y]) => <rect key={`${x}-${y}`} className="car-wheel" x={x} y={y} width="22" height="52" rx="6" />)}
      <rect className="car-body" x="62" y="20" width="116" height="400" rx="50" />
      <path className="car-glass" d="M78 128 Q120 112 162 128 L156 172 L84 172 Z" />
      <path className="car-glass" d="M84 276 L156 276 L162 318 Q120 332 78 318 Z" />
      <rect className="car-glass" x="84" y="178" width="72" height="92" rx="8" />
      {PARTS.filter((p) => !readOnly || value[p.id]).map((p) => {
        const on = !!value[p.id]
        return (
          <g key={p.id} className={`spot${on ? ' on' : ''}`} role="button" tabIndex={readOnly ? -1 : 0} aria-pressed={on}
            aria-label={`${p.label}${on ? `, flagged: ${value[p.id]}` : ', not flagged'}`}
            onClick={() => toggle(p)} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(p) } }}>
            <circle cx={p.x} cy={p.y} r="15" /><text x={p.x} y={p.y + 5} textAnchor="middle">{on ? '!' : '+'}</text>
          </g>)
      })}
    </svg>)
  return (
    <div className="carmap">
      <div>
        {gl && <div className="seg" role="group" aria-label="Car view">
          <button type="button" aria-pressed={mode === '3d'} onClick={() => setMode('3d')}>3D view</button>
          <button type="button" aria-pressed={mode === '2d'} onClick={() => setMode('2d')}>Flat view</button></div>}
        {mode === '3d'
          ? <Guard fallback={flat}><Suspense fallback={flat}><Car3D value={value} onToggle={toggle} readOnly={readOnly} /></Suspense></Guard>
          : flat}
        {mode === '3d' && <p className="hint">{readOnly ? 'Drag to rotate.' : 'Drag to rotate, tap a white dot to flag a problem.'}</p>}
        {mode === '3d' && !readOnly && (
          <div className="pchips" role="group" aria-label="Flag a part">
            {PARTS.map((p) => <button type="button" key={p.id} className={`pchip${value[p.id] ? ' on' : ''}`} aria-pressed={!!value[p.id]} onClick={() => toggle(p)}>{p.label}</button>)}
          </div>)}
      </div>
      <div aria-live="polite">
        {flagged.length === 0
          ? <p className="hint">{readOnly ? 'No problems flagged on the car.' : 'No problems flagged yet. Select a spot on the car to start.'}</p>
          : flagged.map((p) => (
            <div className="flag" key={p.id}>
              <strong>{p.label}</strong>
              {readOnly ? <span className="chip warn">{value[p.id]}</span> : <>
                <select aria-label={`Issue for ${p.label}`} value={value[p.id]} onChange={(e) => set(p.id, e.target.value)}>{p.issues.map((i) => <option key={i}>{i}</option>)}</select>
                <button type="button" className="btn sm" onClick={() => clear(p.id)}>Clear</button></>}
            </div>))}
      </div>
    </div>)
}

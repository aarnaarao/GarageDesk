import { useState } from 'react'
import { PARTS } from '../data/constants'
import { Link } from './TLink'
import { Plate } from './ui'
const POS = { hl: [502, 210], en: [440, 176], ba: [474, 188], fl: [434, 228], fr: [456, 248], br: [444, 238], ac: [330, 176], rl: [222, 228], rr: [244, 248], su: [340, 254], tl: [173, 214], ex: [188, 246] }
const gear = (r, n) => {
  const ri = r * 0.78, p = []
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2, w = Math.PI / n / 2
    ;[[a - w, ri], [a - w * 0.6, r], [a + w * 0.6, r], [a + w, ri]].forEach(([t, rr]) => p.push(`${(Math.cos(t) * rr).toFixed(1)},${(Math.sin(t) * rr).toFixed(1)}`))
  }
  return p.join(' ')
}
const Wheel = ({ x, y }) => (
  <g transform={`translate(${x} ${y})`}>
    <circle r="29" fill="#0B1219" />
    <g className="spin"><circle r="25" fill="#16202A" stroke="#2B3541" strokeWidth="2" /><circle r="14" fill="#C9D1D8" />
      {[0, 72, 144, 216, 288].map((a) => <rect key={a} x="-2" y="-14" width="4" height="12" fill="#6B7885" transform={`rotate(${a})`} />)}<circle r="4" fill="#17212B" /></g>
  </g>)
export default function Workshop({ jobs = [] }) {
  const [k, setK] = useState(0)
  const idx = jobs.length ? Math.min(k, jobs.length - 1) : 0
  const job = jobs.length ? jobs[idx] : null
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const tilt = (e) => {
    if (calm) return
    const r = e.currentTarget.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5
    e.currentTarget.style.setProperty('--rx', `${(-y * 7).toFixed(2)}deg`); e.currentTarget.style.setProperty('--ry', `${(x * 9).toFixed(2)}deg`)
  }
  const flat = (e) => { e.currentTarget.style.setProperty('--rx', '0deg'); e.currentTarget.style.setProperty('--ry', '0deg') }
  const flags = job ? Object.entries(job.issues || {}) : []
  const label = (id) => PARTS.find((p) => p.id === id).label
  return (
    <figure className="workshop" onMouseMove={tilt} onMouseLeave={flat}>
      <svg viewBox="0 0 640 340" role="img" aria-label={job ? `Workshop scene: ${job.number} on the lift with ${flags.length} flagged ${flags.length === 1 ? 'problem' : 'problems'}.` : 'Workshop scene: the lift is free.'}>
        <defs><linearGradient id="cone" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#F5C518" stopOpacity=".3" /><stop offset="1" stopColor="#F5C518" stopOpacity="0" /></linearGradient></defs>
        <rect width="640" height="340" rx="16" fill="#101A24" />
        <rect y="292" width="640" height="48" fill="#0A1118" /><line x1="0" y1="292" x2="640" y2="292" stroke="rgba(255,255,255,.14)" />
        <rect x="22" y="22" width="190" height="116" rx="10" fill="rgba(255,255,255,.05)" stroke="rgba(255,255,255,.12)" />
        <g fill="rgba(255,255,255,.38)">
          <g transform="translate(48 46) rotate(35)"><rect y="6" width="72" height="8" rx="4" /><circle cy="10" r="10" /><circle cx="72" cy="10" r="8" /></g>
          <g transform="translate(138 38) rotate(-18)"><rect x="0" y="10" width="8" height="66" rx="3" /><rect x="-14" width="38" height="16" rx="3" /></g>
          <g transform="translate(184 40)"><rect x="-2" width="12" height="24" rx="5" /><rect y="14" width="8" height="60" rx="3" /></g>
        </g>
        <g className="lamp"><line x1="470" y1="0" x2="470" y2="30" stroke="#3A4551" strokeWidth="3" /><path d="M448 48 Q470 22 492 48 Z" fill="#3A4551" /><polygon className="cone" points="452,48 488,48 570,292 372,292" fill="url(#cone)" /></g>
        <rect x="138" y="70" width="14" height="222" fill="#2B3541" /><rect x="530" y="70" width="14" height="222" fill="#2B3541" />
        <rect x="124" y="284" width="42" height="8" rx="2" fill="#3A4551" /><rect x="516" y="284" width="42" height="8" rx="2" fill="#3A4551" />
        <g key={job ? job.id : 'none'} className="enter"><g className="lift">
          <rect x="146" y="246" width="100" height="8" rx="3" fill="#6B7885" /><rect x="432" y="246" width="106" height="8" rx="3" fill="#6B7885" />
          <path d="M170 236 L170 214 Q170 200 190 196 L250 190 L290 160 Q300 152 316 152 L396 152 Q414 152 426 166 L452 192 L486 198 Q504 202 506 220 L506 236 Z" fill="#F5C518" />
          <path d="M298 164 L350 160 L350 190 L272 192 Z M360 160 L396 160 Q404 160 410 168 L426 190 L360 190 Z" fill="#17212B" opacity=".88" />
          <rect x="498" y="206" width="9" height="8" fill="#fff" /><rect x="170" y="208" width="6" height="12" fill="#FF5A52" />
          <Wheel x={232} y={238} /><Wheel x={444} y={238} />
          <g transform="translate(444 238)"><g className="wrench"><rect x="2" y="-7" width="52" height="14" rx="7" fill="#C9D1D8" stroke="#17212B" strokeWidth="1.5" /><circle r="11" fill="#C9D1D8" stroke="#17212B" strokeWidth="1.5" /><circle r="4" fill="#17212B" /></g></g>
          {[[-14, -16, 0], [-8, -22, 0.4], [-18, -8, 0.8]].map(([dx, dy, d], i) => <circle key={i} className="spark" cx="462" cy="226" r="2.2" fill="#FFD84A" style={{ '--dx': `${-dx}px`, '--dy': `${dy}px`, animationDelay: `${d}s` }} />)}
          {flags.map(([id, issue]) => (
            <g key={id} transform={`translate(${POS[id][0]} ${POS[id][1]})`}><title>{`${label(id)}: ${issue}`}</title><circle className="ping" r="9" /><circle r="5" fill="#FF5A52" stroke="#fff" strokeWidth="1.5" /></g>))}
        </g></g>
        <g transform="translate(584 238)"><g className="spin"><polygon points={gear(24, 10)} fill="rgba(255,255,255,.16)" stroke="rgba(255,255,255,.4)" /><circle r="7" fill="#101A24" /></g></g>
        <g transform="translate(616 264)"><g className="spin rev"><polygon points={gear(18, 8)} fill="rgba(245,197,24,.3)" stroke="rgba(245,197,24,.6)" /><circle r="5" fill="#101A24" /></g></g>
        <rect className="lights" width="640" height="340" rx="16" fill="#000" />
      </svg>
      <figcaption className="wk-cap">
        {job ? <><span className="wk-tag">On the lift</span><Plate>{job.vehicle.registration}</Plate>
          <Link to={`/jobs/${job.id}`}>{job.number} · {job.vehicle.make} {job.vehicle.model}</Link>
          <span>{flags.length ? `Flagged: ${flags.map(([id, i]) => `${label(id)} (${i})`).join(', ')}` : job.complaint}</span></>
          : <><span className="wk-tag">Lift free</span><span>No car in progress right now.</span></>}
        {jobs.length > 1 && <span className="wk-nav"><button type="button" aria-label="Previous car" onClick={() => setK((idx + jobs.length - 1) % jobs.length)}>‹</button><span>{idx + 1} of {jobs.length}</span><button type="button" aria-label="Next car" onClick={() => setK((idx + 1) % jobs.length)}>›</button></span>}
      </figcaption>
    </figure>)
}

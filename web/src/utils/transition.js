import { flushSync } from 'react-dom'
const ok = () => typeof document.startViewTransition === 'function' && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
export function transition(fn, tag) {
  if (!ok()) { fn(); return null }
  if (tag) document.documentElement.dataset.vt = tag
  const t = document.startViewTransition(() => flushSync(fn))
  t.finished.finally(() => { delete document.documentElement.dataset.vt })
  return t
}

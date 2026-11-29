export function confetti() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const colors = ['#F5C518', '#E5322D', '#17694A', '#1D4ED8', '#FFFFFF']
  const box = document.createElement('div'); box.className = 'confetti'; box.setAttribute('aria-hidden', 'true')
  for (let i = 0; i < 60; i++) {
    const p = document.createElement('i')
    p.style.cssText = `left:${Math.random() * 100}%;background:${colors[i % 5]};--dx:${(Math.random() - 0.5) * 300}px;--r:${Math.random() * 720}deg;animation-delay:${Math.random() * 0.2}s;animation-duration:${1.2 + Math.random() * 0.8}s`
    box.appendChild(p)
  }
  document.body.appendChild(box); setTimeout(() => box.remove(), 2400)
}

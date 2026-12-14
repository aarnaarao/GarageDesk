export default function AuthShell({ title, subtitle, children }) {
  return (
    <div className="auth">
      <aside className="auth-side">
        <div className="brand"><i>GD</i>GarageDesk</div>
        <p className="tag">From drop-off to paid invoice.</p>
        <p>One place for job cards, estimates and billing, with the right screens for each person in the garage.</p>
        <ul><li>Advisors raise jobs and bill customers</li><li>Mechanics see their own work</li><li>Owners watch the whole day at a glance</li></ul>
      </aside>
      <main className="auth-main">
        <div className="card auth-card"><div><h1 style={{ fontSize: 'var(--t-xl)' }}>{title}</h1><p className="sub">{subtitle}</p></div>{children}</div>
      </main>
    </div>)
}

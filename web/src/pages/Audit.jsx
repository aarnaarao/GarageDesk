import { useState } from 'react'
import { useAudit } from '../api/hooks'
import { useDebounce } from '../utils/useDebounce'
import { Async, Skeleton } from '../components/Async'
import { Button, Empty, Field, Pager, when } from '../components/ui'
const LIMIT = 20
const GROUPS = [['login', 'Logins'], ['user', 'User changes'], ['stock', 'Stock changes'], ['part', 'Parts'], ['payment', 'Payments'], ['job', 'Jobs'], ['supplier', 'Suppliers']]
export default function Audit() {
  const [action, setAction] = useState(''), [q, setQ] = useState(''), [offset, setOffset] = useState(0)
  const list = useAudit({ action, q: useDebounce(q.trim(), 300), limit: LIMIT, offset })
  return (
    <>
      <div className="head"><div><h1>Audit log</h1><p className="sub">Who did what, newest first. Entries are never edited. {list.isFetching && !list.isLoading && <span className="syncing" role="status">Updating…</span>}</p></div></div>
      <div className="bar">
        <Field as="select" id="aa" label="What" value={action} onChange={(e) => { setAction(e.target.value); setOffset(0) }}><option value="">Everything</option>{GROUPS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Field>
        <Field className="grow" id="aq" label="Search details" type="search" value={q} onChange={(e) => { setQ(e.target.value); setOffset(0) }} />
        {(action || q) && <Button onClick={() => { setAction(''); setQ(''); setOffset(0) }}>Clear</Button>}
      </div>
      <Async queries={list} skeleton={<Skeleton rows={5} height={44} />}>{({ rows, total }) => rows.length === 0 ? <div className="card"><Empty title="No entries">Nothing matches these filters.</Empty></div> : (<>
        <div className="card tablewrap"><table><caption className="sr">Audit log</caption>
          <thead><tr><th scope="col">When</th><th scope="col">Who</th><th scope="col">Action</th><th scope="col">Details</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.id}><td>{when(r.at)}</td><td>{r.user || 'Not logged in'}</td><td><code>{r.action}</code></td><td>{r.detail}</td></tr>)}</tbody></table></div>
        <Pager total={total} limit={LIMIT} offset={offset} onChange={setOffset} /></>)}</Async>
    </>)
}

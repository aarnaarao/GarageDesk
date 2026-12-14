import { useEffect, useState } from 'react'
import { usePermissionLabels, useRoles, useSetRolePermissions } from '../api/hooks'
import { useToast } from '../components/Toast'
import { Async, Skeleton } from '../components/Async'
import { Button } from '../components/ui'
function Matrix({ roles, labels }) {
  const save = useSetRolePermissions(), toast = useToast()
  const [draft, setDraft] = useState(() => Object.fromEntries(roles.map((r) => [r.id, new Set(r.permissions)])))
  useEffect(() => setDraft(Object.fromEntries(roles.map((r) => [r.id, new Set(r.permissions)]))), [roles])
  const codes = Object.keys(labels)
  const dirty = (r) => { const a = draft[r.id], b = new Set(r.permissions); return a.size !== b.size || [...a].some((c) => !b.has(c)) }
  const toggle = (r, c) => setDraft((d) => { const s = new Set(d[r.id]); s.has(c) ? s.delete(c) : s.add(c); return { ...d, [r.id]: s } })
  const submit = (r) => save.mutate({ id: r.id, permissions: [...draft[r.id]] }, { onSuccess: () => toast(`${r.name} permissions saved`), onError: (e) => toast(e.message) })
  return (
    <div className="card tablewrap">
      <table className="matrix"><caption className="sr">Which permissions each role has</caption>
        <thead><tr><th scope="col">Permission</th>{roles.map((r) => <th scope="col" key={r.id}>{r.name}</th>)}</tr></thead>
        <tbody>{codes.map((c) => (
          <tr key={c}><th scope="row">{labels[c]}<br /><code className="hint">{c}</code></th>
            {roles.map((r) => { const lock = r.name === 'Owner' && c === 'users.manage'
              return <td key={r.id}><input type="checkbox" checked={draft[r.id].has(c)} disabled={lock} onChange={() => toggle(r, c)} aria-label={`${r.name}: ${labels[c]}${lock ? ' (always on)' : ''}`} /></td> })}</tr>))}
          <tr><th scope="row">Save</th>{roles.map((r) => <td key={r.id}><Button size="sm" variant="primary" disabled={!dirty(r) || save.isPending} onClick={() => submit(r)}>{dirty(r) ? 'Save' : 'Saved'}</Button></td>)}</tr>
        </tbody></table>
    </div>)
}
export default function Roles() {
  const roles = useRoles(), labels = usePermissionLabels()
  return (
    <>
      <div className="head"><div><h1>Roles and permissions</h1><p className="sub">Choose what each role can do. Changes apply on the person's very next action. The Owner role always keeps "Manage users".</p></div></div>
      <Async queries={[roles, labels]} skeleton={<Skeleton rows={4} height={44} />}>{(r, l) => <Matrix roles={r} labels={l} />}</Async>
    </>)
}

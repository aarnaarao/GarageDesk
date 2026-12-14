import { useState } from 'react'
import { useCreateUser, usePatchUser, useResetPassword, useUsers } from '../api/hooks'
import { ROLES } from '../data/constants'
import { useUI } from '../state/ui'
import { useDebounce } from '../utils/useDebounce'
import { useToast } from '../components/Toast'
import { Async, Skeleton } from '../components/Async'
import { Button, ConfirmDialog, Empty, Field, Modal, Pager, SortTh, when } from '../components/ui'
const LIMIT = 10
const fieldErrors = (err) => (Object.keys(err.fields || {}).length ? err.fields : { form: err.message })
function UserForm({ user, onClose }) {
  const create = useCreateUser(), patch = usePatchUser(), toast = useToast()
  const [f, setF] = useState({ name: user?.name || '', email: user?.email || '', role: user?.role || 'Mechanic', password: '', mustChangePassword: true })
  const [errors, setErrors] = useState({})
  const m = user ? patch : create
  const on = (e) => setF({ ...f, [e.target.name]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const submit = (e) => {
    e.preventDefault()
    const er = {}
    if (!f.name.trim()) er.name = 'Enter a name.'
    if (!user && !/^\S+@\S+\.\S+$/.test(f.email.trim())) er.email = 'Enter a valid email address.'
    if (!user && !(f.password.length >= 8 && /[A-Za-z]/.test(f.password) && /\d/.test(f.password))) er.password = 'Use 8 or more characters with a letter and a number.'
    setErrors(er)
    if (Object.keys(er).length) return document.getElementById(Object.keys(er)[0])?.focus()
    const done = { onSuccess: () => { toast(user ? 'User updated' : 'User created'); onClose() }, onError: (err) => { const e2 = fieldErrors(err); setErrors(e2); const k = Object.keys(e2).find((x) => x !== 'form'); if (k) document.getElementById(k)?.focus() } }
    if (user) patch.mutate({ id: user.id, name: f.name.trim(), role: f.role }, done)
    else create.mutate({ name: f.name.trim(), email: f.email.trim(), role: f.role, password: f.password, mustChangePassword: f.mustChangePassword }, done)
  }
  return (
    <form onSubmit={submit} noValidate className="auth-form">
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <Field id="name" label="Full name" value={f.name} onChange={on} error={errors.name} />
      <Field id="email" label="Email" type="email" value={f.email} onChange={on} error={errors.email} disabled={!!user} hint={user ? 'The email cannot be changed.' : undefined} />
      <Field as="select" id="role" label="Role" value={f.role} onChange={on} error={errors.role}>{ROLES.map((r) => <option key={r}>{r}</option>)}</Field>
      {!user && <>
        <Field id="password" label="First password" type="text" autoComplete="off" value={f.password} onChange={on} error={errors.password} hint="Tell the person this password. 8 or more characters with a letter and a number." />
        <label className="check"><input type="checkbox" name="mustChangePassword" checked={f.mustChangePassword} onChange={on} /> They must choose a new password at first login</label></>}
      <div className="row"><Button onClick={onClose}>Cancel</Button><Button variant="primary" type="submit" disabled={m.isPending}>{m.isPending ? 'Saving…' : user ? 'Save changes' : 'Create user'}</Button></div>
    </form>)
}
function ResetForm({ user, onClose }) {
  const reset = useResetPassword(), toast = useToast()
  const [pw, setPw] = useState(''), [must, setMust] = useState(true), [err, setErr] = useState('')
  const submit = (e) => {
    e.preventDefault()
    if (!(pw.length >= 8 && /[A-Za-z]/.test(pw) && /\d/.test(pw))) return setErr('Use 8 or more characters with a letter and a number.')
    reset.mutate({ id: user.id, password: pw, mustChangePassword: must }, { onSuccess: () => { toast(`Password reset for ${user.name}`); onClose() }, onError: (e2) => setErr(e2.fields?.password || e2.message) })
  }
  return (
    <form onSubmit={submit} noValidate className="auth-form">
      <p className="sub">Set a temporary password for {user.name}. Their old password stops working at once.</p>
      <Field id="pw" label="Temporary password" autoComplete="off" value={pw} onChange={(e) => { setPw(e.target.value); setErr('') }} error={err} />
      <label className="check"><input type="checkbox" checked={must} onChange={(e) => setMust(e.target.checked)} /> They must choose a new password at next login</label>
      <div className="row"><Button onClick={onClose}>Cancel</Button><Button variant="primary" type="submit" disabled={reset.isPending}>{reset.isPending ? 'Saving…' : 'Reset password'}</Button></div>
    </form>)
}
export default function Users() {
  const { ui } = useUI()
  const toast = useToast(), patch = usePatchUser()
  const [q, setQ] = useState(''), [role, setRole] = useState(''), [active, setActive] = useState(''), [offset, setOffset] = useState(0), [sort, setSort] = useState('name'), [order, setOrder] = useState('asc')
  const onSort = (f, o) => { setSort(f); setOrder(o); setOffset(0) }
  const [dlg, setDlg] = useState(null)   // { kind: 'new' | 'edit' | 'reset' | 'toggle', user }
  const list = useUsers({ q: useDebounce(q.trim(), 300), role, active, sort, order, limit: LIMIT, offset })
  const filtering = q || role || active
  const close = () => setDlg(null)
  const toggle = () => patch.mutate({ id: dlg.user.id, isActive: !dlg.user.isActive }, { onSuccess: () => toast(dlg.user.isActive ? `${dlg.user.name} deactivated` : `${dlg.user.name} reactivated`), onError: (e) => toast(e.message) })
  return (
    <>
      <div className="head"><div><h1>Users</h1><p className="sub">Create accounts, change roles and switch accounts off. Nobody is ever deleted. {list.isFetching && !list.isLoading && <span className="syncing" role="status">Updating…</span>}</p></div>
        <Button variant="primary" onClick={() => setDlg({ kind: 'new' })}>Add user</Button></div>
      <div className="bar">
        <Field className="grow" id="uq" label="Search" type="search" placeholder="Name or email" value={q} onChange={(e) => { setQ(e.target.value); setOffset(0) }} />
        <Field as="select" id="ur" label="Role" value={role} onChange={(e) => { setRole(e.target.value); setOffset(0) }}><option value="">All roles</option>{ROLES.map((r) => <option key={r}>{r}</option>)}</Field>
        <Field as="select" id="ua" label="Status" value={active} onChange={(e) => { setActive(e.target.value); setOffset(0) }}><option value="">Active and deactivated</option><option value="true">Active only</option><option value="false">Deactivated only</option></Field>
        {filtering && <Button onClick={() => { setQ(''); setRole(''); setActive(''); setOffset(0) }}>Clear</Button>}
      </div>
      <Async queries={list} skeleton={<Skeleton rows={4} height={52} />}>{({ rows, total }) => rows.length === 0 ? (
        <div className="card"><Empty title={filtering ? 'No users match' : 'No users yet'}>{filtering ? 'Check the spelling or clear the filters.' : 'Add the first user.'}</Empty></div>) : (<>
        <div className="card tablewrap"><table><caption className="sr">Users</caption>
          <thead><tr><SortTh label="Name" field="name" {...{ sort, order, onSort }} /><SortTh label="Email" field="email" {...{ sort, order, onSort }} /><SortTh label="Role" field="role" {...{ sort, order, onSort }} /><th scope="col">Status</th><SortTh label="Last login" field="lastLoginAt" {...{ sort, order, onSort }} /><th scope="col"><span className="sr">Actions</span></th></tr></thead>
          <tbody>{rows.map((u) => { const me = u.id === ui.id; return (
            <tr key={u.id}><th scope="row">{u.name}{me && <span className="chip plain" style={{ marginLeft: 8 }}>You</span>}</th><td>{u.email}</td><td>{u.role}</td>
              <td><span className={`chip ${u.isActive ? 'ok' : 'late'}`}><span aria-hidden="true">{u.isActive ? '●' : '○'}</span>{u.isActive ? 'Active' : 'Deactivated'}</span>{u.mustChangePassword && <span className="chip warn" style={{ marginLeft: 6 }}>Temp password</span>}</td>
              <td>{when(u.lastLoginAt)}</td>
              <td className="actions"><Button size="sm" aria-label={`Edit ${u.name}`} onClick={() => setDlg({ kind: 'edit', user: u })}>Edit</Button>
                <Button size="sm" aria-label={`Reset password for ${u.name}`} onClick={() => setDlg({ kind: 'reset', user: u })}>Reset password</Button>
                <Button size="sm" variant={u.isActive ? 'danger' : ''} disabled={me} title={me ? 'You cannot deactivate your own account' : undefined} aria-label={`${u.isActive ? 'Deactivate' : 'Reactivate'} ${u.name}`} onClick={() => setDlg({ kind: 'toggle', user: u })}>{u.isActive ? 'Deactivate' : 'Reactivate'}</Button>
                {me && <span className="hint">You cannot deactivate yourself.</span>}</td></tr>) })}</tbody></table></div>
        <Pager total={total} limit={LIMIT} offset={offset} onChange={setOffset} /></>)}</Async>
      <Modal open={dlg?.kind === 'new'} title="Add user" onClose={close}><UserForm onClose={close} /></Modal>
      <Modal open={dlg?.kind === 'edit'} title={`Edit ${dlg?.user?.name}`} onClose={close}>{dlg?.kind === 'edit' && <UserForm user={dlg.user} onClose={close} />}</Modal>
      <Modal open={dlg?.kind === 'reset'} title="Reset password" onClose={close}>{dlg?.kind === 'reset' && <ResetForm user={dlg.user} onClose={close} />}</Modal>
      <ConfirmDialog open={dlg?.kind === 'toggle'} title={dlg?.user?.isActive ? `Deactivate ${dlg?.user?.name}?` : `Reactivate ${dlg?.user?.name}?`}
        body={dlg?.user?.isActive ? 'They are logged out at once and cannot log in until you reactivate them. Their history stays.' : 'They will be able to log in again with their current password.'}
        confirmLabel={dlg?.user?.isActive ? 'Deactivate' : 'Reactivate'} onCancel={close} onConfirm={() => { toggle(); close() }} />
    </>)
}

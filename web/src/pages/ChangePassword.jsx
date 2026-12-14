import { useState } from 'react'
import { useChangePassword, useLogout } from '../api/hooks'
import { useToast } from '../components/Toast'
import { Button, Field } from '../components/ui'
import AuthShell from './AuthShell'
export default function ChangePassword({ forced = false }) {
  const change = useChangePassword(), logout = useLogout(), toast = useToast()
  const [f, setF] = useState({ currentPassword: '', newPassword: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const rules = [['At least 8 characters', f.newPassword.length >= 8], ['Contains a letter', /[A-Za-z]/.test(f.newPassword)], ['Contains a number', /\d/.test(f.newPassword)]]
  const submit = (e) => {
    e.preventDefault()
    const er = {}
    if (!f.currentPassword) er.currentPassword = 'Enter your current password.'
    if (rules.some(([, ok]) => !ok)) er.newPassword = 'Meet all three password rules below.'
    if (f.confirm !== f.newPassword) er.confirm = 'The two passwords do not match.'
    setErrors(er)
    if (Object.keys(er).length) return document.getElementById(Object.keys(er)[0])?.focus()
    change.mutate({ currentPassword: f.currentPassword, newPassword: f.newPassword }, {
      onSuccess: () => { toast('Password changed'); setF({ currentPassword: '', newPassword: '', confirm: '' }) },
      onError: (err) => { const e2 = Object.keys(err.fields || {}).length ? err.fields : { form: err.message }; setErrors(e2); const k = Object.keys(e2).find((x) => x !== 'form'); if (k) document.getElementById(k)?.focus() },
    })
  }
  const form = (
    <form onSubmit={submit} noValidate className="auth-form">
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <Field id="currentPassword" label={forced ? 'Temporary password' : 'Current password'} type="password" autoComplete="current-password" value={f.currentPassword} onChange={on} error={errors.currentPassword} />
      <Field id="newPassword" label="New password" type="password" autoComplete="new-password" value={f.newPassword} onChange={on} error={errors.newPassword} />
      <ul className="rules" aria-label="Password rules">{rules.map(([t, ok]) => <li key={t} className={ok ? 'ok' : ''}><span aria-hidden="true">{ok ? '✓' : '○'}</span> {t}<span className="sr">{ok ? ' (met)' : ' (not met)'}</span></li>)}</ul>
      <Field id="confirm" label="Confirm new password" type="password" autoComplete="new-password" value={f.confirm} onChange={on} error={errors.confirm} />
      <Button variant="primary" type="submit" disabled={change.isPending}>{change.isPending ? 'Saving…' : 'Change password'}</Button>
    </form>)
  if (forced) return (
    <AuthShell title="Choose a new password" subtitle="You are using a temporary password. Set your own to continue.">
      {form}<Button size="sm" onClick={() => logout.mutate()}>Log out instead</Button>
    </AuthShell>)
  return (<><div className="head"><div><h1>Your account</h1><p className="sub">Change your password.</p></div></div><div className="card" style={{ maxWidth: 460 }}>{form}</div></>)
}

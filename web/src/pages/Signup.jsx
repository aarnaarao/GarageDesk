import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useSignup } from '../api/hooks'
import { useToast } from '../components/Toast'
import { Button, Field } from '../components/ui'
import AuthShell from './AuthShell'
export default function Signup() {
  const signup = useSignup(), toast = useToast()
  const [f, setF] = useState({ name: '', email: '', password: '', confirm: '', role: 'Advisor', inviteCode: '' })
  const [show, setShow] = useState(false)
  const [errors, setErrors] = useState({})
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const rules = [['At least 8 characters', f.password.length >= 8], ['Contains a letter', /[A-Za-z]/.test(f.password)], ['Contains a number', /\d/.test(f.password)]]
  const submit = (e) => {
    e.preventDefault()
    const er = {}
    if (!f.name.trim()) er.name = 'Enter your name.'
    if (!/^\S+@\S+\.\S+$/.test(f.email.trim())) er.email = 'Enter a valid email address.'
    if (rules.some(([, ok]) => !ok)) er.password = 'Meet all three password rules below.'
    if (f.confirm !== f.password) er.confirm = 'The two passwords do not match.'
    if (!f.inviteCode.trim()) er.inviteCode = 'Enter the invite code.'
    setErrors(er)
    if (Object.keys(er).length) return document.getElementById(Object.keys(er)[0])?.focus()
    signup.mutate({ name: f.name.trim(), email: f.email.trim(), password: f.password, role: f.role, inviteCode: f.inviteCode.trim() }, {
      onSuccess: (res) => toast(`Welcome, ${res.user.name.split(' ')[0]}`),
      onError: (err) => { const e2 = Object.keys(err.fields || {}).length ? err.fields : { form: err.message }; setErrors(e2); const k = Object.keys(e2).find((x) => x !== 'form'); if (k) document.getElementById(k)?.focus() },
    })
  }
  return (
    <AuthShell title="Create your account" subtitle="Staff accounts need an invite code from your manager.">
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <form onSubmit={submit} noValidate className="auth-form">
        <Field id="name" label="Full name" autoComplete="name" value={f.name} onChange={on} error={errors.name} />
        <Field id="email" label="Email" type="email" autoComplete="email" value={f.email} onChange={on} error={errors.email} />
        <Field id="password" label="Password" type={show ? 'text' : 'password'} autoComplete="new-password" value={f.password} onChange={on} error={errors.password} />
        <ul className="rules" aria-label="Password rules">{rules.map(([t, ok]) => <li key={t} className={ok ? 'ok' : ''}><span aria-hidden="true">{ok ? '✓' : '○'}</span> {t}<span className="sr">{ok ? ' (met)' : ' (not met)'}</span></li>)}</ul>
        <Field id="confirm" label="Confirm password" type={show ? 'text' : 'password'} autoComplete="new-password" value={f.confirm} onChange={on} error={errors.confirm} />
        <Button size="sm" aria-pressed={show} onClick={() => setShow(!show)}>{show ? 'Hide passwords' : 'Show passwords'}</Button>
        <Field as="select" id="role" label="I am a" value={f.role} onChange={on} error={errors.role} hint="Owner accounts are created by the garage, not through signup."><option>Advisor</option><option>Mechanic</option></Field>
        <Field id="inviteCode" label="Invite code" autoComplete="off" value={f.inviteCode} onChange={on} error={errors.inviteCode} />
        <Button variant="primary" type="submit" disabled={signup.isPending}>{signup.isPending ? 'Creating account…' : 'Create account'}</Button>
      </form>
      <p>Already have an account? <Link to="/">Log in</Link></p>
    </AuthShell>)
}

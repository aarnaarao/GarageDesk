import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useLogin } from '../api/hooks'
import { useToast } from '../components/Toast'
import { Button, Field } from '../components/ui'
import AuthShell from './AuthShell'
const DEMO = [['Advisor', 'meera@garage.demo', 'advisor123'], ['Mechanic', 'imran@garage.demo', 'mechanic123'], ['Owner', 'ravi@garage.demo', 'owner123']]
export default function Login() {
  const login = useLogin(), toast = useToast()
  const expired = useQuery({ queryKey: ['sessionExpired'], queryFn: () => false, initialData: false, staleTime: Infinity }).data
  const [f, setF] = useState({ email: '', password: '' })
  const [show, setShow] = useState(false)
  const [errors, setErrors] = useState({})
  const on = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const submit = (e) => {
    e.preventDefault()
    const er = {}
    if (!/^\S+@\S+\.\S+$/.test(f.email.trim())) er.email = 'Enter your email address.'
    if (!f.password) er.password = 'Enter your password.'
    setErrors(er)
    if (Object.keys(er).length) return document.getElementById(Object.keys(er)[0])?.focus()
    login.mutate({ email: f.email.trim(), password: f.password }, {
      onSuccess: (res) => toast(`Welcome back, ${res.user.name.split(' ')[0]}`),
      onError: (err) => setErrors(Object.keys(err.fields || {}).length ? err.fields : { form: err.message }),
    })
  }
  return (
    <AuthShell title="Log in" subtitle="Use your GarageDesk account.">
      {expired && <div className="banner info" role="status">Your session ended. Please log in again.</div>}
      {errors.form && <div className="banner bad" role="alert">{errors.form}</div>}
      <form onSubmit={submit} noValidate className="auth-form">
        <Field id="email" label="Email" type="email" autoComplete="username" value={f.email} onChange={on} error={errors.email} />
        <Field id="password" label="Password" type={show ? 'text' : 'password'} autoComplete="current-password" value={f.password} onChange={on} error={errors.password} />
        <Button size="sm" aria-pressed={show} onClick={() => setShow(!show)}>{show ? 'Hide password' : 'Show password'}</Button>
        <Button variant="primary" type="submit" disabled={login.isPending}>{login.isPending ? 'Logging in…' : 'Log in'}</Button>
      </form>
      <p className="hint">Accounts are created by the garage Owner. Forgot your password? Ask the Owner to reset it.</p>
      <div><p className="eyebrow" style={{ marginBottom: 8 }}>Demo accounts</p>
        <div className="demo">{DEMO.map(([role, email, password]) => <Button key={role} size="sm" onClick={() => { setF({ email, password }); setErrors({}) }}>{role}</Button>)}</div>
        <p className="hint">Fills in the form for the walkthrough. Then press Log in.</p></div>
    </AuthShell>)
}

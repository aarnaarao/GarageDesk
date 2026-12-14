import { Route, Routes } from 'react-router-dom'
import { useMe } from '../api/hooks'
import { UIProvider } from '../state/ui'
import { ErrorState, Skeleton } from './Async'
import App from '../App'
import Login from '../pages/Login'
import ChangePassword from '../pages/ChangePassword'
// Logged out: only the login page exists. Logged in: the app. A temporary password must be changed first.
export default function AuthGate() {
  const me = useMe()
  if (me.isLoading) return <div className="splash"><Skeleton rows={2} height={120} /></div>
  if (me.isError) return <div className="splash"><ErrorState error={me.error} onRetry={() => me.refetch()} /></div>
  if (!me.data) return <Routes><Route path="*" element={<Login />} /></Routes>
  if (me.data.mustChangePassword) return <ChangePassword forced />
  return <UIProvider><App /></UIProvider>
}

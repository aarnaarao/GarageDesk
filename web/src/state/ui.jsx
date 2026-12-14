import { createContext, useContext } from 'react'
import { useMe } from '../api/hooks'
const C = createContext(null)
// Who you are and what you may do come from the server (GET /api/auth/me). The UI only mirrors it: the server checks every request again.
export function UIProvider({ children }) {
  const me = useMe().data
  const perms = new Set(me.permissions)
  const can = (code) => perms.has(code)
  return <C.Provider value={{ ui: { role: me.role, mechanicId: me.mechanicId, name: me.name, email: me.email, id: me.id }, can }}>{children}</C.Provider>
}
export const useUI = () => useContext(C)

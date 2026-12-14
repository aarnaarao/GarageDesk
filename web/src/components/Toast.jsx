import { createContext, useCallback, useContext, useState } from 'react'
const T = createContext(() => {})
export const useToast = () => useContext(T)
export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const dismiss = useCallback((id) => setItems((s) => s.filter((x) => x.id !== id)), [])
  const push = useCallback((msg, action) => {
    const id = crypto.randomUUID()
    setItems((s) => [...s, { id, msg, action }])
    setTimeout(() => dismiss(id), action ? 6000 : 3200)
  }, [dismiss])
  return (
    <T.Provider value={push}>{children}
      <div className="toasts" role="status" aria-live="polite">{items.map((t) => (
        <div key={t.id} className="toast">{t.msg}{t.action && <button type="button" onClick={() => { t.action.run(); dismiss(t.id) }}>{t.action.label}</button>}</div>))}</div>
    </T.Provider>)
}

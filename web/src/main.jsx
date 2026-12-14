import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import AuthGate from './components/AuthGate'
import { ToastProvider } from './components/Toast'
import { token } from './api/client'
import './styles/tokens.css'
import './styles/app.css'
// A 401 while logged in means the session ended (the token expired, or the account was switched off): go back to the login page,
// and remember where the person was so logging in puts them back there.
const expire = (e) => {
  if (e?.status === 401 && client.getQueryData(['me'])) {
    try { sessionStorage.setItem('garagedesk.returnTo', location.pathname + location.search) } catch { /* ignore */ }
    token.set(null)
    client.setQueryData(['sessionExpired'], true)
    client.setQueryData(['me'], null)
  }
}
const client = new QueryClient({
  queryCache: new QueryCache({ onError: expire }), mutationCache: new MutationCache({ onError: expire }),
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
})
createRoot(document.getElementById('root')).render(
  <QueryClientProvider client={client}><BrowserRouter><ToastProvider><AuthGate /></ToastProvider></BrowserRouter></QueryClientProvider>)

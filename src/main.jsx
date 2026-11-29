import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { StoreProvider } from './state/store'
import App from './App'
import { ToastProvider } from './components/Toast'
import './styles/tokens.css'
import './styles/app.css'
createRoot(document.getElementById('root')).render(
  <StoreProvider><BrowserRouter><ToastProvider><App /></ToastProvider></BrowserRouter></StoreProvider>)

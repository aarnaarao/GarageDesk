import { createContext, useContext, useReducer } from 'react'
import { reducer } from './reducer'
import { makeSeed } from '../data/seed'
const Ctx = createContext(null)
export function StoreProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, undefined, () => ({ ...makeSeed(), role: 'Advisor', mechanicId: 'm1' }))
  return <Ctx.Provider value={{ state, dispatch }}>{children}</Ctx.Provider>
}
export const useStore = () => useContext(Ctx)

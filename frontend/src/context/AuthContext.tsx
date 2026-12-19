import { createContext, useContext, useMemo, useState, type PropsWithChildren } from 'react'
import { useMutation } from '@apollo/client'
import { LOGIN, LOGOUT, REGISTER } from '../graphql/operations'

type User = { id: string; email: string; isEmailVerified: boolean }
type AuthPayload = { accessToken: string; refreshToken: string; user: User }
type AuthContextValue = { user: User | null; signIn: (email: string, password: string) => Promise<void>; signUp: (name: string, email: string, password: string) => Promise<void>; signOut: () => Promise<void> }
const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: PropsWithChildren) {
  const [user, setUser] = useState<User | null>(() => {
    const stored = localStorage.getItem('financeai.user')
    return stored ? JSON.parse(stored) as User : null
  })
  const [login] = useMutation<{ login: AuthPayload }>(LOGIN)
  const [register] = useMutation<{ register: AuthPayload }>(REGISTER)
  const [logout] = useMutation(LOGOUT)

  const accept = (payload: AuthPayload) => {
    localStorage.setItem('financeai.access', payload.accessToken)
    localStorage.setItem('financeai.refresh', payload.refreshToken)
    localStorage.setItem('financeai.user', JSON.stringify(payload.user))
    setUser(payload.user)
  }
  const value = useMemo<AuthContextValue>(() => ({
    user,
    async signIn(email, password) {
      const { data } = await login({ variables: { email, password } })
      if (data) accept(data.login)
    },
    async signUp(name, email, password) {
      const { data } = await register({ variables: { email, password, fullName: name } })
      if (data) accept(data.register)
    },
    async signOut() {
      const refreshToken = localStorage.getItem('financeai.refresh')
      try { if (refreshToken) await logout({ variables: { refreshToken } }) } finally {
        localStorage.removeItem('financeai.access')
        localStorage.removeItem('financeai.refresh')
        localStorage.removeItem('financeai.user')
        setUser(null)
      }
    },
  }), [user, login, register, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}

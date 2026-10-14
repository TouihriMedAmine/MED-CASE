import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { api, clearSession, getToken, loadUser, saveSession } from './api.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(loadUser)
  const [ready, setReady] = useState(!getToken())

  useEffect(() => {
    if (!getToken()) return
    api('/auth/me/')
      .then((me) => {
        localStorage.setItem('medcase_user', JSON.stringify(me))
        setUser(me)
      })
      .catch(() => {
        clearSession()
        setUser(null)
      })
      .finally(() => setReady(true))
  }, [])

  const value = useMemo(() => ({
    user,
    ready,
    async login(login, password) {
      const data = await api('/auth/login/', { method: 'POST', body: { login, password } })
      saveSession(data)
      setUser(data.user)
      return data.user
    },
    async register(payload) {
      const data = await api('/auth/register/', { method: 'POST', body: payload })
      saveSession(data)
      setUser(data.user)
      return data.user
    },
    logout() {
      clearSession()
      setUser(null)
    },
    async updateProfile(payload) {
      const me = await api('/auth/me/', { method: 'PATCH', body: payload })
      localStorage.setItem('medcase_user', JSON.stringify(me))
      setUser(me)
      return me
    },
  }), [user, ready])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}

export function isStaff(user) {
  return user && (user.role === 'trainer' || user.role === 'admin')
}

export function homeFor(user) {
  return isStaff(user) ? '/users' : '/dashboard'
}

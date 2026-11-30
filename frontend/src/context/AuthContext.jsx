import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { authApi, getStoredToken, setStoredToken } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(Boolean(getStoredToken()))

  const refreshUser = useCallback(async () => {
    const token = getStoredToken()
    if (!token) {
      setUser(null)
      setStats(null)
      setLoading(false)
      return null
    }
    try {
      const res = await authApi.me()
      setUser(res.user)
      setStats(res.stats || null)
      return res.user
    } catch {
      setStoredToken(null)
      setUser(null)
      setStats(null)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  const login = async (email, password) => {
    const res = await authApi.login({ email, password })
    setStoredToken(res.token)
    setUser(res.user)
    return res.user
  }

  const register = async (payload) => {
    const res = await authApi.register(payload)
    setStoredToken(res.token)
    setUser(res.user)
    return res.user
  }

  const logout = async () => {
    try {
      await authApi.logout()
    } catch {
      // Ignore network errors on stateless JWT sign-out
    }
    setStoredToken(null)
    setUser(null)
    setStats(null)
  }

  const updateUser = (updatedUser) => {
    setUser(updatedUser)
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        stats,
        loading,
        isAuthenticated: Boolean(user),
        isAdmin: user?.role === 'admin',
        login,
        register,
        logout,
        refreshUser,
        updateUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return ctx
}

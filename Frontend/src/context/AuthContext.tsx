import { createContext, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { getCurrentUserFromBackend, loginWithBackend, logoutFromBackend, registerWithBackend } from '../api/auth'
import { ApiError } from '../api/client'
import { upsertStudentProgress } from '../config/studentProgress'
import {
  clearAuthSession,
  loadAuthSession,
  loadCurrentUser,
  saveAuthSession,
  saveCurrentUser,
} from '../lib/authStorage'
import type { LoginFormData, RegisterFormData, User } from '../types/auth'

interface AuthContextType {
  user: User | null
  isReady: boolean
  login: (data: LoginFormData) => Promise<void>
  register: (data: RegisterFormData) => Promise<void>
  logout: () => void
  error: string | null
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => loadCurrentUser())
  const [error, setError] = useState<string | null>(null)
  const [isReady, setIsReady] = useState(false)

  useEffect(() => {
    const session = loadAuthSession()
    if (!session?.accessToken) {
      setIsReady(true)
      return
    }

    getCurrentUserFromBackend()
      .then((nextUser) => {
        setUser(nextUser)
        saveCurrentUser(nextUser)
      })
      .catch(() => {
        clearAuthSession()
        setUser(null)
      })
      .finally(() => {
        setIsReady(true)
      })
  }, [])

  useEffect(() => {
    if (isReady) {
      saveCurrentUser(user)
    }
  }, [isReady, user])

  const login = async (data: LoginFormData) => {
    setError(null)
    const normalizedData = {
      email: data.email.trim(),
      password: data.password,
    }

    try {
      const session = await loginWithBackend(normalizedData)
      saveAuthSession(session)
      if (session.user.role === 'alumno') {
        upsertStudentProgress({
          id: session.user.id,
          name: session.user.name,
          email: session.user.email,
        })
      }
      setUser(session.user)
    } catch (error) {
      setError(error instanceof ApiError ? error.detail : 'No se pudo iniciar sesión.')
    }
  }

  const register = async (data: RegisterFormData) => {
    setError(null)
    const normalizedData = {
      ...data,
      name: data.name.trim(),
      email: data.email.trim(),
    }

    if (normalizedData.name.length === 0) {
      setError('Debes ingresar tu nombre.')
      return
    }
    if (normalizedData.password !== normalizedData.confirmPassword) {
      setError('Las contraseñas no coinciden.')
      return
    }
    if (normalizedData.password.length < 8) {
      setError('La contraseña debe tener al menos 8 caracteres.')
      return
    }
    if (normalizedData.courses.length === 0) {
      setError('Debes seleccionar al menos un curso.')
      return
    }

    try {
      const session = await registerWithBackend(normalizedData)
      saveAuthSession(session)
      if (session.user.role === 'alumno') {
        upsertStudentProgress({
          id: session.user.id,
          name: session.user.name,
          email: session.user.email,
        })
      }
      setUser(session.user)
    } catch (error) {
      setError(
        error instanceof ApiError
          ? error.detail
          : 'No se pudo completar el registro. Verifica los datos e intenta nuevamente.'
      )
    }
  }

  const logout = () => {
    setError(null)
    void logoutFromBackend().catch(() => undefined)
    clearAuthSession()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, isReady, login, register, logout, error }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}

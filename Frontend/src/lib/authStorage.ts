import type { User } from '../types/auth'

export interface AuthSessionStorage {
  accessToken: string
  user: User
}

const authSessionStorageKey = 'edhack_auth_session_v1'

export function saveAuthSession(session: AuthSessionStorage | null) {
  if (!session) {
    localStorage.removeItem(authSessionStorageKey)
    return
  }
  localStorage.setItem(authSessionStorageKey, JSON.stringify(session))
}

export function loadAuthSession(): AuthSessionStorage | null {
  const saved = localStorage.getItem(authSessionStorageKey)
  if (!saved) return null

  try {
    return JSON.parse(saved) as AuthSessionStorage
  } catch {
    return null
  }
}

export function clearAuthSession() {
  localStorage.removeItem(authSessionStorageKey)
}

export function loadCurrentUser(): User | null {
  return loadAuthSession()?.user ?? null
}

export function saveCurrentUser(user: User | null) {
  const session = loadAuthSession()
  if (!session) return

  if (!user) {
    clearAuthSession()
    return
  }

  saveAuthSession({
    ...session,
    user,
  })
}

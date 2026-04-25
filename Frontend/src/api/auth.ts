import { apiRequest } from './client'
import type { LoginFormData, RegisterFormData, User } from '../types/auth'

interface AuthUserApiResponse {
  id: string
  student_id: string | null
  name: string
  email: string
  role: 'alumno' | 'docente'
  courses: string[]
  created_at: string
  updated_at: string
}

interface AuthTokenApiResponse {
  access_token: string
  token_type: string
  user: AuthUserApiResponse
}

function toFrontendUser(user: AuthUserApiResponse): User {
  return {
    id: user.student_id ?? user.id,
    authUserId: user.id,
    studentId: user.student_id,
    name: user.name,
    email: user.email,
    role: user.role,
    courses: user.courses,
  }
}

export async function registerWithBackend(data: RegisterFormData) {
  const response = await apiRequest<AuthTokenApiResponse>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({
      name: data.name,
      email: data.email,
      password: data.password,
      role: data.role,
      courses: data.courses,
    }),
  })

  return {
    accessToken: response.access_token,
    user: toFrontendUser(response.user),
  }
}

export async function loginWithBackend(data: LoginFormData) {
  const response = await apiRequest<AuthTokenApiResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify(data),
  })

  return {
    accessToken: response.access_token,
    user: toFrontendUser(response.user),
  }
}

export async function getCurrentUserFromBackend() {
  const response = await apiRequest<AuthUserApiResponse>('/auth/me')
  return toFrontendUser(response)
}

export async function logoutFromBackend() {
  return apiRequest<{ detail: string }>('/auth/logout', {
    method: 'POST',
  })
}

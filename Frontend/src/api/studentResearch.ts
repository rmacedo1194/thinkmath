import { apiRequest } from './client'

export interface StudentApiResponse {
  id: string
  name: string
  grade: string | null
  section: string | null
  created_at: string
  updated_at: string
}

export interface CreateStudentPayload {
  name: string
  grade?: string | null
  section?: string | null
}

export interface SurveyApiResponse {
  id: string
  student_id: string
  favorite_subjects: string[] | null
  interests: string[] | null
  skills: string[] | null
  preferred_project_type: string | null
  preferred_methodology: string | null
  available_time: string | null
  difficulty_preference: string | null
  additional_notes: string | null
  created_at: string
  updated_at: string
}

export interface CreateSurveyPayload {
  student_id: string
  favorite_subjects: string[]
  interests: string[]
  skills: string[]
  preferred_project_type: string
  preferred_methodology: string
  available_time: string
  difficulty_preference: string
  additional_notes?: string | null
}

export interface MessageApiResponse {
  id: string
  conversation_id: string
  role: string
  content: string
  created_at: string
}

export interface ChatApiResponse {
  conversation_id: string
  reply: string
  assistant_message: MessageApiResponse
}

export interface ConversationApiResponse {
  id: string
  student_id: string
  status: string
  current_stage: string
  created_at: string
  updated_at: string
  messages: MessageApiResponse[]
}

export interface ProposalApiResponse {
  id: string
  student_id: string
  conversation_id: string
  title: string
  problem_statement: string
  research_question: string
  general_objective: string
  specific_objectives: string[] | null
  methodology: string
  expected_result: string
  created_at: string
  updated_at: string
}

export async function createStudent(payload: CreateStudentPayload) {
  return apiRequest<StudentApiResponse>('/students', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function listStudents() {
  return apiRequest<StudentApiResponse[]>('/students')
}

export async function getStudent(studentId: string) {
  return apiRequest<StudentApiResponse>(`/students/${studentId}`)
}

export async function createSurvey(payload: CreateSurveyPayload) {
  return apiRequest<SurveyApiResponse>('/surveys', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function getLatestSurvey(studentId: string) {
  return apiRequest<SurveyApiResponse>(`/surveys/student/${studentId}/latest`)
}

export async function requestInitialSuggestions(studentId: string, surveyId?: string) {
  return apiRequest<ChatApiResponse>('/chat/suggestions', {
    method: 'POST',
    body: JSON.stringify({
      student_id: studentId,
      survey_id: surveyId ?? null,
    }),
  })
}

export async function sendChatMessage(studentId: string, conversationId: string, message: string) {
  return apiRequest<ChatApiResponse>('/chat', {
    method: 'POST',
    body: JSON.stringify({
      student_id: studentId,
      conversation_id: conversationId,
      message,
    }),
  })
}

export async function getConversation(conversationId: string) {
  return apiRequest<ConversationApiResponse>(`/conversations/${conversationId}`)
}

export async function finalizeProposal(studentId: string, conversationId: string) {
  return apiRequest<ProposalApiResponse>('/proposals/finalize', {
    method: 'POST',
    body: JSON.stringify({
      student_id: studentId,
      conversation_id: conversationId,
    }),
  })
}

export async function getProposal(proposalId: string) {
  return apiRequest<ProposalApiResponse>(`/proposals/${proposalId}`)
}

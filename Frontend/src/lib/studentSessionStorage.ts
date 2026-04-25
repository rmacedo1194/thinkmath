import type { ProposalApiResponse } from '../api/studentResearch'

export interface StudentResearchSession {
  surveyId: string | null
  conversationId: string | null
  proposal: ProposalApiResponse | null
}

const storageKey = (studentId: string) => `edhack_student_research_session_${studentId}`

export function loadStudentResearchSession(studentId: string): StudentResearchSession {
  const saved = localStorage.getItem(storageKey(studentId))
  if (!saved) {
    return {
      surveyId: null,
      conversationId: null,
      proposal: null,
    }
  }

  try {
    const parsed = JSON.parse(saved) as Partial<StudentResearchSession>
    return {
      surveyId: parsed.surveyId ?? null,
      conversationId: parsed.conversationId ?? null,
      proposal: parsed.proposal ?? null,
    }
  } catch {
    return {
      surveyId: null,
      conversationId: null,
      proposal: null,
    }
  }
}

export function saveStudentResearchSession(studentId: string, session: StudentResearchSession) {
  localStorage.setItem(storageKey(studentId), JSON.stringify(session))
}

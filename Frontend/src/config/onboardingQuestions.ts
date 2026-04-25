import type { OnboardingQuestion } from '../types/student'

export const ONBOARDING_INTERESTS_ID = 'main_interests'

export const ONBOARDING_QUESTIONS: OnboardingQuestion[] = [
  {
    id: ONBOARDING_INTERESTS_ID,
    question: 'Escribe 3 intereses que te apasionen',
    placeholder: 'Ejemplo: Fútbol, pintura en óleo, inversiones.',
    type: 'textarea',
  },
]

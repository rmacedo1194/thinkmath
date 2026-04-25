import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import type { CreateSurveyPayload, ProposalApiResponse } from '../api/studentResearch'
import { createSurvey } from '../api/studentResearch'
import ChatView from '../components/student/ChatView'
import { ONBOARDING_INTERESTS_ID } from '../config/onboardingQuestions'
import MilestoneCard from '../components/student/MilestoneCard'
import OnboardingForm from '../components/student/OnboardingForm'
import { MILESTONES } from '../config/milestones'
import { markStudentMilestoneCompleted, upsertStudentProgress } from '../config/studentProgress'
import { useAuth } from '../context/AuthContext'
import {
  loadStudentResearchSession,
  saveStudentResearchSession,
  type StudentResearchSession,
} from '../lib/studentSessionStorage'
import { AVAILABLE_COURSES } from '../types/auth'
import type { InterestAnswers } from '../types/student'
import coachThinkIb from '../assets/coach-think-ib-roshi.png'

const onboardingStorageKey = (userId: string) => `edhack_onboarding_${userId}`

const courseLabel = (id: string) =>
  AVAILABLE_COURSES.find((course) => course.id === id)?.label ?? id

const splitAnswer = (value: string | undefined) =>
  (value ?? '')
    .split(/\n|,/)
    .map((item) => item.trim())
    .filter(Boolean)

const hasValidOnboardingAnswers = (answers: InterestAnswers | null): answers is InterestAnswers =>
  Boolean(answers?.[ONBOARDING_INTERESTS_ID]?.trim())

function buildSurveyPayload(
  studentId: string,
  courseName: string,
  answers: InterestAnswers
): CreateSurveyPayload {
  const mainInterestsText = answers[ONBOARDING_INTERESTS_ID] ?? ''
  const mainInterests = splitAnswer(mainInterestsText)

  return {
    student_id: studentId,
    favorite_subjects: [courseName],
    interests: mainInterests,
    skills: ['Intereses iniciales declarados por el estudiante'],
    preferred_project_type: 'Proyecto aplicado',
    preferred_methodology: 'Exploratoria guiada',
    available_time: 'Por definir con el estudiante',
    difficulty_preference: 'Intermedia',
    additional_notes: `Intereses declarados por el estudiante: ${mainInterestsText}`,
  }
}

function ProposalSummary({ proposal }: { proposal: ProposalApiResponse }) {
  return (
    <section className="mb-6 rounded-2xl border border-emerald-100 bg-emerald-50 p-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-emerald-600">
            Propuesta generada
          </p>
          <h2 className="mt-2 text-lg font-semibold text-emerald-950">{proposal.title}</h2>
          <p className="mt-2 text-sm text-emerald-900">{proposal.research_question}</p>
        </div>
        <span className="w-fit rounded-full bg-white px-3 py-1 text-xs font-semibold text-emerald-700">
          {new Date(proposal.updated_at).toLocaleDateString()}
        </span>
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-2">
        <div className="rounded-xl bg-white/80 p-4">
          <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">Objetivo general</p>
          <p className="mt-2 text-sm text-gray-700">{proposal.general_objective}</p>
        </div>
        <div className="rounded-xl bg-white/80 p-4">
          <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">Metodologia</p>
          <p className="mt-2 text-sm text-gray-700">{proposal.methodology}</p>
        </div>
      </div>
    </section>
  )
}

export default function StudentDashboardPage() {
  const { user, logout } = useAuth()

  const [interests, setInterests] = useState<InterestAnswers | null>(null)
  const [researchSession, setResearchSession] = useState<StudentResearchSession | null>(null)
  const [chatOpen, setChatOpen] = useState(false)
  const [justOnboarded, setJustOnboarded] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const [dashboardError, setDashboardError] = useState<string | null>(null)

  useEffect(() => {
    if (!user) return
    const currentUser = user
    let active = true

    async function initializeDashboard() {
      setLoaded(false)
      setDashboardError(null)

      upsertStudentProgress({
        id: currentUser.id,
        name: currentUser.name,
        email: currentUser.email,
      })

      const saved = localStorage.getItem(onboardingStorageKey(currentUser.id))
      let parsedInterests: InterestAnswers | null = null

      if (saved) {
        try {
          const parsed = JSON.parse(saved) as InterestAnswers
          parsedInterests = hasValidOnboardingAnswers(parsed) ? parsed : null
        } catch {
          parsedInterests = null
        }
      }

      let session = loadStudentResearchSession(currentUser.id)

      if (parsedInterests && !session.surveyId) {
        try {
          const repairedSurvey = await createSurvey(
            buildSurveyPayload(
              currentUser.id,
              currentUser.courses.map(courseLabel).join(', ') || 'Matemática',
              parsedInterests
            )
          )
          session = {
            ...session,
            surveyId: repairedSurvey.id,
          }
          saveStudentResearchSession(currentUser.id, session)
        } catch {
          if (active) {
            setDashboardError('No se pudo recrear la encuesta inicial en el backend.')
          }
        }
      }

      if (!active) return

      setInterests(parsedInterests)
      setResearchSession(session)
      setLoaded(true)
    }

    void initializeDashboard()

    return () => {
      active = false
    }
  }, [user])

  if (!user || !loaded) return null

  const saveResearchSession = (nextSession: StudentResearchSession) => {
    setResearchSession(nextSession)
    saveStudentResearchSession(user.id, nextSession)
  }

  const courseName = user.courses.map(courseLabel).join(', ') || 'Matemática'

  if (!interests) {
    const handleOnboardingComplete = async (answers: InterestAnswers) => {
      const survey = await createSurvey(buildSurveyPayload(user.id, courseName, answers))
      const nextSession: StudentResearchSession = {
        surveyId: survey.id,
        conversationId: null,
        proposal: null,
      }

      localStorage.setItem(onboardingStorageKey(user.id), JSON.stringify(answers))
      saveResearchSession(nextSession)
      markStudentMilestoneCompleted(user.id, 'interest-exploration')
      setInterests(answers)
      setJustOnboarded(true)
      setChatOpen(true)
    }

    return <OnboardingForm studentName={user.name} onComplete={handleOnboardingComplete} />
  }

  const studentMilestones = MILESTONES.map((milestone) => ({
    ...milestone,
    status: milestone.order === 1 ? ('completed' as const) : milestone.status,
  }))
  const completedCount = studentMilestones.filter((milestone) => milestone.status === 'completed').length
  const progressPct = Math.round((completedCount / MILESTONES.length) * 100)

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="sticky top-0 z-20 border-b border-gray-100 bg-white">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-indigo-100 text-sm font-semibold text-indigo-600 select-none">
              {user.name[0].toUpperCase()}
            </div>
            <div>
              <p className="text-sm font-medium leading-none text-gray-800">{user.name}</p>
              <p className="mt-0.5 text-xs text-gray-400">{courseName}</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={logout}
              className="rounded-lg px-3 py-1.5 text-xs text-gray-400 transition-colors hover:bg-red-50 hover:text-red-500"
            >
              Salir
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 py-8">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold text-gray-800">
            {justOnboarded ? `¡Bienvenido, ${user.name.split(' ')[0]}!` : `Hola, ${user.name.split(' ')[0]}`}
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            {justOnboarded
              ? 'Tu asistente ya esta listo para ayudarte a elegir y desarrollar tu tema.'
              : `Aqui puedes ver tu avance en el curso de ${courseName}.`}
          </p>
          <Link
            to="/documents"
            className="mt-4 inline-flex rounded-lg bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-600 transition-colors hover:bg-indigo-100"
          >
            Ir a documentos
          </Link>
          <Link
            to="/feedback"
            className="ml-2 mt-4 inline-flex rounded-lg bg-white px-3 py-2 text-xs font-semibold text-gray-600 ring-1 ring-gray-200 transition-colors hover:bg-gray-50"
          >
            Ver feedback
          </Link>
        </div>

        {dashboardError && (
          <div className="mb-6 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {dashboardError}
          </div>
        )}

        {researchSession?.proposal && <ProposalSummary proposal={researchSession.proposal} />}

        <div className="mb-6 rounded-2xl border border-gray-100 bg-white p-5">
          <div className="mb-3 flex items-center justify-between">
            <p className="text-sm font-semibold text-gray-700">Progreso general</p>
            <p className="text-sm font-semibold text-indigo-600">{progressPct}%</p>
          </div>
          <div className="h-2 w-full rounded-full bg-gray-100">
            <div
              className="h-2 rounded-full bg-indigo-500 transition-all duration-500"
              style={{ width: `${progressPct}%` }}
            />
          </div>
          <p className="mt-2 text-xs text-gray-400">
            {completedCount} de {MILESTONES.length} {MILESTONES.length === 1 ? 'hito completado' : 'hitos completados'}
          </p>
        </div>

        <div>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-widest text-gray-500">Hitos</h2>
          <div className="space-y-3">
            {studentMilestones.map((milestone) => (
              <MilestoneCard
                key={milestone.id}
                milestone={milestone}
                onOpenChat={() => setChatOpen(true)}
              />
            ))}
          </div>
        </div>
      </main>

      {!chatOpen && (
        <button
          type="button"
          onClick={() => setChatOpen(true)}
          aria-label="Abrir Coach Think IB"
          className="group fixed bottom-5 right-4 z-50 flex max-w-[calc(100vw-2rem)] items-center gap-3 rounded-full border border-white/80 bg-white py-2 pl-2 pr-4 text-left shadow-xl ring-1 ring-indigo-100 transition-all duration-150 hover:-translate-y-0.5 hover:shadow-2xl active:scale-95 active:translate-y-0 sm:bottom-6 sm:right-6"
        >
          <span className="flex h-14 w-14 flex-shrink-0 items-start justify-center overflow-hidden rounded-full bg-indigo-50 ring-2 ring-indigo-100">
            <img src={coachThinkIb} alt="" className="h-full w-full object-cover" />
          </span>
          <span className="flex min-w-0 flex-col">
            <span className="text-sm font-semibold leading-tight text-gray-900">Coach Think IB</span>
            <span className="text-xs font-medium leading-tight text-indigo-600">Abre tu guia</span>
          </span>
        </button>
      )}

      {chatOpen && (
        <>
          <div className="fixed inset-0 z-30 bg-black/30 sm:hidden" onClick={() => setChatOpen(false)} />

          <div className="fixed inset-y-0 right-0 z-40 flex w-full flex-col shadow-2xl sm:w-[420px]">
            <ChatView
              studentId={user.id}
              studentName={user.name}
              courseName={courseName}
              interests={interests}
              surveyId={researchSession?.surveyId ?? null}
              initialConversationId={researchSession?.conversationId ?? null}
              initialProposal={researchSession?.proposal ?? null}
              onSessionChange={(nextSession) => {
                saveResearchSession(nextSession)
                setDashboardError(null)
              }}
              onError={setDashboardError}
              onClose={() => setChatOpen(false)}
            />
          </div>
        </>
      )}
    </div>
  )
}

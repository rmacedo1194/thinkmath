import { useEffect, useRef, useState } from 'react'
import {
  finalizeProposal,
  getConversation,
  requestInitialSuggestions,
  sendChatMessage,
  type MessageApiResponse,
  type ProposalApiResponse,
} from '../../api/studentResearch'
import type { ChatMessage, InterestAnswers } from '../../types/student'
import type { StudentResearchSession } from '../../lib/studentSessionStorage'

interface Props {
  studentId: string
  studentName: string
  courseName: string
  interests: InterestAnswers
  surveyId: string | null
  initialConversationId: string | null
  initialProposal: ProposalApiResponse | null
  onSessionChange: (session: StudentResearchSession) => void
  onError: (message: string | null) => void
  onClose: () => void
}

const toChatMessage = (message: MessageApiResponse): ChatMessage => ({
  id: message.id,
  role: message.role === 'user' ? 'user' : 'assistant',
  content: message.content,
  timestamp: new Date(message.created_at),
})

function ProposalCard({ proposal }: { proposal: ProposalApiResponse }) {
  return (
    <div className="rounded-2xl border border-emerald-100 bg-emerald-50 p-4">
      <p className="text-xs font-semibold uppercase tracking-widest text-emerald-600">Propuesta final</p>
      <h3 className="mt-2 text-sm font-semibold text-emerald-950">{proposal.title}</h3>

      <div className="mt-3 space-y-3 text-sm text-gray-700">
        <div>
          <p className="font-semibold text-emerald-800">Pregunta de investigacion</p>
          <p className="mt-1">{proposal.research_question}</p>
        </div>
        <div>
          <p className="font-semibold text-emerald-800">Objetivo general</p>
          <p className="mt-1">{proposal.general_objective}</p>
        </div>
        <div>
          <p className="font-semibold text-emerald-800">Metodologia</p>
          <p className="mt-1">{proposal.methodology}</p>
        </div>
        <div>
          <p className="font-semibold text-emerald-800">Resultado esperado</p>
          <p className="mt-1">{proposal.expected_result}</p>
        </div>
      </div>
    </div>
  )
}

export default function ChatView({
  studentId,
  studentName,
  courseName,
  interests,
  surveyId,
  initialConversationId,
  initialProposal,
  onSessionChange,
  onError,
  onClose,
}: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [conversationId, setConversationId] = useState<string | null>(initialConversationId)
  const [proposal, setProposal] = useState<ProposalApiResponse | null>(initialProposal)
  const [input, setInput] = useState('')
  const [loadingInitial, setLoadingInitial] = useState(true)
  const [sending, setSending] = useState(false)
  const [finalizing, setFinalizing] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const sessionChangeRef = useRef(onSessionChange)
  const errorRef = useRef(onError)

  useEffect(() => {
    sessionChangeRef.current = onSessionChange
  }, [onSessionChange])

  useEffect(() => {
    errorRef.current = onError
  }, [onError])

  useEffect(() => {
    setProposal(initialProposal)
  }, [initialProposal])

  useEffect(() => {
    let active = true

    async function bootstrapChat() {
      setLoadingInitial(true)
      errorRef.current(null)

      try {
        if (initialConversationId) {
          const conversation = await getConversation(initialConversationId)
          if (!active) return

          setConversationId(conversation.id)
          setMessages(conversation.messages.map(toChatMessage))
          sessionChangeRef.current({
            surveyId,
            conversationId: conversation.id,
            proposal: initialProposal,
          })
          return
        }

        if (!surveyId) {
          if (!active) return
          setMessages([
            {
              id: 'survey-missing',
              role: 'assistant',
              content: 'Necesito tu formulario inicial antes de empezar la conversacion.',
              timestamp: new Date(),
            },
          ])
          errorRef.current('No se encontro una encuesta activa para este alumno.')
          return
        }

        const suggestion = await requestInitialSuggestions(studentId, surveyId)
        if (!active) return

        setConversationId(suggestion.conversation_id)
        setMessages([toChatMessage(suggestion.assistant_message)])
        sessionChangeRef.current({
          surveyId,
          conversationId: suggestion.conversation_id,
          proposal: null,
        })
      } catch {
        if (!active) return
        setMessages([
          {
            id: 'init-error',
            role: 'assistant',
            content: 'No pude conectar con el backend para iniciar la conversacion. Intenta nuevamente en unos segundos.',
            timestamp: new Date(),
          },
        ])
        errorRef.current('No se pudo iniciar la conversacion con el backend.')
      } finally {
        if (!active) return
        setLoadingInitial(false)
        setTimeout(() => textareaRef.current?.focus(), 50)
      }
    }

    bootstrapChat()

    return () => {
      active = false
    }
  }, [initialConversationId, studentId, surveyId])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [finalizing, loadingInitial, messages, proposal, sending])

  const sendMessageToBackend = async () => {
    const text = input.trim()
    if (!text || sending || loadingInitial || !conversationId) return

    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: text,
      timestamp: new Date(),
    }
    const nextMessages = [...messages, userMessage]

    setMessages(nextMessages)
    setInput('')
    setSending(true)
    errorRef.current(null)

    try {
      const response = await sendChatMessage(studentId, conversationId, text)
      const assistantMessage = toChatMessage(response.assistant_message)
      setMessages((current) => [...current, assistantMessage])
      sessionChangeRef.current({
        surveyId,
        conversationId: response.conversation_id,
        proposal,
      })
    } catch {
      const errorMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: 'No pude enviar tu mensaje al backend. Revisa la conexion e intenta otra vez.',
        timestamp: new Date(),
      }
      setMessages((current) => [...current, errorMessage])
      errorRef.current('No se pudo enviar el mensaje al backend.')
    } finally {
      setSending(false)
      setTimeout(() => textareaRef.current?.focus(), 50)
    }
  }

  const generateProposal = async () => {
    if (!conversationId || finalizing || loadingInitial) return

    setFinalizing(true)
    errorRef.current(null)

    try {
      const nextProposal = await finalizeProposal(studentId, conversationId)
      setProposal(nextProposal)
      sessionChangeRef.current({
        surveyId,
        conversationId,
        proposal: nextProposal,
      })
    } catch {
      errorRef.current('No se pudo generar la propuesta final desde el backend.')
    } finally {
      setFinalizing(false)
    }
  }

  const handleKeyDown = (event: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      void sendMessageToBackend()
    }
  }

  const handleInput = (event: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(event.target.value)
    event.target.style.height = 'auto'
    event.target.style.height = `${Math.min(event.target.scrollHeight, 140)}px`
  }

  const formatContent = (text: string) =>
    text.split(/(\*\*[^*]+\*\*)/).map((part, index) =>
      part.startsWith('**') && part.endsWith('**') ? (
        <strong key={index}>{part.slice(2, -2)}</strong>
      ) : (
        <span key={index}>{part}</span>
      )
    )

  const isBusy = loadingInitial || sending

  return (
    <div className="flex h-full flex-col bg-gray-50">
      <header className="flex flex-shrink-0 items-center justify-between border-b border-gray-100 bg-white px-4 py-3">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-indigo-500 text-xs font-bold text-white">
            IA
          </div>
          <div>
            <p className="text-sm font-medium text-gray-800">Coach Think IB</p>
            <p className="text-xs text-gray-400">{studentName} · {courseName}</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={generateProposal}
            disabled={!conversationId || messages.length === 0 || finalizing || loadingInitial}
            className={`rounded-lg px-3 py-2 text-xs font-semibold transition-colors ${
              !conversationId || messages.length === 0 || finalizing || loadingInitial
                ? 'cursor-not-allowed bg-gray-100 text-gray-300'
                : 'bg-emerald-600 text-white hover:bg-emerald-700'
            }`}
          >
            {finalizing ? 'Generando...' : proposal ? 'Regenerar propuesta' : 'Generar propuesta'}
          </button>
          <button
            onClick={onClose}
            aria-label="Cerrar chat"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-gray-400 transition-colors hover:bg-gray-100 hover:text-gray-700"
          >
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </header>

      <div className="flex-shrink-0 border-b border-indigo-100 bg-indigo-50 px-4 py-2">
        <p className="text-center text-xs text-indigo-600">
          El backend usa tus respuestas iniciales para sugerir ideas y luego convertir la conversacion en una propuesta.
        </p>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto px-4 py-5">
        {Object.keys(interests).length > 0 && (
          <div className="rounded-2xl border border-gray-100 bg-white p-3 text-xs text-gray-500 shadow-sm">
            Contexto cargado desde onboarding: {Object.values(interests).filter(Boolean).length} respuestas.
          </div>
        )}

        {proposal && <ProposalCard proposal={proposal} />}

        {messages.map((message) => (
          <div
            key={message.id}
            className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {message.role === 'assistant' && (
              <div className="mr-2 mt-0.5 flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-full bg-indigo-500 text-xs font-bold text-white">
                IA
              </div>
            )}
            <div
              className={`max-w-[78%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                message.role === 'user'
                  ? 'rounded-tr-sm bg-indigo-600 text-white'
                  : 'rounded-tl-sm border border-gray-100 bg-white text-gray-700 shadow-sm'
              }`}
            >
              <p className="whitespace-pre-wrap">{formatContent(message.content)}</p>
            </div>
          </div>
        ))}

        {isBusy && (
          <div className="flex justify-start">
            <div className="mr-2 mt-0.5 flex h-7 w-7 items-center justify-center rounded-full bg-indigo-500 text-xs font-bold text-white">
              IA
            </div>
            <div className="rounded-2xl rounded-tl-sm border border-gray-100 bg-white px-4 py-3 shadow-sm">
              <div className="flex h-4 items-center gap-1.5">
                <span className="h-2 w-2 animate-bounce rounded-full bg-indigo-400 [animation-delay:0ms]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-indigo-400 [animation-delay:150ms]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-indigo-400 [animation-delay:300ms]" />
              </div>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      <div className="flex-shrink-0 border-t border-gray-100 bg-white px-4 py-3">
        <div className="mx-auto flex max-w-2xl items-end gap-2">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={handleInput}
            onKeyDown={handleKeyDown}
            placeholder={isBusy ? 'El backend esta respondiendo...' : 'Escribe tu mensaje... (Enter para enviar)'}
            rows={1}
            disabled={isBusy || !conversationId}
            className="flex-1 resize-none overflow-hidden rounded-xl border border-gray-200 px-4 py-2.5 text-sm text-gray-700 placeholder-gray-300 transition focus:outline-none focus:ring-2 focus:ring-indigo-400 disabled:cursor-not-allowed disabled:bg-gray-50"
          />
          <button
            onClick={() => void sendMessageToBackend()}
            disabled={!input.trim() || isBusy || !conversationId}
            className={`flex-shrink-0 rounded-xl p-2.5 transition-colors ${
              input.trim() && !isBusy && conversationId
                ? 'bg-indigo-600 text-white hover:bg-indigo-700'
                : 'cursor-not-allowed bg-gray-100 text-gray-300'
            }`}
            aria-label="Enviar"
          >
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
            </svg>
          </button>
        </div>
        <p className="mt-1.5 text-center text-xs text-gray-300">Shift+Enter para nueva linea</p>
      </div>
    </div>
  )
}

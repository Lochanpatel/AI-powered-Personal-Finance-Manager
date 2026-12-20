import { useState } from 'react'
import { useMutation } from '@apollo/client'
import { ArrowUp, Bot, ChevronRight, CircleHelp, RotateCcw, Sparkles } from 'lucide-react'
import PageHeader from '../components/PageHeader'
import { FINANCIAL_ASSISTANT } from '../graphql/operations'

type Answer = { conversationId: string; answer: string; source: string; tokenUsage: number }
type Message = { role: 'user' | 'assistant'; content: string; source?: string }
const suggestions = ['How much did I spend this month?', 'Where am I spending the most?', 'How does my budget look?', 'How much did I save this month?']

export default function AssistantPage() {
  const [question, setQuestion] = useState('')
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [ask, { loading, error }] = useMutation<{ askFinancialAssistant: Answer }>(FINANCIAL_ASSISTANT)
  const submit = async (value: string) => {
    const prompt = value.trim()
    if (!prompt || loading) return
    setMessages(current => [...current, { role: 'user', content: prompt }])
    setQuestion('')
    try {
      const { data } = await ask({ variables: { question: prompt, conversationId } })
      if (data) {
        setConversationId(data.askFinancialAssistant.conversationId)
        setMessages(current => [...current, { role: 'assistant', content: data.askFinancialAssistant.answer, source: data.askFinancialAssistant.source }])
      }
    } catch { /* Apollo exposes the request error below without leaking financial context. */ }
  }
  return <div className="assistant-page"><PageHeader eyebrow="A CONVERSATION WITH YOUR FINANCES" title="Your AI money coach" description="Ask in your own words. Answers use the financial information you’ve recorded." />
    <div className="assistant-layout"><section className="panel chat-panel"><div className="chat-header"><span className="chat-avatar"><Sparkles size={18} /></span><span><b>FinanceAI coach</b><small><i className="online-dot" /> Here to help you find clarity</small></span><button className="icon-button chat-reset" onClick={() => { setMessages([]); setConversationId(null) }} title="Start a new conversation" aria-label="Start a new conversation"><RotateCcw size={16} /></button></div><div className="chat-scroll" aria-live="polite">{!messages.length ? <div className="chat-welcome"><span className="chat-welcome-icon"><Bot size={23} /></span><h2>A good question can change the picture.</h2><p>I can help you explore recorded spending, budgets, and savings. I’ll let you know when I don’t have enough information.</p><span className="suggestion-label">A FEW PLACES TO START</span><div className="suggestions">{suggestions.map(item => <button key={item} onClick={() => void submit(item)}>{item}<ChevronRight size={14} /></button>)}</div></div> : <div className="message-list">{messages.map((message, index) => <div className={`chat-message message-${message.role}`} key={`${index}-${message.role}`}><span className="message-avatar">{message.role === 'assistant' ? <Sparkles size={14} /> : 'Y'}</span><div className="message-body"><span className="message-role">{message.role === 'assistant' ? 'FINANCEAI COACH' : 'YOU'}{message.source && <i className="source-pill">{message.source === 'openai' ? 'AI assisted' : 'Based on records'}</i>}</span><p>{message.content}</p></div></div>)}{loading && <div className="chat-message message-assistant"><span className="message-avatar"><Sparkles size={14} /></span><div className="typing-indicator"><i /><i /><i /></div></div>}</div>}</div><div className="chat-composer"><form onSubmit={event => { event.preventDefault(); void submit(question) }}><textarea value={question} onChange={event => setQuestion(event.target.value)} onKeyDown={event => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); void submit(question) } }} placeholder="Ask anything about your recorded finances…" rows={2} maxLength={2000} aria-label="Ask your finance question" /><div className="composer-bottom"><span>Enter to send · Shift + Enter for a new line</span><button className="send-button" disabled={!question.trim() || loading} aria-label="Send question"><ArrowUp size={18} /></button></div></form>{error && <div className="error-inline" role="alert">I couldn’t answer just now. Please try again.</div>}<div className="chat-disclaimer"><CircleHelp size={13} /> Educational insights only — not financial, tax, or investment advice.</div></div></section><aside className="assistant-aside"><section className="panel assistant-about"><span className="assistant-about-icon"><Sparkles size={17} /></span><span className="panel-eyebrow">A NOTE ON YOUR COACH</span><h3>Helpful, and honest about what it knows.</h3><p>Your answers use data from your own account. When there isn’t enough history to answer, your coach will say so.</p><div className="about-divider" /><ul><li><span>01</span>Grounded in your recorded data</li><li><span>02</span>Estimates clearly identified</li><li><span>03</span>Never guaranteed financial advice</li></ul></section><div className="assistant-context-note"><span><CircleHelp size={15} /></span><p>Only your own account’s records are used to answer questions. No arbitrary database access.</p></div></aside></div>
  </div>
}

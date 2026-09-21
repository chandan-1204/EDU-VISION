import { useState, useRef, useEffect } from 'react'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'
import { sendChatMessage, type ChatSourceItem } from '../services/api'

type NavFn = (p: string) => void
type Msg = {
  id: number
  role: 'user' | 'ai'
  text: string
  time: string
  sources?: ChatSourceItem[]
}

interface ChatSession {
  id: string
  title: string
  time: string
  msgs: Msg[]
}

function TypingDots() {
  return (
    <div style={{ display: 'flex', gap: 5, alignItems: 'center', padding: '6px 0' }}>
      {[0, 1, 2].map(i => (
        <div key={i} style={{ width: 8, height: 8, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', animation: `blink 1.2s ease-in-out ${i * 0.22}s infinite` }} />
      ))}
    </div>
  )
}

function ChatBubble({ msg }: { msg: Msg }) {
  const isAI = msg.role === 'ai'
  return (
    <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start', flexDirection: isAI ? 'row' : 'row-reverse', marginBottom: 22, animation: 'fadeIn .25s ease' }}>
      <div style={{
        width: 36, height: 36, borderRadius: '50%', flexShrink: 0,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        background: isAI ? 'linear-gradient(135deg,#06b6d4,#6366f1)' : 'linear-gradient(135deg,#f1f5f9,#e2e8f0)',
        border: isAI ? 'none' : '2px solid #cbd5e1',
        boxShadow: isAI ? '0 4px 12px rgba(99,102,241,.35)' : 'none',
        fontSize: 14, color: isAI ? '#fff' : '#475569',
      }}>
        {isAI ? (
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/>
          </svg>
        ) : '👤'}
      </div>

      <div style={{ maxWidth: '75%' }}>
        <div style={{ fontSize: 11, color: '#94a3b8', fontWeight: 600, marginBottom: 5, textAlign: isAI ? 'left' : 'right' }}>
          {isAI ? 'EDU-VISION Intelligence' : 'You'} &bull; {msg.time}
        </div>
        <div style={{
          padding: '14px 18px',
          borderRadius: isAI ? '4px 18px 18px 18px' : '18px 4px 18px 18px',
          background: isAI ? 'rgba(255,255,255,.94)' : 'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)',
          backdropFilter: isAI ? 'blur(20px)' : 'none',
          border: isAI ? '1px solid rgba(226,232,240,.9)' : 'none',
          boxShadow: isAI ? '0 4px 20px rgba(0,0,0,.06)' : '0 4px 20px rgba(99,102,241,.3)',
          color: isAI ? '#0f172a' : '#ffffff',
          fontSize: 14, lineHeight: 1.7,
        }}>
          {msg.text.split('\n').map((line, i) => {
            if (!line.trim()) return <br key={i} />
            const html = line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            return <p key={i} style={{ margin: '2px 0' }} dangerouslySetInnerHTML={{ __html: html }} />
          })}

          {/* Real sources if available */}
          {isAI && msg.sources && msg.sources.length > 0 && (
            <div style={{ marginTop: 12, paddingTop: 10, borderTop: '1px solid rgba(226,232,240,.8)', fontSize: 11.5 }}>
              <span style={{ fontWeight: 700, color: '#64748b' }}>Curriculum Sources: </span>
              {msg.sources.map((s, idx) => (
                <span key={idx} style={{ display: 'inline-block', margin: '2px 4px', padding: '2px 8px', borderRadius: 6, background: '#f1f5f9', color: '#475569', fontWeight: 500 }}>
                  📄 {s.source} (p. {s.page})
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default function ChatbotPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()
  const [sessions, setSessions] = useState<ChatSession[]>([])
  const [currentSessionId, setCurrentSessionId] = useState<string>('session-1')
  const [msgs, setMsgs] = useState<Msg[]>([])
  const [input, setInput] = useState('')
  const [typing, setTyping] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [msgs, typing])

  // Role-specific suggestions
  const getSuggestions = () => {
    if (user?.role === 'teacher') {
      return [
        'How to map Course Outcomes (COs) to Program Outcomes (POs)?',
        'Create a Bloom\'s Taxonomy rubric for Operating Systems CIE',
        'Suggest pedagogical strategies for teaching database indexing',
        'Explain VTU continuous internal evaluation guidelines',
      ]
    }
    if (user?.role === 'admin' || user?.role === 'super_admin') {
      return [
        'What are the VTU mandatory criteria for student CIE eligibility?',
        'Key evidence required for NBA Criterion 3 (Course Outcomes)?',
        'Institution intervention strategies for at-risk cohorts',
        'Overview of VTU NEP 2022/2026 grading and credit distribution',
      ]
    }
    return [
      'Explain deadlock conditions in Operating Systems with examples',
      'What are B+ trees and how are they used in DBMS indexing?',
      'Explain TCP three-way handshake vs UDP protocol',
      'How is SGPA calculated under VTU 2022/2026 grading scheme?',
    ]
  }

  const handleNewChat = () => {
    const newId = `session-${Date.now()}`
    setCurrentSessionId(newId)
    setMsgs([])
    setErrorMsg(null)
  }

  const send = async (txt = input.trim()) => {
    if (!txt || typing) return
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    const userMsg: Msg = { id: Date.now(), role: 'user', text: txt, time: now }
    const updatedMsgs = [...msgs, userMsg]
    setMsgs(updatedMsgs)
    setInput('')
    setErrorMsg(null)
    if (textareaRef.current) textareaRef.current.style.height = 'auto'

    // Update or add session in history
    setSessions(prev => {
      const existing = prev.find(s => s.id === currentSessionId)
      if (existing) {
        return prev.map(s => s.id === currentSessionId ? { ...s, msgs: [...updatedMsgs] } : s)
      }
      return [
        { id: currentSessionId, title: txt.slice(0, 32) + (txt.length > 32 ? '...' : ''), time: now, msgs: [...updatedMsgs] },
        ...prev,
      ]
    })

    setTyping(true)
    try {
      const res = await sendChatMessage(txt)
      const aiTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      const aiMsg: Msg = {
        id: Date.now() + 1,
        role: 'ai',
        text: res.answer || 'I could not generate an explanation for this prompt.',
        time: aiTime,
        sources: res.sources,
      }
      setMsgs(prev => [...prev, aiMsg])
      setSessions(prev =>
        prev.map(s => s.id === currentSessionId ? { ...s, msgs: [...updatedMsgs, aiMsg] } : s)
      )
    } catch (err: any) {
      const aiTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      let fallbackText = 'I am currently unable to reach the curriculum RAG knowledge service. Please verify your connection.'
      if (err?.message === '__401__' || err?.message === '__403__') {
        fallbackText = 'Your session has expired. Please re-login to access the AI Academic Companion.'
      }
      setMsgs(prev => [
        ...prev,
        {
          id: Date.now() + 1,
          role: 'ai',
          text: fallbackText,
          time: aiTime,
        },
      ])
    } finally {
      setTyping(false)
    }
  }

  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  const roleBadge = user?.role === 'super_admin' ? 'Super Administrator'
    : user?.role === 'admin' ? 'College Administrator'
    : user?.role === 'teacher' ? 'Faculty Member'
    : 'VTU Student'

  return (
    <AppShell active="chatbot" onNav={onNav} title="AI Academic Assistant">
      <div style={{ display: 'flex', height: 'calc(100vh - 106px)', gap: 16 }}>

        {/* ── Conversation History Panel ── */}
        <div style={{ width: 250, flexShrink: 0, background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(20px)', border: '1px solid rgba(226,232,240,.9)', borderRadius: 18, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          <div style={{ padding: '16px 14px 10px' }}>
            <button
              onClick={handleNewChat}
              style={{
                width: '100%', padding: '10px 14px', borderRadius: 11,
                border: '1.5px dashed rgba(99,102,241,.4)', background: 'rgba(99,102,241,.05)',
                cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
                color: '#6366f1', fontSize: 13, fontWeight: 700, fontFamily: 'Inter,sans-serif',
                transition: 'all .2s',
              }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
              </svg>
              New Chat Session
            </button>
          </div>

          <div style={{ padding: '8px 14px 6px', fontSize: 11, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.6px', textTransform: 'uppercase' }}>
            Session History
          </div>

          <div style={{ flex: 1, overflowY: 'auto', padding: '0 10px' }}>
            {sessions.length === 0 ? (
              <div style={{ padding: '24px 10px', textAlign: 'center', color: '#94a3b8', fontSize: 12 }}>
                No past chats in this session.<br/>Start by typing below!
              </div>
            ) : (
              sessions.map(s => (
                <div
                  key={s.id}
                  onClick={() => {
                    setCurrentSessionId(s.id)
                    setMsgs(s.msgs)
                  }}
                  style={{
                    padding: '10px 12px', borderRadius: 10, marginBottom: 4, cursor: 'pointer',
                    background: currentSessionId === s.id ? 'linear-gradient(135deg,rgba(6,182,212,.08),rgba(99,102,241,.08))' : 'transparent',
                    border: `1px solid ${currentSessionId === s.id ? 'rgba(99,102,241,.25)' : 'transparent'}`,
                    transition: 'all .15s',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ fontSize: 12.5, fontWeight: 600, color: currentSessionId === s.id ? '#6366f1' : '#374151', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: 140 }}>
                      {s.title}
                    </div>
                    <span style={{ fontSize: 10, color: '#94a3b8' }}>{s.time}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* ── Main Chat Window ── */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', background: 'rgba(255,255,255,.9)', backdropFilter: 'blur(20px)', border: '1px solid rgba(226,232,240,.9)', borderRadius: 18, overflow: 'hidden' }}>

          {/* Header */}
          <div style={{ padding: '14px 22px', borderBottom: '1px solid rgba(226,232,240,.8)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'rgba(255,255,255,.7)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 38, height: 38, borderRadius: 12, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 3px 10px rgba(99,102,241,.3)' }}>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
              </div>
              <div>
                <div style={{ fontSize: 14.5, fontWeight: 700, color: '#0f172a' }}>EDU VISION Academic Intelligence</div>
                <div style={{ fontSize: 11.5, color: '#64748b' }}>Connected to VTU RAG Knowledge Base &bull; <span style={{ color: '#6366f1', fontWeight: 600 }}>{roleBadge}</span></div>
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#22c55e' }} />
              <span style={{ fontSize: 12, fontWeight: 600, color: '#16a34a' }}>Live AI Engine</span>
            </div>
          </div>

          {/* Messages Area */}
          <div style={{ flex: 1, overflowY: 'auto', padding: '24px 28px' }}>
            {msgs.length === 0 ? (
              <div style={{ height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center', padding: '0 20px' }}>
                <div style={{ width: 68, height: 68, borderRadius: 20, background: 'linear-gradient(135deg,rgba(6,182,212,.15),rgba(99,102,241,.15))', border: '1px solid rgba(99,102,241,.2)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 18 }}>
                  <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
                    <path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="#6366f1"/>
                  </svg>
                </div>

                <h2 style={{ fontSize: 20, fontWeight: 800, color: '#0f172a', marginBottom: 6 }}>
                  Welcome, {user?.full_name || 'Academic Scholar'}!
                </h2>
                <p style={{ fontSize: 13.5, color: '#64748b', maxWidth: 520, lineHeight: 1.6, marginBottom: 26 }}>
                  {user?.role === 'student'
                    ? `I'm your personalized VTU AI study companion for ${user?.branch || 'Engineering'} (Semester ${user?.semester || 'Academic'}). Ask me questions on any subject or exam concept.`
                    : user?.role === 'teacher'
                    ? `Welcome Professor ${user?.full_name}. I can assist with syllabus coverage, question authoring, Bloom's taxonomy, and pedagogical alignment.`
                    : `Welcome Administrator ${user?.full_name}. I can assist with institutional governance, VTU compliance, and academic program evaluations.`}
                </p>

                {/* Suggestions Grid */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, maxWidth: 640, width: '100%' }}>
                  {getSuggestions().map((q, idx) => (
                    <button
                      key={idx}
                      onClick={() => send(q)}
                      style={{
                        padding: '12px 14px', borderRadius: 12, border: '1px solid #e2e8f0',
                        background: '#f8fafc', color: '#334155', fontSize: 12.5, fontWeight: 500,
                        textAlign: 'left', cursor: 'pointer', transition: 'all .2s', lineHeight: 1.4,
                      }}
                      onMouseEnter={e => { e.currentTarget.style.borderColor = '#6366f1'; e.currentTarget.style.background = '#ffffff' }}
                      onMouseLeave={e => { e.currentTarget.style.borderColor = '#e2e8f0'; e.currentTarget.style.background = '#f8fafc' }}
                    >
                      💡 {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <>
                {msgs.map(m => (
                  <ChatBubble key={m.id} msg={m} />
                ))}
                {typing && (
                  <div style={{ display: 'flex', gap: 12, alignItems: 'center', marginBottom: 20 }}>
                    <div style={{ width: 36, height: 36, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
                    </div>
                    <div style={{ padding: '10px 16px', borderRadius: 14, background: '#ffffff', border: '1px solid #e2e8f0' }}>
                      <TypingDots />
                    </div>
                  </div>
                )}
                <div ref={bottomRef} />
              </>
            )}
          </div>

          {/* Input Area */}
          <div style={{ padding: '16px 24px', borderTop: '1px solid rgba(226,232,240,.8)', background: 'rgba(255,255,255,.95)' }}>
            <div style={{ display: 'flex', alignItems: 'flex-end', gap: 12, background: '#f8fafc', border: '1.5px solid #e2e8f0', borderRadius: 14, padding: '8px 12px' }}>
              <textarea
                ref={textareaRef}
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={onKey}
                placeholder="Ask any academic, syllabus, or exam concept question..."
                rows={1}
                style={{
                  flex: 1, border: 'none', outline: 'none', background: 'transparent',
                  resize: 'none', fontSize: 13.5, color: '#0f172a', fontFamily: 'Inter,sans-serif',
                  maxHeight: 120, lineHeight: 1.5,
                }}
              />
              <button
                onClick={() => send()}
                disabled={!input.trim() || typing}
                style={{
                  padding: '8px 16px', borderRadius: 10, border: 'none',
                  background: input.trim() && !typing ? 'linear-gradient(135deg,#06b6d4,#6366f1)' : '#cbd5e1',
                  color: '#ffffff', fontWeight: 700, fontSize: 13, cursor: input.trim() && !typing ? 'pointer' : 'not-allowed',
                  display: 'flex', alignItems: 'center', gap: 6, transition: 'all .2s',
                }}
              >
                Send
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>
                </svg>
              </button>
            </div>
          </div>

        </div>
      </div>
    </AppShell>
  )
}

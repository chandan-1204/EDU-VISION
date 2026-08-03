import { useState, useRef, useEffect } from 'react'
import { AppShell } from '../components/AppShell'

type NavFn = (p: string) => void
type Msg = { id: number; role: 'user' | 'ai'; text: string; time: string }

const INITIAL_MSGS: Msg[] = [
  { id: 1, role: 'ai',   text: "Hello! I'm EduAI, your academic companion powered by EDU VISION. Ask me anything about your syllabus, and I'll help you ace your exams! 🎓", time: '9:00 AM' },
  { id: 2, role: 'user', text: 'Explain deadlock in operating systems with example', time: '9:01 AM' },
  { id: 3, role: 'ai',   text: "A **deadlock** is a state in which two or more processes are blocked forever, each waiting for the other to release a resource.\n\n**Classic Example:**\n• Process P1 holds Resource A, waits for Resource B\n• Process P2 holds Resource B, waits for Resource A\n\nNeither can proceed → deadlock!\n\n**Four Coffman Conditions (all must hold):**\n1. **Mutual Exclusion** — resource held by only one process\n2. **Hold and Wait** — process holds one, waits for another\n3. **No Preemption** — resource released only voluntarily\n4. **Circular Wait** — P1 → P2 → ... → Pn → P1\n\nWant me to generate **practice questions** on this topic or add this to your **study notes**?", time: '9:01 AM' },
]

const CONVERSATIONS = [
  { id: 1, title: 'Deadlock in OS',     preview: 'Explain deadlock...',    time: '9:01 AM' },
  { id: 2, title: 'DBMS Indexing',      preview: 'What is B+ Tree?',       time: 'Yesterday' },
  { id: 3, title: 'Python Sorting',     preview: 'QuickSort vs Merge...',  time: 'Mon' },
  { id: 4, title: 'Array in DSA',       preview: 'Explain 2D arrays...',   time: 'Sun' },
  { id: 5, title: 'CN OSI Model',       preview: 'Layers of OSI...',       time: 'Sat' },
  { id: 6, title: 'DBMS ER Model',      preview: 'Draw ER diagram...',     time: 'Fri' },
  { id: 7, title: 'Stack & Queue',      preview: 'Difference between...',  time: 'Thu' },
]

const SUGGESTIONS = [
  'Explain DBMS indexing',
  'What is deadlock?',
  'Predict my SGPA',
  'Career roadmap help',
  'Explain OSI model',
]

function TypingDots() {
  return (
    <div style={{ display: 'flex', gap: 5, alignItems: 'center', padding: '4px 0' }}>
      {[0, 1, 2].map(i => (
        <div key={i} style={{ width: 8, height: 8, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', animation: `blink 1.2s ease-in-out ${i * 0.22}s infinite` }} />
      ))}
    </div>
  )
}

function ChatBubble({ msg }: { msg: Msg }) {
  const isAI = msg.role === 'ai'
  return (
    <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start', flexDirection: isAI ? 'row' : 'row-reverse', marginBottom: 20, animation: 'fadeIn .3s ease' }}>
      <div style={{ width: 34, height: 34, borderRadius: '50%', flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', background: isAI ? 'linear-gradient(135deg,#06b6d4,#6366f1)' : 'linear-gradient(135deg,#f1f5f9,#e2e8f0)', border: isAI ? 'none' : '2px solid #e2e8f0', boxShadow: isAI ? '0 3px 10px rgba(99,102,241,.3)' : 'none', fontSize: 14 }}>
        {isAI
          ? <svg width="16" height="16" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
          : <span>👤</span>}
      </div>
      <div style={{ maxWidth: '70%' }}>
        <div style={{ fontSize: 11, color: '#94a3b8', fontWeight: 500, marginBottom: 5, textAlign: isAI ? 'left' : 'right' }}>
          {isAI ? 'EduAI' : 'You'} · {msg.time}
        </div>
        <div style={{ padding: '13px 16px', borderRadius: isAI ? '4px 18px 18px 18px' : '18px 4px 18px 18px', background: isAI ? 'rgba(255,255,255,.92)' : 'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', backdropFilter: isAI ? 'blur(20px)' : 'none', border: isAI ? '1px solid rgba(148,163,184,.18)' : 'none', boxShadow: isAI ? '0 4px 20px rgba(0,0,0,.05)' : '0 4px 20px rgba(99,102,241,.3)', color: isAI ? '#0f172a' : 'white', fontSize: 14, lineHeight: 1.72 }}>
          {msg.text.split('\n').map((line, i) => {
            if (!line.trim()) return <br key={i} />
            const html = line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/^• /, '• ')
            return <p key={i} style={{ margin: '2px 0' }} dangerouslySetInnerHTML={{ __html: html }} />
          })}
        </div>
        {isAI && (
          <div style={{ display: 'flex', gap: 7, marginTop: 6 }}>
            {['👍','👎','📋','🔊'].map(e => (
              <button key={e} style={{ border: '1px solid #e2e8f0', borderRadius: 8, background: '#f8fafc', padding: '3px 7px', fontSize: 12, cursor: 'pointer' }}>{e}</button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default function ChatbotPage({ onNav }: { onNav: NavFn }) {
  const [msgs, setMsgs]           = useState<Msg[]>(INITIAL_MSGS)
  const [input, setInput]         = useState('')
  const [typing, setTyping]       = useState(false)
  const [activeConv, setActiveConv] = useState(1)
  const bottomRef  = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs, typing])

  const send = (txt = input.trim()) => {
    if (!txt) return
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    setMsgs(m => [...m, { id: Date.now(), role: 'user', text: txt, time: now }])
    setInput('')
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
    setTyping(true)
    setTimeout(() => {
      setTyping(false)
      setMsgs(m => [...m, {
        id: Date.now() + 1, role: 'ai',
        text: `Great question about **"${txt.slice(0, 50)}${txt.length > 50 ? '...' : ''}"**\n\nI've analyzed your VTU syllabus and here's a detailed explanation tailored to your current semester:\n\nThis topic covers key fundamentals that appear frequently in university exams. Based on your performance history, I recommend focusing on practical applications.\n\n**Key Points to Remember:**\n1. Understand the core concept first\n2. Practice with previous year questions\n3. Create mental maps for revision\n\nWould you like me to generate **practice MCQs** on this, or shall I add it to your **study notes**?`,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      }])
    }, 1800)
  }

  const onKey = (e: React.KeyboardEvent) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }

  // Inner content — rendered inside AppShell's <main>
  const content = (
    <div style={{ display: 'flex', height: 'calc(100vh - 106px)', gap: 16 }}>

      {/* ── Conversation history panel ── */}
      <div style={{ width: 230, flexShrink: 0, background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 18, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <div style={{ padding: '14px 12px 10px' }}>
          <button style={{ width: '100%', padding: '9px 13px', borderRadius: 11, border: '1.5px dashed rgba(99,102,241,.3)', background: 'rgba(99,102,241,.04)', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 8, color: '#6366f1', fontSize: 13, fontWeight: 600, fontFamily: 'Inter,sans-serif', transition: 'all .2s' }}
            onMouseEnter={e => { e.currentTarget.style.background = 'rgba(99,102,241,.09)'; e.currentTarget.style.borderStyle = 'solid' }}
            onMouseLeave={e => { e.currentTarget.style.background = 'rgba(99,102,241,.04)'; e.currentTarget.style.borderStyle = 'dashed' }}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            New Chat
          </button>
        </div>
        <div style={{ padding: '2px 12px 6px', fontSize: 11, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.6px', textTransform: 'uppercase' }}>Recent</div>
        <div style={{ flex: 1, overflowY: 'auto', padding: '0 8px' }}>
          {CONVERSATIONS.map(c => (
            <div key={c.id} onClick={() => setActiveConv(c.id)}
              style={{ padding: '9px 11px', borderRadius: 10, marginBottom: 3, cursor: 'pointer', background: activeConv === c.id ? 'linear-gradient(135deg,rgba(6,182,212,.08),rgba(99,102,241,.08))' : 'transparent', border: `1px solid ${activeConv === c.id ? 'rgba(99,102,241,.2)' : 'transparent'}`, transition: 'all .15s' }}
              onMouseEnter={e => { if (activeConv !== c.id) e.currentTarget.style.background = 'rgba(248,250,252,1)' }}
              onMouseLeave={e => { if (activeConv !== c.id) e.currentTarget.style.background = 'transparent' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div style={{ fontSize: 12.5, fontWeight: 600, color: activeConv === c.id ? '#6366f1' : '#374151', marginBottom: 2, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: 130 }}>{c.title}</div>
                <span style={{ fontSize: 10, color: '#94a3b8', flexShrink: 0, marginLeft: 4 }}>{c.time}</span>
              </div>
              <div style={{ fontSize: 11.5, color: '#94a3b8', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{c.preview}</div>
            </div>
          ))}
        </div>
      </div>

      {/* ── Chat window ── */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 18, overflow: 'hidden' }}>
        {/* Chat header */}
        <div style={{ padding: '13px 20px', borderBottom: '1px solid rgba(226,232,240,.65)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexShrink: 0, background: 'rgba(255,255,255,.6)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{ width: 36, height: 36, borderRadius: 10, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 3px 10px rgba(99,102,241,.3)' }}>
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
            </div>
            <div>
              <div style={{ fontSize: 14.5, fontWeight: 700, color: '#0f172a' }}>EduAI Chatbot</div>
              <div style={{ fontSize: 11, color: '#22c55e', display: 'flex', alignItems: 'center', gap: 5 }}>
                <div style={{ width: 6, height: 6, borderRadius: '50%', background: '#22c55e', boxShadow: '0 0 5px #22c55e' }} />
                Online · EDU VISION AI
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            {[
              { tip: 'Search', d: 'M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z' },
              { tip: 'Export', d: 'M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3' },
              { tip: 'Settings', d: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z' },
            ].map(b => (
              <button key={b.tip} title={b.tip}
                onMouseEnter={e => { e.currentTarget.style.borderColor = 'rgba(99,102,241,.35)'; e.currentTarget.style.background = 'rgba(99,102,241,.06)'; e.currentTarget.style.color = '#6366f1' }}
                onMouseLeave={e => { e.currentTarget.style.borderColor = '#e2e8f0'; e.currentTarget.style.background = '#f8fafc'; e.currentTarget.style.color = '#94a3b8' }}
                style={{ width: 34, height: 34, borderRadius: 9, border: '1.5px solid #e2e8f0', background: '#f8fafc', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#94a3b8', transition: 'all .18s' }}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d={b.d}/></svg>
              </button>
            ))}
          </div>
        </div>

        {/* Messages */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
          {msgs.map(m => <ChatBubble key={m.id} msg={m} />)}
          {typing && (
            <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start', marginBottom: 20, animation: 'fadeIn .3s ease' }}>
              <div style={{ width: 34, height: 34, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 3px 10px rgba(99,102,241,.3)', flexShrink: 0 }}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
              </div>
              <div>
                <div style={{ fontSize: 11, color: '#94a3b8', fontWeight: 500, marginBottom: 5 }}>EduAI · now</div>
                <div style={{ padding: '12px 16px', borderRadius: '4px 18px 18px 18px', background: 'rgba(255,255,255,.92)', border: '1px solid rgba(148,163,184,.18)', boxShadow: '0 4px 20px rgba(0,0,0,.05)' }}>
                  <TypingDots />
                </div>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Prompt box */}
        <div style={{ padding: '12px 20px 16px', borderTop: '1px solid rgba(226,232,240,.6)', background: 'rgba(255,255,255,.6)', flexShrink: 0 }}>
          {/* Suggestions */}
          <div style={{ display: 'flex', gap: 7, marginBottom: 10, overflowX: 'auto', paddingBottom: 2 }}>
            {SUGGESTIONS.map(s => (
              <button key={s} onClick={() => send(s)}
                style={{ padding: '5px 12px', borderRadius: 20, border: '1.5px solid rgba(99,102,241,.2)', background: 'rgba(99,102,241,.05)', color: '#6366f1', fontSize: 12, fontWeight: 600, cursor: 'pointer', whiteSpace: 'nowrap', fontFamily: 'Inter,sans-serif', flexShrink: 0, transition: 'all .18s' }}
                onMouseEnter={e => { e.currentTarget.style.background = 'rgba(99,102,241,.1)'; e.currentTarget.style.borderColor = 'rgba(99,102,241,.4)' }}
                onMouseLeave={e => { e.currentTarget.style.background = 'rgba(99,102,241,.05)'; e.currentTarget.style.borderColor = 'rgba(99,102,241,.2)' }}>
                {s}
              </button>
            ))}
          </div>

          {/* Input row */}
          <div style={{ display: 'flex', alignItems: 'flex-end', gap: 9, padding: '11px 13px', borderRadius: 16, background: '#fff', border: '1.5px solid rgba(226,232,240,.9)', boxShadow: '0 2px 12px rgba(0,0,0,.05)' }}>
            <div style={{ display: 'flex', gap: 5 }}>
              {[
                { tip: 'Attach file', icon: <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg> },
                { tip: 'Upload PDF', icon: <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg> },
                { tip: 'Voice input', icon: <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg> },
              ].map(b => (
                <button key={b.tip} title={b.tip}
                  style={{ width: 30, height: 30, borderRadius: 8, border: '1px solid #e2e8f0', background: '#f8fafc', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#94a3b8', flexShrink: 0, transition: 'all .18s' }}
                  onMouseEnter={e => { e.currentTarget.style.color = '#6366f1'; e.currentTarget.style.background = 'rgba(99,102,241,.06)'; e.currentTarget.style.borderColor = 'rgba(99,102,241,.28)' }}
                  onMouseLeave={e => { e.currentTarget.style.color = '#94a3b8'; e.currentTarget.style.background = '#f8fafc'; e.currentTarget.style.borderColor = '#e2e8f0' }}>
                  {b.icon}
                </button>
              ))}
            </div>
            <textarea ref={textareaRef} value={input}
              onChange={e => { setInput(e.target.value); e.target.style.height = 'auto'; e.target.style.height = Math.min(e.target.scrollHeight, 130) + 'px' }}
              onKeyDown={onKey}
              placeholder="Ask anything about your syllabus..."
              rows={1}
              style={{ flex: 1, border: 'none', outline: 'none', background: 'transparent', fontSize: 14, color: '#0f172a', lineHeight: 1.6, fontFamily: 'Inter,sans-serif', maxHeight: 130, overflowY: 'auto', resize: 'none' }}
            />
            <button onClick={() => send()}
              style={{ width: 36, height: 36, borderRadius: 10, border: 'none', cursor: input.trim() ? 'pointer' : 'default', background: input.trim() ? 'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)' : '#e2e8f0', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, transition: 'all .22s', boxShadow: input.trim() ? '0 4px 14px rgba(99,102,241,.38)' : 'none', transform: input.trim() ? 'scale(1)' : 'scale(.94)' }}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
            </button>
          </div>
          <p style={{ fontSize: 11, color: '#94a3b8', textAlign: 'center', marginTop: 8 }}>
            EduAI may make mistakes. Verify important information with your syllabus.
          </p>
        </div>
      </div>
    </div>
  )

  return <AppShell active="chatbot" onNav={onNav} title="AI Chatbot">{content}</AppShell>
}

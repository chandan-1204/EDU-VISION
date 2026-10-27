/**
 * src/pages/RAGPage.tsx — Phase 28.2
 * ------------------------------------
 * Redesigned RAG Learning Workspace centered on a LARGE PRIMARY CONTENT AREA.
 *
 * VISUAL HIERARCHY:
 *  1. AI Answer (primary focus, 15-16px, 1.78 line-height, generous breathing room)
 *  2. Actual Textbook Figures (displayed LARGE, uncropped, with View Full Size lightbox)
 *  3. Interactive Visual Learning (dedicated full-width section with large controls)
 *  4. Study Intelligence (structured chips/lists/cards)
 *  5. Answer Quality (compact quality summary with progress bars)
 *  6. Sources / Metadata (collapsible secondary sidebar, never dominating screen)
 *
 * DESKTOP:
 *  - Main workspace consumes 70-80% of width by default, up to 100% when sidebars are collapsed.
 *  - Document library and Sources panel are collapsible with instant toggles.
 *
 * RESPONSIVE:
 *  - Tablet/Mobile: single-column full-width flow, no horizontal overflow.
 */

import { useState, useEffect, useRef } from 'react'
import { AppShell } from '../components/AppShell'
import AnswerRenderer           from '../components/rag/AnswerRenderer'
import DiagramCard              from '../components/rag/DiagramCard'
import SourceCard               from '../components/rag/SourceCard'
import StudyIntelligencePanel   from '../components/rag/StudyIntelligencePanel'
import AnswerQualityPanel       from '../components/rag/AnswerQualityPanel'
import VisualLearningSection, { detectVisualizerType } from '../components/rag/VisualLearningSection'
import {
  listDocuments,
  ragAsk,
  uploadDocument,
  downloadDocumentFile,
  type DocumentItem,
  type AskResponse,
} from '../services/api'

type NavFn = (p: string) => void

// ── Colour palette ─────────────────────────────────────────────────────────────
const PALETTE = ['#6366f1', '#3b82f6', '#06b6d4', '#8b5cf6', '#f59e0b', '#10b981']
const pc = (i: number) => PALETTE[i % PALETTE.length]

// ── UI Atoms ───────────────────────────────────────────────────────────────────
function Chip({ children, color }: { children: React.ReactNode; color: string }) {
  return (
    <span style={{
      fontSize: 12, fontWeight: 600, color,
      background: `${color}14`, border: `1.5px solid ${color}2e`,
      padding: '4px 12px', borderRadius: 20, whiteSpace: 'nowrap',
      display: 'inline-block',
    }}>{children}</span>
  )
}

function SectionHeading({ title, subtitle, icon }: { title: string; subtitle?: string; icon: string }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
      <div style={{
        width: 36, height: 36, borderRadius: 10, flexShrink: 0,
        background: 'linear-gradient(135deg,rgba(99,102,241,.12),rgba(6,182,212,.12))',
        border: '1px solid rgba(99,102,241,.2)',
        display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 18,
      }}>
        {icon}
      </div>
      <div>
        <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0, letterSpacing: '-0.2px' }}>
          {title}
        </h3>
        {subtitle && (
          <p style={{ fontSize: 12.5, color: '#64748b', margin: '2px 0 0 0' }}>
            {subtitle}
          </p>
        )}
      </div>
    </div>
  )
}

// ── Skeleton Loader ───────────────────────────────────────────────────────────
function SkeletonAnswer() {
  return (
    <div style={{ padding: '8px 0' }}>
      {[85, 65, 92, 78, 60, 88, 70].map((w, i) => (
        <div key={i} className="skeleton" style={{ height: 16, width: `${w}%`, marginBottom: i === 2 ? 22 : 12 }} />
      ))}
      <div className="skeleton" style={{ height: 14, width: '45%', marginTop: 12, marginBottom: 18 }} />
      {[80, 90, 55].map((w, i) => (
        <div key={i} className="skeleton" style={{ height: 16, width: `${w}%`, marginBottom: 12 }} />
      ))}
    </div>
  )
}

// ============================================================================
// Main Component
// ============================================================================
export default function RAGPage({ onNav }: { onNav: NavFn }) {

  // ── Document library ───────────────────────────────────────────────────────
  const [docs, setDocs]                 = useState<DocumentItem[]>([])
  const [docsLoading, setDocsLoading]   = useState(true)
  const [docsError, setDocsError]       = useState<string | null>(null)
  const [activeDocIdx, setActiveDocIdx] = useState<number | null>(null)
  const [searchLib, setSearchLib]       = useState('')
  const [activeFilter, setFilter]       = useState('All')

  // ── In-page Upload Modal State ─────────────────────────────────────────────
  const [showUploadModal, setShowUploadModal] = useState(false)
  const [uploadFile, setUploadFile]           = useState<File | null>(null)
  const [uploadTitle, setUploadTitle]         = useState('')
  const [uploadSubject, setUploadSubject]     = useState('')
  const [uploadScope, setUploadScope]         = useState('private')
  const [uploading, setUploading]             = useState(false)
  const [uploadError, setUploadError]         = useState<string | null>(null)
  const [uploadSuccessName, setUploadSuccessName] = useState<string | null>(null)

  // ── Workspace Sidebars State ───────────────────────────────────────────────
  const [showLibrary, setShowLibrary] = useState(false)
  const [showSources, setShowSources] = useState(false)

  // ── Query + Answer ─────────────────────────────────────────────────────────
  const [query, setQuery]           = useState('')
  const [marks, setMarks]           = useState<number | null>(null)
  const [searching, setSearching]   = useState(false)
  const [answer, setAnswer]         = useState<AskResponse | null>(null)
  const [queryError, setQueryError] = useState<string | null>(null)
  const [copied, setCopied]         = useState(false)
  const [lastQuery, setLastQuery]   = useState('')
  const textareaRef                 = useRef<HTMLTextAreaElement>(null)

  const MARKS_OPTIONS = [5, 6, 7, 8, 10]
  const FILTERS = ['All', 'Notes', 'PDFs', 'Question Papers', 'Books']

  useEffect(() => {
    listDocuments()
      .then(data => {
        const fetchedDocs = data.documents ?? []
        setDocs(fetchedDocs)
        setDocsLoading(false)

        const params = new URLSearchParams(window.location.search)
        const targetDocId = params.get('docId')
        if (targetDocId && fetchedDocs.length > 0) {
          const idx = fetchedDocs.findIndex(d => d.id === targetDocId)
          if (idx !== -1) {
            setActiveDocIdx(idx)
          }
        }
      })
      .catch(err => {
        setDocsError(err?.message === '__401__' ? 'Session expired. Please log in again.' : 'Could not load documents.')
        setDocsLoading(false)
      })
  }, [])

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!uploadFile) {
      setUploadError('Please select a PDF file.')
      return
    }
    setUploading(true)
    setUploadError(null)
    try {
      const formData = new FormData()
      formData.append('file', uploadFile)
      if (uploadTitle) formData.append('title', uploadTitle)
      if (uploadSubject) formData.append('subject', uploadSubject)
      formData.append('access_scope', uploadScope)
      formData.append('visibility', uploadScope === 'private' ? 'private' : 'shared')

      const res = await uploadDocument(formData)
      const refreshed = await listDocuments()
      const newDocs = refreshed.documents ?? []
      setDocs(newDocs)
      const newIdx = newDocs.findIndex(d => d.id === res.document_id)
      if (newIdx !== -1) {
        setActiveDocIdx(newIdx)
      }
      setUploadSuccessName(uploadTitle || uploadFile.name)
      setTimeout(() => {
        setShowUploadModal(false)
        setUploadSuccessName(null)
        setUploadFile(null)
        setUploadTitle('')
        setUploadSubject('')
      }, 1400)
    } catch (err: unknown) {
      setUploadError(err instanceof Error ? err.message : 'Upload failed.')
    } finally {
      setUploading(false)
    }
  }

  const visibleDocs = docs.filter(d => {
    const t = searchLib.trim().toLowerCase()
    return !t || d.filename.toLowerCase().includes(t) || (d.title ?? '').toLowerCase().includes(t)
  })

  const handleSearch = async () => {
    const q = query.trim()
    if (!q || searching) return
    setSearching(true)
    setAnswer(null)
    setQueryError(null)
    setLastQuery(q)

    const doc = activeDocIdx !== null ? docs[activeDocIdx] : null
    try {
      const res = await ragAsk(q, doc?.id ?? null, 5, marks)
      setAnswer(res)
    } catch (err: unknown) {
      const msg = (err as Error)?.message
      setQueryError(
        msg === '__401__' ? 'Session expired. Please log in again.' :
        msg === '__403__' ? 'You are not authorised to query this document.' :
        'The AI assistant could not answer your question right now. Please try again.'
      )
    } finally {
      setSearching(false)
    }
  }

  const handleCopy = () => {
    if (answer?.answer) {
      navigator.clipboard.writeText(answer.answer).catch(() => {})
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }

  // Visualizer detection
  const vizType = lastQuery && answer
    ? detectVisualizerType(lastQuery, answer.answer, answer.topic)
    : 'none'

  const hasStudyIntel = answer && Object.keys(answer.study_intelligence ?? {}).length > 0
  const hasQuality    = answer && Object.keys(answer.answer_quality ?? {}).length > 0
  const hasDiagrams   = answer && answer.diagrams && answer.diagrams.length > 0

  return (
    <AppShell active="rag" onNav={onNav} title="RAG Assistant">
      <div className="rag-workspace">

        {/* ════════════════════════════════════════════════════════
            LEFT SIDEBAR — Document Library (Collapsible)
        ════════════════════════════════════════════════════════ */}
        <div className={`rag-library ${showLibrary ? '' : 'collapsed'}`}>
          <div style={sidebarCard}>
            <div style={sectionLabelRow}>
              <span>📁 Document Library</span>
              <button onClick={() => setShowLibrary(false)} style={iconBtn}>✕</button>
            </div>
            
            {/* Search Files */}
            <div style={iWrap}>
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2">
                <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
              </svg>
              <input
                value={searchLib}
                onChange={e => setSearchLib(e.target.value)}
                placeholder="Search notes, PDFs…"
                style={iStyle}
              />
            </div>

            {/* Filters */}
            <div style={{ marginTop: 10 }}>
              {FILTERS.map(f => (
                <button key={f} onClick={() => setFilter(f)} style={fBtn(activeFilter === f)}>{f}</button>
              ))}
            </div>

            {/* Doc list */}
            <div style={{ marginTop: 12, flex: 1, overflowY: 'auto', minHeight: 120 }}>
              {docsLoading && (
                <p style={{ fontSize: 11.5, color: '#94a3b8', textAlign: 'center', padding: '12px 0' }}>Loading documents…</p>
              )}
              {docsError && (
                <p style={{ fontSize: 11.5, color: '#ef4444', textAlign: 'center', padding: '8px 0' }}>{docsError}</p>
              )}
              {!docsLoading && !docsError && docs.length === 0 && (
                <p style={{ fontSize: 12, color: '#94a3b8', textAlign: 'center', padding: '14px 4px' }}>
                  No documents found.<br />Upload a PDF to begin.
                </p>
              )}
              {!docsLoading && !docsError && docs.length > 0 && (
                <button onClick={() => setActiveDocIdx(null)} style={fBtn(activeDocIdx === null)}>
                  🌐 All Documents
                </button>
              )}
              {visibleDocs.map((d, i) => {
                const idx = docs.indexOf(d)
                const active = activeDocIdx === idx
                return (
                  <button
                    key={d.id}
                    onClick={() => setActiveDocIdx(idx)}
                    title={d.title ?? d.filename}
                    style={{
                      width: '100%', textAlign: 'left', padding: '8px 10px', borderRadius: 8,
                      border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif',
                      fontSize: 12, fontWeight: active ? 600 : 400,
                      color: active ? pc(i) : '#64748b',
                      background: active ? `${pc(i)}14` : 'transparent',
                      marginBottom: 2, transition: 'all .15s',
                      display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                      gap: 6,
                    }}
                  >
                    <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', flex: 1 }}>
                      📄 {d.title ?? d.filename}
                    </span>
                    {d.access_scope && (
                      <span style={{ fontSize: 9.5, flexShrink: 0, padding: '1px 5px', borderRadius: 6, background: 'rgba(0,0,0,0.05)', color: '#64748b' }}>
                        {d.access_scope === 'public' ? '🌐' : d.access_scope === 'branch' ? '🌿' : d.access_scope === 'semester' ? '🎯' : '🏛️'}
                      </span>
                    )}
                  </button>
                )
              })}
            </div>

            <button style={uploadBtnStyle} onClick={() => { setShowUploadModal(true); setUploadError(null); setUploadSuccessName(null) }}>
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                <polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>
              </svg>
              Upload PDF
            </button>
          </div>
        </div>

        {/* ════════════════════════════════════════════════════════
            MAIN LEARNING WORKSPACE (70–80%+ Width)
        ════════════════════════════════════════════════════════ */}
        <div className="rag-main">

          {/* Top Control & Scope Bar */}
          <div className="rag-toolbar">
            <button
              onClick={() => setShowLibrary(s => !s)}
              style={toggleBtn(showLibrary)}
              title="Toggle Document Library Sidebar"
            >
              📁 {showLibrary ? 'Hide Library' : 'Files & Docs'} {docs.length > 0 ? `(${docs.length})` : ''}
            </button>

            {/* Active Scope Badge */}
            {activeDocIdx !== null && docs[activeDocIdx] ? (
              <div style={scopeBadge}>
                <span style={{ fontSize: 13 }}>📄</span>
                <span style={{ fontWeight: 600, maxWidth: 260, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {docs[activeDocIdx].title ?? docs[activeDocIdx].filename}
                </span>
                <button onClick={() => setActiveDocIdx(null)} style={scopeClearBtn} title="Clear document scope">✕</button>
              </div>
            ) : (
              <div style={{ ...scopeBadge, background: 'rgba(99,102,241,.06)', color: '#6366f1', borderColor: 'rgba(99,102,241,.2)' }}>
                <span>🌐 Searching All Documents</span>
              </div>
            )}

            {/* In-Workspace Upload Shortcut */}
            <button
              onClick={() => {
                setShowUploadModal(true)
                setUploadError(null)
                setUploadSuccessName(null)
              }}
              style={{
                background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                color: '#ffffff',
                border: 'none',
                padding: '6px 13px',
                borderRadius: 9,
                fontSize: 12,
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: 5,
                boxShadow: '0 2px 8px rgba(99,102,241,0.25)',
              }}
              title="Upload study material or notes directly into AI tutor"
            >
              <span>📤</span> Upload PDF
            </button>

            <div style={{ flex: 1 }} />

            {/* Toggle Sources Sidebar Button */}
            {answer?.sources && answer.sources.length > 0 && (
              <button
                onClick={() => setShowSources(s => !s)}
                style={toggleBtn(showSources)}
                title="Toggle Sources & Citations Panel"
              >
                📚 Sources ({answer.sources.length})
              </button>
            )}

            {/* Copy Button */}
            {answer?.answer && (
              <button onClick={handleCopy} style={copyBtn(copied)}>
                {copied ? '✓ Copied' : '📋 Copy Answer'}
              </button>
            )}
          </div>

          {/* ── Query Box ── */}
          <div className="rag-query-bar">
            <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
              <div style={textareaWrap}>
                <textarea
                  ref={textareaRef}
                  value={query}
                  onChange={e => setQuery(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault()
                      handleSearch()
                    }
                  }}
                  placeholder="Ask any question from your textbooks, notes, and syllabus… (Press Enter to search, Shift+Enter for new line)"
                  rows={2}
                  disabled={searching}
                  style={textareaStyle}
                />
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 8, alignSelf: 'stretch' }}>
                {/* Marks selector */}
                <div style={{ display: 'flex', gap: 5, flexWrap: 'wrap', justifyContent: 'flex-end' }}>
                  <button
                    onClick={() => setMarks(null)}
                    style={marksBtnStyle(marks === null, null)}
                    title="Auto-detect marks level"
                  >
                    Auto
                  </button>
                  {MARKS_OPTIONS.map(m => (
                    <button
                      key={m}
                      onClick={() => setMarks(prev => prev === m ? null : m)}
                      style={marksBtnStyle(marks === m, m)}
                      title={`Set ${m}-mark answer mode`}
                    >
                      {m}M
                    </button>
                  ))}
                </div>

                <button
                  onClick={handleSearch}
                  disabled={searching || !query.trim()}
                  style={searchBtnStyle(searching || !query.trim())}
                >
                  {searching ? (
                    <>
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" style={{ animation: 'spinSlow 1s linear infinite' }}>
                        <circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>
                      </svg>
                      Searching…
                    </>
                  ) : (
                    <>
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5">
                        <line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>
                      </svg>
                      Search
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>

          {/* ── Primary Scrollable Learning Canvas ── */}
          <div className="rag-content-scroll">

            {/* Loading State */}
            {searching && (
              <div className="rag-answer-card">
                <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20 }}>
                  <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', animation: 'pulseG 1.5s ease-in-out infinite' }}>
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
                      <path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/>
                    </svg>
                  </div>
                  <div>
                    <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: 0 }}>
                      Retrieving evidence & generating VTU answer…
                    </h3>
                    <p style={{ fontSize: 13, color: '#64748b', margin: '3px 0 0 0' }}>
                      Grounding with uploaded textbook pages and syllabus guidelines
                    </p>
                  </div>
                </div>
                <SkeletonAnswer />
              </div>
            )}

            {/* Error State */}
            {queryError && !searching && (
              <div className="rag-answer-card" style={{ textAlign: 'center', padding: '36px 24px' }}>
                <div style={{ fontSize: 36, marginBottom: 12 }}>⚠️</div>
                <h3 style={{ fontSize: 16, fontWeight: 700, color: '#ef4444', marginBottom: 8 }}>Query Error</h3>
                <p style={{ fontSize: 14, color: '#64748b', maxWidth: 420, margin: '0 auto 20px', lineHeight: 1.6 }}>{queryError}</p>
                <button
                  onClick={() => { setQueryError(null); setLastQuery('') }}
                  style={{ padding: '9px 22px', borderRadius: 10, border: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontWeight: 600, cursor: 'pointer' }}
                >
                  Try Another Question
                </button>
              </div>
            )}

            {/* Welcome / Empty State */}
            {!answer && !searching && !queryError && (
              <div className="rag-answer-card" style={{ textAlign: 'center', padding: '42px 24px' }}>
                {activeDocIdx !== null && docs[activeDocIdx] ? (
                  <>
                    <div style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 8,
                      padding: '6px 16px',
                      borderRadius: 20,
                      background: 'rgba(99,102,241,0.08)',
                      border: '1.5px solid rgba(99,102,241,0.25)',
                      color: '#4f46e5',
                      fontSize: 13,
                      fontWeight: 700,
                      marginBottom: 16,
                    }}>
                      <span>📖</span> Active Study Material: {docs[activeDocIdx].title || docs[activeDocIdx].filename}
                    </div>
                    <h2 style={{ fontSize: 20, fontWeight: 800, color: '#0f172a', marginBottom: 8, letterSpacing: '-0.3px' }}>
                      Studying "{docs[activeDocIdx].title || docs[activeDocIdx].filename}"
                    </h2>
                    <p style={{ fontSize: 14, color: '#64748b', maxWidth: 540, margin: '0 auto 18px', lineHeight: 1.6 }}>
                      Ask questions, verify VTU scheme marking, and view figures extracted directly from this document.
                    </p>
                    <div style={{ display: 'flex', gap: 10, justifyContent: 'center', flexWrap: 'wrap', maxWidth: 680, margin: '0 auto' }}>
                      {[
                        { q: 'Summarize the key topics and concepts in this document', cat: 'Summary' },
                        { q: 'Generate 5 important VTU exam questions from this document', cat: 'Exam Prep' },
                        { q: 'Explain the essential formulas, diagrams, and definitions', cat: 'Core Concepts' },
                        { q: 'What are the frequently tested questions and marking breakdown?', cat: 'VTU Scheme' },
                      ].map((item, i) => (
                        <button
                          key={i}
                          onClick={() => { setQuery(item.q); textareaRef.current?.focus() }}
                          style={{
                            padding: '8px 14px', borderRadius: 10, border: '1px solid rgba(99,102,241,.25)',
                            background: 'rgba(99,102,241,.04)', color: '#4f46e5', fontSize: 12.5, fontWeight: 500,
                            cursor: 'pointer', fontFamily: 'Inter,sans-serif', transition: 'all .15s',
                            textAlign: 'left',
                          }}
                          onMouseEnter={e => { e.currentTarget.style.background = 'rgba(99,102,241,.09)' }}
                          onMouseLeave={e => { e.currentTarget.style.background = 'rgba(99,102,241,.04)' }}
                        >
                          <span style={{
                            fontSize: 9.5, fontWeight: 700, color: '#94a3b8',
                            letterSpacing: '.3px', textTransform: 'uppercase', display: 'block', marginBottom: 2,
                          }}>{item.cat}</span>
                          {item.q}
                        </button>
                      ))}
                    </div>
                  </>
                ) : (
                  <>
                    <div style={{ width: 68, height: 68, borderRadius: 22, background: 'linear-gradient(135deg,rgba(6,182,212,.12),rgba(99,102,241,.12))', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 32, margin: '0 auto 18px' }}>
                      🎓
                    </div>
                    <h2 style={{ fontSize: 20, fontWeight: 800, color: '#0f172a', marginBottom: 8, letterSpacing: '-0.3px' }}>
                      AI Tutor & VTU Exam Assistant
                    </h2>
                    <p style={{ fontSize: 14.5, color: '#64748b', maxWidth: 520, margin: '0 auto 10px', lineHeight: 1.7 }}>
                      Ask questions to get comprehensive, scheme-aligned answers backed by your actual uploaded textbooks, notes, and exam papers.
                    </p>
                    <p style={{ fontSize: 12.5, color: '#94a3b8', maxWidth: 480, margin: '0 auto 24px', lineHeight: 1.6 }}>
                      Use the <strong style={{ color: '#6366f1' }}>Auto / 5M / 6M / 8M / 10M</strong> selector to control answer depth.
                      Sources, textbook figures, and study intelligence are shown automatically.
                    </p>

                    <div style={{ display: 'flex', gap: 10, justifyContent: 'center', flexWrap: 'wrap', maxWidth: 680, margin: '0 auto' }}>
                      {[
                        { q: 'Explain morphological erosion and dilation with diagrams', cat: 'Morphology' },
                        { q: 'What is a structuring element in binary image processing?', cat: 'Theory' },
                        { q: 'Differentiate between image opening and closing operations', cat: 'Compare' },
                        { q: 'Explain edge detection using Sobel operator with example', cat: 'Edge Detection' },
                        { q: 'What is the hit-or-miss transformation in morphology?', cat: 'Advanced' },
                      ].map((item, i) => (
                        <button
                          key={i}
                          onClick={() => { setQuery(item.q); textareaRef.current?.focus() }}
                          style={{
                            padding: '8px 14px', borderRadius: 10, border: '1px solid rgba(99,102,241,.25)',
                            background: 'rgba(99,102,241,.04)', color: '#4f46e5', fontSize: 12.5, fontWeight: 500,
                            cursor: 'pointer', fontFamily: 'Inter,sans-serif', transition: 'all .15s',
                            textAlign: 'left',
                          }}
                          onMouseEnter={e => { e.currentTarget.style.background = 'rgba(99,102,241,.09)' }}
                          onMouseLeave={e => { e.currentTarget.style.background = 'rgba(99,102,241,.04)' }}
                        >
                          <span style={{
                            fontSize: 9.5, fontWeight: 700, color: '#94a3b8',
                            letterSpacing: '.3px', textTransform: 'uppercase', display: 'block', marginBottom: 2,
                          }}>{item.cat}</span>
                          {item.q}
                        </button>
                      ))}
                    </div>
                  </>
                )}
              </div>
            )}

            {/* ════════════════════════════════════════════════════════
                THE REAL ANSWER WORKSPACE
            ════════════════════════════════════════════════════════ */}
            {answer && !searching && !queryError && (
              <div style={{ animation: 'fadeIn .25s ease' }}>

                {/* 1. PRIMARY ANSWER CARD */}
                <div className="rag-answer-card">

                  {/* Header & Metadata Badges */}
                  <div style={{ marginBottom: 20 }}>
                    {/* VTU context chips row */}
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 12 }}>
                      <span style={{
                        fontSize: 12, fontWeight: 800, color: '#6366f1',
                        background: 'rgba(99,102,241,.12)', padding: '5px 12px', borderRadius: 20,
                        letterSpacing: '.5px', textTransform: 'uppercase',
                      }}>
                        VTU Exam Answer
                      </span>
                      {answer.subject && <Chip color="#6366f1">{answer.subject}</Chip>}
                      {answer.topic && <Chip color="#06b6d4">{answer.topic}</Chip>}
                      {answer.marks && <Chip color="#f59e0b">{answer.marks} Marks</Chip>}
                      {answer.module && <Chip color="#8b5cf6">{answer.module}</Chip>}
                      {answer.question_type && <Chip color="#10b981">{answer.question_type}</Chip>}
                    </div>

                    {/* Question Banner */}
                    {lastQuery && (
                      <div style={{
                        padding: '14px 18px', borderRadius: 12,
                        background: 'rgba(248,250,252,.9)', border: '1.5px solid rgba(226,232,240,.9)',
                        borderLeft: '4px solid #6366f1',
                        marginBottom: 12,
                      }}>
                        <div style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '.5px', marginBottom: 4 }}>
                          Question
                        </div>
                        <h1 style={{ fontSize: 16.5, fontWeight: 700, color: '#0f172a', lineHeight: 1.5, margin: 0 }}>
                          {lastQuery}
                        </h1>
                      </div>
                    )}

                    {/* VTU Exam Context Banner */}
                    <div style={{
                      display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center',
                      padding: '10px 14px', borderRadius: 10,
                      background: 'linear-gradient(135deg, rgba(6,182,212,.05), rgba(99,102,241,.05))',
                      border: '1px solid rgba(99,102,241,.12)',
                    }}>
                      <span style={{ fontSize: 10.5, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.4px' }}>
                        Exam context:
                      </span>
                      {answer.marks && (
                        <span style={{
                          fontSize: 12, fontWeight: 700, color: '#f59e0b',
                          background: 'rgba(245,158,11,.12)', border: '1px solid rgba(245,158,11,.3)',
                          padding: '2px 10px', borderRadius: 20,
                        }}>
                          ★ {answer.marks}-mark answer
                        </span>
                      )}
                      {answer.question_type && (
                        <span style={{
                          fontSize: 12, fontWeight: 600, color: '#10b981',
                          background: 'rgba(16,185,129,.1)', border: '1px solid rgba(16,185,129,.25)',
                          padding: '2px 10px', borderRadius: 20,
                        }}>
                          {answer.question_type}
                        </span>
                      )}
                      {answer.module && (
                        <span style={{
                          fontSize: 12, fontWeight: 600, color: '#8b5cf6',
                          background: 'rgba(139,92,246,.1)', border: '1px solid rgba(139,92,246,.25)',
                          padding: '2px 10px', borderRadius: 20,
                        }}>
                          {answer.module}
                        </span>
                      )}
                      {answer.sources?.length > 0 && (
                        <span style={{
                          fontSize: 12, fontWeight: 600, color: '#3b82f6',
                          background: 'rgba(59,130,246,.1)', border: '1px solid rgba(59,130,246,.25)',
                          padding: '2px 10px', borderRadius: 20,
                        }}>
                          {answer.sources.length} source{answer.sources.length !== 1 ? 's' : ''} retrieved
                        </span>
                      )}
                    </div>
                  </div>

                  {/* ── Structured Answer Content ── */}
                  <div style={{ minHeight: 120 }}>
                    <AnswerRenderer text={answer.answer} />
                  </div>

                  {/* ── Key Terms Chips ── */}
                  {answer.important_keywords?.length > 0 && (
                    <div style={{ marginTop: 24, paddingTop: 18, borderTop: '1.5px solid rgba(226,232,240,.8)' }}>
                      <div style={{ fontSize: 11.5, fontWeight: 800, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.5px', marginBottom: 10 }}>
                        Key Examination Terms
                      </div>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 7 }}>
                        {answer.important_keywords.map((kw, i) => (
                          <Chip key={i} color={pc(i)}>{kw}</Chip>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 2. TEXTBOOK FIGURES SECTION (Large, prominently displayed) */}
                  {hasDiagrams && (
                    <div className="rag-figure-section">
                      <SectionHeading
                        icon="📖"
                        title={`Textbook Figures (${answer.diagrams.length})`}
                        subtitle="Original diagrams retrieved from your uploaded textbook / study material"
                      />
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                        {answer.diagrams.map((diag, i) => (
                          <DiagramCard key={i} diag={diag} index={i} />
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 3. INTERACTIVE VISUAL LEARNING (Full Width) */}
                  {vizType !== 'none' && (
                    <div className="rag-visual-section">
                      <VisualLearningSection type={vizType} />
                    </div>
                  )}

                  {/* 4. & 5. STUDY INTELLIGENCE & ANSWER QUALITY (Integrated Inline Grid) */}
                  {(hasStudyIntel || hasQuality) && (
                    <div className="rag-intel-grid">
                      {hasStudyIntel && (
                        <div className="rag-intel-card">
                          <SectionHeading
                            icon="🎯"
                            title="Study Intelligence"
                            subtitle="Topic breakdown & exam revision guidance"
                          />
                          <StudyIntelligencePanel data={answer.study_intelligence} />
                        </div>
                      )}

                      {hasQuality && (
                        <div className="rag-intel-card">
                          <SectionHeading
                            icon="✅"
                            title="Answer Quality"
                            subtitle="Scheme alignment & grounding metrics"
                          />
                          <AnswerQualityPanel data={answer.answer_quality} />
                        </div>
                      )}
                    </div>
                  )}

                  {/* 6. INLINE SOURCES SUMMARY */}
                  {answer.sources && answer.sources.length > 0 && (
                    <div style={{ marginTop: 28, paddingTop: 22, borderTop: '1.5px solid rgba(226,232,240,.8)' }}>
                      <SectionHeading
                        icon="📚"
                        title={`Source Documents (${answer.sources.length})`}
                        subtitle="Grounding citations used to synthesize this answer"
                      />
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 10 }}>
                        {answer.sources.map((s, i) => (
                          <SourceCard key={i} source={s} index={i} total={answer.sources.length} />
                        ))}
                      </div>
                    </div>
                  )}

                </div>
              </div>
            )}

          </div>
        </div>

        {/* ════════════════════════════════════════════════════════
            RIGHT SIDEBAR — Sources Panel (Collapsible Drawer)
        ════════════════════════════════════════════════════════ */}
        <div className={`rag-sources-panel ${showSources ? '' : 'collapsed'}`}>
          <div style={sidebarCard}>
            <div style={sectionLabelRow}>
              <span>📚 Sources & Evidence</span>
              <button onClick={() => setShowSources(false)} style={iconBtn}>✕</button>
            </div>

            {answer?.sources && answer.sources.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 10 }}>
                {answer.sources.map((s, i) => (
                  <SourceCard key={i} source={s} index={i} total={answer.sources.length} />
                ))}
              </div>
            ) : (
              <p style={{ fontSize: 12.5, color: '#94a3b8', textAlign: 'center', padding: '24px 0' }}>
                No sources available for this query.
              </p>
            )}
          </div>
        </div>

      </div>

      {/* ════════════════════════════════════════════════════════
          IN-PAGE QUICK UPLOAD MODAL FOR STUDENTS
      ════════════════════════════════════════════════════════ */}
      {showUploadModal && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(15, 23, 42, 0.65)',
            backdropFilter: 'blur(6px)',
            zIndex: 9999,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: 16,
          }}
        >
          <div
            style={{
              background: '#ffffff',
              borderRadius: 20,
              maxWidth: 480,
              width: '100%',
              padding: '26px',
              boxShadow: '0 20px 40px rgba(0,0,0,0.2)',
            }}
          >
            {uploadSuccessName ? (
              <div style={{ textAlign: 'center', padding: '20px 10px' }}>
                <div style={{ fontSize: 40, marginBottom: 10 }}>🎉</div>
                <h3 style={{ fontSize: 18, fontWeight: 700, color: '#0f172a', margin: '0 0 6px' }}>
                  Uploaded & Activated!
                </h3>
                <p style={{ fontSize: 13.5, color: '#64748b', margin: 0 }}>
                  "{uploadSuccessName}" is now indexed and active. You can start querying right away!
                </p>
              </div>
            ) : (
              <>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                  <div>
                    <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>
                      Upload Study PDF to AI Tutor
                    </h3>
                    <p style={{ fontSize: 12.5, color: '#64748b', margin: '2px 0 0 0' }}>
                      Upload notes, textbook chapter, or VTU question paper.
                    </p>
                  </div>
                  <button
                    onClick={() => setShowUploadModal(false)}
                    style={{ background: 'none', border: 'none', fontSize: 18, color: '#94a3b8', cursor: 'pointer' }}
                  >
                    ✕
                  </button>
                </div>

                {uploadError && (
                  <div style={{ background: '#fef2f2', border: '1px solid #fecaca', color: '#dc2626', padding: '10px 14px', borderRadius: 10, fontSize: 13, marginBottom: 14 }}>
                    {uploadError}
                  </div>
                )}

                <form onSubmit={handleUploadSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                      Select PDF File *
                    </label>
                    <input
                      type="file"
                      accept=".pdf"
                      required
                      onChange={(e) => {
                        const f = e.target.files?.[0] || null
                        setUploadFile(f)
                        if (f && !uploadTitle) {
                          setUploadTitle(f.name.replace(/\.pdf$/i, '').replace(/[-_]/g, ' '))
                        }
                      }}
                      style={{ width: '100%', fontSize: 13, padding: '8px', border: '1.5px dashed #cbd5e1', borderRadius: 10, background: '#f8fafc' }}
                    />
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                      Document Title
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. Distributed Systems Unit 4"
                      value={uploadTitle}
                      onChange={(e) => setUploadTitle(e.target.value)}
                      style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                    />
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                      Subject (Optional)
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. Cloud Computing"
                      value={uploadSubject}
                      onChange={(e) => setUploadSubject(e.target.value)}
                      style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                    />
                  </div>

                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                      Visibility
                    </label>
                    <select
                      value={uploadScope}
                      onChange={(e) => setUploadScope(e.target.value)}
                      style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13, background: '#f8fafc' }}
                    >
                      <option value="private">🔒 Private (Only visible to me)</option>
                      <option value="institution">🏛️ College-Wide (Share with classmates)</option>
                    </select>
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 12 }}>
                    <button
                      type="button"
                      onClick={() => setShowUploadModal(false)}
                      style={{ padding: '8px 16px', borderRadius: 10, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, cursor: 'pointer' }}
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={uploading}
                      style={{
                        padding: '9px 20px',
                        borderRadius: 10,
                        border: 'none',
                        background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                        color: '#fff',
                        fontSize: 13,
                        fontWeight: 600,
                        cursor: uploading ? 'not-allowed' : 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 6,
                      }}
                    >
                      {uploading ? '⏳ Indexing PDF...' : '📤 Upload & Study'}
                    </button>
                  </div>
                </form>
              </>
            )}
          </div>
        </div>
      )}
    </AppShell>
  )
}

// ============================================================================
// Styles
// ============================================================================
const sidebarCard: React.CSSProperties = {
  background: 'rgba(255,255,255,.9)',
  backdropFilter: 'blur(20px)',
  border: '1px solid rgba(255,255,255,.9)',
  borderRadius: 16,
  padding: '16px',
  height: '100%',
  display: 'flex',
  flexDirection: 'column',
  overflow: 'hidden',
}

const sectionLabelRow: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  fontSize: 12,
  fontWeight: 800,
  color: '#475569',
  textTransform: 'uppercase',
  letterSpacing: '.5px',
  marginBottom: 12,
}

const iconBtn: React.CSSProperties = {
  border: 'none',
  background: 'rgba(226,232,240,.6)',
  borderRadius: 6,
  padding: '2px 6px',
  cursor: 'pointer',
  fontSize: 11,
  color: '#64748b',
}

const toggleBtn = (active: boolean): React.CSSProperties => ({
  display: 'inline-flex',
  alignItems: 'center',
  gap: 6,
  padding: '7px 14px',
  borderRadius: 10,
  border: '1px solid rgba(99,102,241,.25)',
  background: active ? 'rgba(99,102,241,.12)' : 'rgba(255,255,255,.85)',
  color: active ? '#4f46e5' : '#475569',
  fontWeight: 600,
  fontSize: 12.5,
  fontFamily: 'Inter,sans-serif',
  cursor: 'pointer',
  transition: 'all .15s',
})

const scopeBadge: React.CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  gap: 8,
  padding: '6px 12px',
  borderRadius: 10,
  background: 'rgba(248,250,252,.9)',
  border: '1px solid rgba(226,232,240,.9)',
  fontSize: 12.5,
  color: '#334155',
}

const scopeClearBtn: React.CSSProperties = {
  border: 'none',
  background: 'rgba(203,213,225,.5)',
  borderRadius: '50%',
  width: 16,
  height: 16,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  cursor: 'pointer',
  fontSize: 10,
  color: '#475569',
}

const copyBtn = (copied: boolean): React.CSSProperties => ({
  padding: '7px 14px',
  borderRadius: 10,
  border: '1px solid rgba(226,232,240,.9)',
  background: copied ? 'rgba(16,185,129,.1)' : 'rgba(255,255,255,.85)',
  color: copied ? '#059669' : '#475569',
  fontSize: 12.5,
  fontWeight: 600,
  fontFamily: 'Inter,sans-serif',
  cursor: 'pointer',
  transition: 'all .15s',
})

const textareaWrap: React.CSSProperties = {
  flex: 1,
  background: '#f8fafc',
  border: '1.5px solid #e2e8f0',
  borderRadius: 12,
  padding: '10px 14px',
}

const textareaStyle: React.CSSProperties = {
  width: '100%',
  border: 'none',
  outline: 'none',
  background: 'transparent',
  fontSize: 14.5,
  color: '#1e293b',
  fontFamily: 'Inter,sans-serif',
  lineHeight: 1.6,
  resize: 'none',
}

const searchBtnStyle = (disabled: boolean): React.CSSProperties => ({
  padding: '12px 24px',
  borderRadius: 12,
  border: 'none',
  background: 'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)',
  opacity: disabled ? 0.55 : 1,
  color: 'white',
  fontWeight: 700,
  fontSize: 14,
  fontFamily: 'Inter,sans-serif',
  display: 'flex',
  alignItems: 'center',
  gap: 8,
  cursor: disabled ? 'not-allowed' : 'pointer',
  boxShadow: disabled ? 'none' : '0 4px 16px rgba(99,102,241,.3)',
  alignSelf: 'stretch',
  transition: 'all .15s',
})

const iWrap: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: 8,
  padding: '8px 10px',
  borderRadius: 8,
  background: '#f8fafc',
  border: '1px solid #e2e8f0',
}

const iStyle: React.CSSProperties = {
  border: 'none',
  outline: 'none',
  background: 'transparent',
  fontSize: 12.5,
  color: '#334155',
  fontFamily: 'Inter,sans-serif',
  flex: 1,
}

const fBtn = (active: boolean): React.CSSProperties => ({
  width: '100%',
  textAlign: 'left',
  padding: '6px 10px',
  borderRadius: 8,
  border: 'none',
  cursor: 'pointer',
  fontFamily: 'Inter,sans-serif',
  fontSize: 12,
  fontWeight: active ? 600 : 400,
  color: active ? '#6366f1' : '#64748b',
  background: active ? 'rgba(99,102,241,.1)' : 'transparent',
  marginBottom: 2,
})

const uploadBtnStyle: React.CSSProperties = {
  marginTop: 10,
  width: '100%',
  padding: '8px',
  borderRadius: 10,
  border: '1.5px dashed rgba(99,102,241,.35)',
  background: 'rgba(99,102,241,.04)',
  cursor: 'pointer',
  fontSize: 12,
  fontWeight: 600,
  color: '#6366f1',
  fontFamily: 'Inter,sans-serif',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  gap: 6,
}

/** Phase 29: Marks selector toggle buttons */
const marksBtnStyle = (active: boolean, marks: number | null): React.CSSProperties => ({
  padding: '4px 10px',
  borderRadius: 20,
  border: active
    ? '1.5px solid rgba(99,102,241,.6)'
    : '1.5px solid rgba(226,232,240,.9)',
  background: active
    ? 'linear-gradient(135deg, rgba(99,102,241,.16), rgba(6,182,212,.12))'
    : 'rgba(248,250,252,.8)',
  color: active ? '#4f46e5' : '#64748b',
  fontSize: 11.5,
  fontWeight: active ? 700 : 500,
  fontFamily: 'Inter,sans-serif',
  cursor: 'pointer',
  transition: 'all .15s',
  boxShadow: active ? '0 1px 6px rgba(99,102,241,.18)' : 'none',
  whiteSpace: 'nowrap' as const,
})

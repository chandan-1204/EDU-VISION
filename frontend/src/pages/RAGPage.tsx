import { useState } from 'react'
import { AppShell } from '../components/AppShell'

type NavFn = (p: string) => void

const SUBJECTS = ['All Subjects','Data Structures','DBMS','Operating Systems','Computer Networks','Software Engineering','Python Programming']
const FILTERS  = ['Notes','PDFs','Question Papers','Books','Videos']

const FILES = [
  { icon:'📄', name:'DBMS Lecture Notes Unit 3.pdf', sub:'Unit 3 · 42 pages', type:'Notes',   color:'#6366f1', size:'2.4 MB' },
  { icon:'📋', name:'VTU Question Paper 2023.pdf',    sub:'Nov 2023 · 3 hrs', type:'QP',      color:'#3b82f6', size:'1.1 MB' },
  { icon:'📚', name:'Database System Concepts.pdf',   sub:'Silberschatz · Ch 1-6', type:'Book', color:'#06b6d4', size:'8.7 MB' },
  { icon:'📝', name:'DBMS Indexing Notes.pdf',        sub:'Unit 4 · 18 pages', type:'Notes',   color:'#8b5cf6', size:'1.3 MB' },
  { icon:'📄', name:'OS Internal Marks Notes.pdf',    sub:'VTU · 6th Sem',   type:'Notes',   color:'#06b6d4', size:'3.2 MB' },
  { icon:'📋', name:'DSA Previous Year Papers.pdf',   sub:'2019–2023 Set',   type:'QP',      color:'#3b82f6', size:'4.5 MB' },
]

const SOURCES = [
  { name:'DBMS Lecture Notes Unit 3.pdf', page:'Page 12 — Hashing', icon:'📄', color:'#6366f1' },
  { name:'VTU Question Paper 2023.pdf',   page:'Page 5 — B+ Tree Q.', icon:'📋', color:'#3b82f6' },
  { name:'Database System Concepts.pdf',  page:'Page 9 — InnoDB notes', icon:'📚', color:'#06b6d4' },
]

export default function RAGPage({ onNav }: { onNav: NavFn }) {
  const [query, setQuery]         = useState('')
  const [activeFilter, setFilter] = useState('All')
  const [activeSubject, setSub]   = useState('All Subjects')
  const [activeFile, setFile]     = useState(0)
  const [searching, setSearching] = useState(false)
  const [answered, setAnswered]   = useState(true)
  const [copied, setCopied]       = useState(false)

  const handleSearch = () => {
    if (!query.trim()) return
    setSearching(true)
    setAnswered(false)
    setTimeout(() => { setSearching(false); setAnswered(true) }, 1400)
  }

  const handleCopy = () => { setCopied(true); setTimeout(() => setCopied(false), 2000) }

  const ANSWER = `A **B+ Tree** is a self-balancing tree data structure that maintains sorted data and allows sequential access, insertions, deletions, and searches in logarithmic time.\n\n**Key Properties:**\n• All data is stored in leaf nodes\n• Leaf nodes are linked as a doubly linked list\n• Internal nodes only hold keys (no data)\n• Order m: each node holds at most m-1 keys\n\n**Why DBMS uses B+ Trees:**\n1. Efficient range queries via leaf-node links\n2. Consistent O(log n) search, insert, delete\n3. High branching factor reduces tree height\n4. Disk I/O optimized — fits in single page block\n\n**Example — Inserting keys 10, 20, 5, 6, 12:**\nThe tree splits nodes when they exceed capacity and propagates keys upward to maintain balance.\n\n*This answer was generated from your uploaded DBMS Notes.*`

  return (
    <AppShell active="rag" onNav={onNav} title="RAG Assistant">
      <div style={{ display: 'grid', gridTemplateColumns: '220px 1fr 320px', gap: 16, height: 'calc(100vh - 106px)' }}>

        {/* ── LEFT: Search + Filter + Subjects ── */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14, overflow: 'hidden' }}>
          {/* Search */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 16, padding: '14px' }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 10 }}>Search Files</div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '8px 11px', borderRadius: 11, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              <input placeholder="Search notes, PDFs..." style={{ border: 'none', outline: 'none', background: 'transparent', fontSize: 12.5, color: '#374151', fontFamily: 'Inter,sans-serif', flex: 1 }} />
            </div>
          </div>

          {/* Filters */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 16, padding: '14px' }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 10 }}>File Type</div>
            {['All', ...FILTERS].map(f => (
              <button key={f} onClick={() => setFilter(f)}
                style={{ width: '100%', textAlign: 'left', padding: '8px 11px', borderRadius: 10, border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif', fontSize: 13, fontWeight: activeFilter === f ? 600 : 400, color: activeFilter === f ? '#6366f1' : '#64748b', background: activeFilter === f ? 'linear-gradient(135deg,rgba(6,182,212,.1),rgba(99,102,241,.1))' : 'transparent', marginBottom: 2, transition: 'all .15s' }}>
                {f}
              </button>
            ))}
          </div>

          {/* Subjects */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 16, padding: '14px', flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 10 }}>Subjects</div>
            <div style={{ overflowY: 'auto', flex: 1 }}>
              {SUBJECTS.map(sub => (
                <button key={sub} onClick={() => setSub(sub)}
                  style={{ width: '100%', textAlign: 'left', padding: '8px 11px', borderRadius: 10, border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif', fontSize: 13, fontWeight: activeSubject === sub ? 600 : 400, color: activeSubject === sub ? '#6366f1' : '#64748b', background: activeSubject === sub ? 'linear-gradient(135deg,rgba(6,182,212,.1),rgba(99,102,241,.1))' : 'transparent', marginBottom: 2, transition: 'all .15s', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  {sub}
                  {activeSubject === sub && (
                    <div style={{ width: 7, height: 7, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)' }} />
                  )}
                </button>
              ))}
            </div>
            {/* Upload */}
            <button style={{ marginTop: 12, width: '100%', padding: '10px', borderRadius: 11, border: '1.5px dashed rgba(99,102,241,.3)', background: 'rgba(99,102,241,.04)', cursor: 'pointer', fontSize: 12.5, fontWeight: 600, color: '#6366f1', fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 7 }}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
              Upload PDF
            </button>
          </div>
        </div>

        {/* ── CENTER: Files + Query ── */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14, overflow: 'hidden' }}>
          {/* File list */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 16, padding: '16px', flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
              <div style={{ fontSize: 13, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.3px' }}>Your Library</div>
              <span style={{ fontSize: 12, color: '#94a3b8' }}>{FILES.length} files</span>
            </div>
            <div style={{ overflowY: 'auto', flex: 1 }}>
              {FILES.map((f, i) => (
                <div key={i} onClick={() => setFile(i)}
                  style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '12px 13px', borderRadius: 13, marginBottom: 8, cursor: 'pointer', background: activeFile === i ? 'linear-gradient(135deg,rgba(6,182,212,.07),rgba(99,102,241,.07))' : 'rgba(248,250,252,.7)', border: `1.5px solid ${activeFile === i ? 'rgba(99,102,241,.25)' : 'rgba(226,232,240,.7)'}`, transition: 'all .18s' }}>
                  <div style={{ width: 40, height: 40, borderRadius: 11, background: `${f.color}18`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 20, flexShrink: 0, border: `1px solid ${f.color}33` }}>{f.icon}</div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: '#0f172a', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{f.name}</div>
                    <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 2 }}>{f.sub} · {f.size}</div>
                  </div>
                  <span style={{ fontSize: 10, fontWeight: 600, color: f.color, background: `${f.color}18`, padding: '3px 9px', borderRadius: 20, flexShrink: 0 }}>{f.type}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Query box */}
          <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 16, padding: '16px' }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 10 }}>Ask from Your Documents</div>
            <div style={{ display: 'flex', gap: 9, alignItems: 'flex-end' }}>
              <div style={{ flex: 1, display: 'flex', alignItems: 'center', gap: 9, padding: '11px 14px', borderRadius: 13, background: '#f8fafc', border: '1.5px solid rgba(226,232,240,.9)' }}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
                <input value={query} onChange={e => setQuery(e.target.value)} onKeyDown={e => e.key === 'Enter' && handleSearch()}
                  placeholder="Search your notes, syllabus, question papers..." style={{ border: 'none', outline: 'none', background: 'transparent', fontSize: 13.5, color: '#374151', fontFamily: 'Inter,sans-serif', flex: 1 }} />
              </div>
              <button onClick={handleSearch} style={{ padding: '11px 18px', borderRadius: 13, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', color: 'white', fontSize: 13, fontWeight: 600, fontFamily: 'Inter,sans-serif', whiteSpace: 'nowrap', display: 'flex', alignItems: 'center', gap: 7 }}>
                {searching
                  ? <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" style={{ animation: 'spinSlow 1s linear infinite' }}><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>
                  : <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
                }
                {searching ? 'Searching...' : 'Search'}
              </button>
            </div>
          </div>
        </div>

        {/* ── RIGHT: AI Answer + Sources ── */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14, overflow: 'hidden' }}>
          {/* AI Answer */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 16, padding: '16px', flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <div style={{ width: 28, height: 28, borderRadius: 8, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
                </div>
                <span style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>AI Answer</span>
              </div>
              <div style={{ display: 'flex', gap: 7 }}>
                <button onClick={handleCopy} style={{ padding: '5px 11px', borderRadius: 9, border: '1px solid rgba(226,232,240,.8)', background: copied ? 'rgba(34,197,94,.1)' : '#f8fafc', cursor: 'pointer', fontSize: 11.5, fontWeight: 600, color: copied ? '#16a34a' : '#64748b', fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', gap: 5, transition: 'all .2s' }}>
                  {copied
                    ? <><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M5 13l4 4L19 7"/></svg>Copied!</>
                    : <><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>Copy</>
                  }
                </button>
                <button style={{ padding: '5px 11px', borderRadius: 9, border: '1px solid rgba(226,232,240,.8)', background: '#f8fafc', cursor: 'pointer', fontSize: 11.5, fontWeight: 600, color: '#64748b', fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', gap: 5 }}>
                  <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                  Save
                </button>
              </div>
            </div>

            {searching && (
              <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 14 }}>
                <div style={{ width: 48, height: 48, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', animation: 'pulseG 1.5s ease-in-out infinite' }}>
                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
                </div>
                <div style={{ textAlign: 'center' }}>
                  <p style={{ fontSize: 14, fontWeight: 600, color: '#374151' }}>Searching your documents...</p>
                  <p style={{ fontSize: 12, color: '#94a3b8', marginTop: 4 }}>Retrieving relevant content with RAG</p>
                </div>
                <div style={{ display: 'flex', gap: 5 }}>
                  {[0,1,2].map(i => <div key={i} style={{ width: 8, height: 8, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', animation: `blink 1.2s ease-in-out ${i*.22}s infinite` }} />)}
                </div>
              </div>
            )}

            {answered && !searching && (
              <div style={{ flex: 1, overflowY: 'auto' }}>
                <div style={{ padding: '13px 14px', borderRadius: 13, background: 'linear-gradient(135deg,rgba(6,182,212,.05),rgba(99,102,241,.05))', border: '1px solid rgba(99,102,241,.12)', marginBottom: 14 }}>
                  {ANSWER.split('\n').map((line, i) => {
                    if (!line.trim()) return <br key={i} />
                    const html = line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/^\*\s/, '• ')
                    return <p key={i} style={{ fontSize: 13, color: '#374151', lineHeight: 1.72, margin: '2px 0' }} dangerouslySetInnerHTML={{ __html: html }} />
                  })}
                </div>

                {/* Diagram placeholder */}
                <div style={{ borderRadius: 13, border: '1.5px dashed rgba(99,102,241,.25)', padding: '16px', marginBottom: 14, background: 'rgba(99,102,241,.03)', textAlign: 'center' }}>
                  <svg width="100%" height="80" viewBox="0 0 300 80">
                    {/* Simple B+ tree diagram */}
                    <rect x="115" y="5" width="70" height="26" rx="6" fill="rgba(99,102,241,.15)" stroke="#6366f1" strokeWidth="1.5"/>
                    <text x="150" y="23" textAnchor="middle" fontSize="11" fill="#6366f1" fontFamily="Inter" fontWeight="600">30 | 60</text>
                    <line x1="130" y1="31" x2="60" y2="50" stroke="#06b6d4" strokeWidth="1.5"/>
                    <line x1="150" y1="31" x2="150" y2="50" stroke="#06b6d4" strokeWidth="1.5"/>
                    <line x1="170" y1="31" x2="240" y2="50" stroke="#06b6d4" strokeWidth="1.5"/>
                    {[[25,50,55,26,'10|20'],[115,50,70,26,'30|40|50'],[205,50,70,26,'60|70|80']].map(([x,y,w,h,t],i)=>(
                      <g key={i}>
                        <rect x={x} y={y} width={w} height={h} rx="5" fill="rgba(6,182,212,.12)" stroke="#06b6d4" strokeWidth="1.5"/>
                        <text x={x+w/2} y={y+18} textAnchor="middle" fontSize="10" fill="#0c4a6e" fontFamily="Inter" fontWeight="600">{t}</text>
                      </g>
                    ))}
                  </svg>
                  <p style={{ fontSize: 11, color: '#94a3b8', marginTop: 6 }}>B+ Tree Structure Diagram</p>
                </div>
              </div>
            )}

            {!answered && !searching && (
              <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 12 }}>
                <div style={{ width: 52, height: 52, borderRadius: 16, background: 'linear-gradient(135deg,rgba(6,182,212,.12),rgba(99,102,241,.12))', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 24 }}>🔍</div>
                <p style={{ fontSize: 14, color: '#64748b', textAlign: 'center', maxWidth: 220, lineHeight: 1.6 }}>Ask a question from your uploaded documents and notes</p>
              </div>
            )}
          </div>

          {/* Sources */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 16, padding: '14px' }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 10 }}>
              Sources · {SOURCES.length} documents
            </div>
            {SOURCES.map((s, i) => (
              <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '9px 11px', borderRadius: 11, background: 'rgba(248,250,252,.8)', border: `1px solid ${s.color}22`, marginBottom: i < SOURCES.length - 1 ? 7 : 0, cursor: 'pointer', transition: 'border-color .15s' }}
                onMouseEnter={e => e.currentTarget.style.borderColor = `${s.color}55`}
                onMouseLeave={e => e.currentTarget.style.borderColor = `${s.color}22`}>
                <span style={{ fontSize: 16 }}>{s.icon}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: 12, fontWeight: 600, color: '#0f172a', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{s.name}</div>
                  <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 1 }}>{s.page}</div>
                </div>
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
              </div>
            ))}
            <button style={{ width: '100%', marginTop: 10, padding: '9px', borderRadius: 11, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', color: 'white', fontSize: 12.5, fontWeight: 600, fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 7 }}>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
              Download All Sources
            </button>
          </div>
        </div>

      </div>
    </AppShell>
  )
}

import { useState, useEffect } from 'react'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'
import { ROUTES } from '../router/routes'
import { evaluateMockAnswer } from '../services/api'
import { appendEvaluation } from '../services/evalStore'
import { VTUExamPrintDocument, type GeneratedQuestion } from '../components/VTUExamPrintDocument'

type NavFn = (p: string) => void

export default function TestGeneratorPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()
  const role = user?.role || 'student'
  const storageKey = `edu_vision_testgen_state_${user?.id || 'default'}`

  // Print & PDF Export modal and options states
  const [printModalOpen, setPrintModalOpen] = useState(false)
  const [printMode, setPrintMode] = useState<'question_paper' | 'evaluated_report'>('question_paper')
  const [printOptions, setPrintOptions] = useState({
    showRuledLines: true,
    showBloomCO: true,
    showSignatures: true,
    showUsnBox: true,
  })

  // Load saved state from localStorage
  const loadSaved = () => {
    try {
      const raw = localStorage.getItem(storageKey)
      if (raw) return JSON.parse(raw)
    } catch {}
    return null
  }
  const saved = loadSaved()

  // Form states
  const [subject, setSubject] = useState<string>(saved?.subject || '')
  const [moduleUnit, setModuleUnit] = useState<string>(saved?.moduleUnit || 'All Modules')
  const [difficulty, setDifficulty] = useState<string>(saved?.difficulty || 'Medium — Applied Knowledge')
  const [qCount, setQCount] = useState<number>(saved?.qCount || 5)
  const [generating, setGenerating] = useState(false)
  const [generatedQuestions, setGeneratedQuestions] = useState<GeneratedQuestion[]>(saved?.generatedQuestions || [])
  const [studentAnswers, setStudentAnswers] = useState<Record<number, string>>(saved?.studentAnswers || {})
  const [submitted, setSubmitted] = useState<boolean>(saved?.submitted || false)

  // Timer states (Student Assessment Mode)
  const [timerDurationMin, setTimerDurationMin] = useState<number>(saved?.timerDurationMin ?? 30)
  const [timeRemaining, setTimeRemaining] = useState<number>(() => {
    if (typeof saved?.timeRemaining === 'number') {
      if (saved?.lastTickTime && !saved?.submitted && !saved?.timerPaused && (saved?.timerDurationMin ?? 30) > 0) {
        const elapsedSec = Math.floor((Date.now() - saved.lastTickTime) / 1000)
        return Math.max(0, saved.timeRemaining - elapsedSec)
      }
      return saved.timeRemaining
    }
    return (saved?.timerDurationMin ?? 30) * 60
  })
  const [timerPaused, setTimerPaused] = useState<boolean>(saved?.timerPaused || false)
  const [autoSubmitted, setAutoSubmitted] = useState<boolean>(saved?.autoSubmitted || false)
  const [timeSpentSec, setTimeSpentSec] = useState<number>(saved?.timeSpentSec || 0)

  // Sync test generator state to localStorage
  useEffect(() => {
    try {
      localStorage.setItem(
        storageKey,
        JSON.stringify({
          subject,
          moduleUnit,
          difficulty,
          qCount,
          timerDurationMin,
          timeRemaining,
          timerPaused,
          autoSubmitted,
          timeSpentSec,
          lastTickTime: Date.now(),
          generatedQuestions,
          studentAnswers,
          submitted,
        }),
      )
    } catch (e) {
      console.warn('TestGeneratorPage: Failed to write to localStorage', e)
    }
  }, [
    subject,
    moduleUnit,
    difficulty,
    qCount,
    timerDurationMin,
    timeRemaining,
    timerPaused,
    autoSubmitted,
    timeSpentSec,
    generatedQuestions,
    studentAnswers,
    submitted,
    storageKey,
  ])

  // Subject options based on branch
  const getSubjects = () => {
    if (role === 'teacher') {
      return [
        'Design & Analysis of Algorithms (21CS42)',
        'Operating Systems (21CS43)',
        'Database Management Systems (21CS44)',
        'Computer Networks (21CS45)',
        'Software Engineering (21CS46)',
      ]
    }
    if (role === 'admin' || role === 'super_admin') {
      return [
        'Institutional Standard CIE: Computer Science & Engg',
        'Institutional Standard CIE: Information Science',
        'Institutional Standard CIE: Electronics & Communication',
      ]
    }
    // Student
    return [
      'Design & Analysis of Algorithms (21CS42)',
      'Operating Systems (21CS43)',
      'Database Management Systems (21CS44)',
      'Computer Networks (21CS45)',
    ]
  }

  // Format MM:SS helper
  const formatTime = (secs: number) => {
    const mins = Math.floor(secs / 60)
    const s = secs % 60
    return `${mins.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
  }

  const handleSubmitTest = (isAuto = false) => {
    setSubmitted(true)
    setAutoSubmitted(isAuto)
    const spent = timerDurationMin > 0 ? Math.max(1, (timerDurationMin * 60) - Math.max(0, timeRemaining)) : 0
    setTimeSpentSec(spent)

    const attempts = generatedQuestions.map((q, idx) => ({
      no: idx + 1,
      question: q.question,
      student_answer: studentAnswers[q.id]?.trim() || '(No answer provided)',
      maximum_marks: q.marks,
    }))

    try {
      sessionStorage.setItem('edu_vision_active_attempts', JSON.stringify(attempts))
      sessionStorage.setItem(
        'edu_vision_active_exam_meta',
        JSON.stringify({
          subject,
          moduleUnit,
          difficulty,
          timerDurationMin,
          timeSpentSec: spent,
          autoSubmitted: isAuto,
          totalQuestions: generatedQuestions.length,
          submittedAt: new Date().toISOString(),
        }),
      )
    } catch {}

    // Immediately trigger background evaluation so attempts are saved to DB
    attempts.forEach(async (att) => {
      try {
        const res = await evaluateMockAnswer(att.question, att.maximum_marks, att.student_answer)
        if (res && typeof res.estimated_marks === 'number') {
          appendEvaluation(res, 'single')
        }
      } catch (e) {
        console.warn('Test evaluation background sync:', e)
      }
    })
  }

  // Countdown timer hook with auto-submit on time expiration
  useEffect(() => {
    if (role !== 'student') return
    if (submitted || timerPaused || timerDurationMin <= 0 || generatedQuestions.length === 0) return

    // If remaining time is already 0, immediately auto-submit
    if (timeRemaining <= 0) {
      handleSubmitTest(true)
      return
    }

    const interval = window.setInterval(() => {
      setTimeRemaining(prev => {
        if (prev <= 1) {
          clearInterval(interval)
          handleSubmitTest(true)
          return 0
        }
        return prev - 1
      })
    }, 1000)

    return () => clearInterval(interval)
  }, [role, submitted, timerPaused, timerDurationMin, generatedQuestions.length, timeRemaining])

  const handleGenerate = () => {
    if (!subject) return
    setGenerating(true)
    setSubmitted(false)
    setAutoSubmitted(false)
    setStudentAnswers({})
    if (timerDurationMin > 0) {
      setTimeRemaining(timerDurationMin * 60)
      setTimerPaused(false)
    }

    setTimeout(() => {
      setGenerating(false)
      const subjClean = subject.split('(')[0].trim()
      const mockSet: GeneratedQuestion[] = [
        {
          id: 1,
          question: `Explain the fundamental architectural principles of ${subjClean}. What are the critical design trade-offs?`,
          marks: 10,
          bloomLevel: 'L2 (Understand)',
          co: 'CO1',
          options: ['Modular Architecture & Layered Design', 'Monolithic Kernel Implementation', 'Microkernel Message Passing', 'Client-Server Remote Procedure Call'],
        },
        {
          id: 2,
          question: `Given a high-throughput transaction environment, analyze concurrency control and deadlock prevention in ${subjClean}.`,
          marks: 10,
          bloomLevel: 'L3 (Apply)',
          co: 'CO2',
          options: ['Two-Phase Locking (2PL) Protocol', 'Timestamp Ordering Algorithm', 'Multi-Version Concurrency Control (MVCC)', 'Optimistic Concurrency Control'],
        },
        {
          id: 3,
          question: `Design an optimal algorithmic strategy to optimize latency and resource utilization under ${moduleUnit}.`,
          marks: 10,
          bloomLevel: 'L4 (Analyze)',
          co: 'CO3',
        },
        {
          id: 4,
          question: `Evaluate the reliability, safety, and fault-tolerance mechanisms applicable to ${subjClean} under stress testing.`,
          marks: 10,
          bloomLevel: 'L3 (Apply)',
          co: 'CO4',
        },
        {
          id: 5,
          question: `Describe the end-to-end execution lifecycle and state transitions for processes and components in ${subjClean}.`,
          marks: 10,
          bloomLevel: 'L2 (Understand)',
          co: 'CO5',
        },
      ]
      setGeneratedQuestions(mockSet.slice(0, Math.min(qCount, 5)))
    }, 1000)
  }

  const handleResetTest = () => {
    setGeneratedQuestions([])
    setStudentAnswers({})
    setSubmitted(false)
    setAutoSubmitted(false)
    setTimeSpentSec(0)
    setTimerPaused(false)
    setTimeRemaining(timerDurationMin > 0 ? timerDurationMin * 60 : 0)
    try {
      localStorage.removeItem(storageKey)
      sessionStorage.removeItem('edu_vision_active_attempts')
      sessionStorage.removeItem('edu_vision_active_exam_meta')
    } catch {}
  }

  return (
    <AppShell active="testgen" onNav={onNav} title="Assessment & Test Generator">
      {/* ── INTERACTIVE SCREEN UI (Hidden during window.print()) ── */}
      <div className="screen-only">

        {/* Header */}
        <div style={{
          background: role === 'teacher'
            ? 'linear-gradient(135deg,#065f46 0%,#0f172a 100%)'
            : role === 'admin' || role === 'super_admin'
            ? 'linear-gradient(135deg,#1e1b4b 0%,#0f172a 100%)'
            : 'linear-gradient(135deg,#0f172a 0%,#1e1b4b 50%,#0c4a6e 100%)',
          borderRadius: 20, padding: '24px 28px', color: '#fff', marginBottom: 22,
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          boxShadow: '0 8px 30px rgba(15,23,42,.25)',
        }}>
          <div>
            <div style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 9999, background: 'rgba(255,255,255,.15)', fontSize: 11, fontWeight: 700, letterSpacing: '0.8px', color: '#38bdf8', textTransform: 'uppercase', marginBottom: 8 }}>
              {role === 'teacher' ? 'Faculty Paper Authoring Suite' : role === 'admin' || role === 'super_admin' ? 'Institutional Exam Standardization' : 'Student Practice & Self-Assessment'}
            </div>
            <h2 style={{ fontSize: 24, fontWeight: 800, margin: 0 }}>
              {role === 'teacher' ? 'Continuous Internal Evaluation (CIE) Paper Generator' : role === 'admin' || role === 'super_admin' ? 'Institutional Examination Quality & Question Bank Governance' : 'VTU Curriculum Practice Test Generator'}
            </h2>
            <div style={{ fontSize: 13, color: '#94a3b8', marginTop: 6 }}>
              {role === 'teacher'
                ? `Author VTU Scheme-compliant question papers with Bloom's Taxonomy (L1–L4) and Course Outcome mapping for ${user?.branch || 'Computer Science'}.`
                : role === 'admin' || role === 'super_admin'
                ? `Standardize institutional question papers across departments and validate Outcome-Based Education (OBE) rubrics for ${user?.college_name || 'your institution'}.`
                : `Generate personalized practice questions from your semester subjects (${user?.branch || 'CSE'} - Semester ${user?.semester || 4}).`}
            </div>
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '380px 1fr', gap: 20 }}>

          {/* Configuration Form */}
          <div style={{ background: '#fff', borderRadius: 18, border: '1px solid #e2e8f0', padding: '22px 24px', boxShadow: '0 4px 16px rgba(0,0,0,.03)' }}>
            <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', marginBottom: 18 }}>
              {role === 'teacher' ? 'Configure CIE Paper' : role === 'admin' || role === 'super_admin' ? 'Configure Exam Audit' : 'Configure Test'}
            </h3>

            {/* Subject */}
            <div style={{ marginBottom: 16 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 6 }}>Course / Subject</label>
              <select
                value={subject}
                onChange={e => setSubject(e.target.value)}
                style={{ width: '100%', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
              >
                <option value="">-- Select Subject --</option>
                {getSubjects().map((s, idx) => (
                  <option key={idx} value={s}>{s}</option>
                ))}
              </select>
            </div>

            {/* Module / Unit */}
            <div style={{ marginBottom: 16 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 6 }}>Curriculum Module / Unit</label>
              <select
                value={moduleUnit}
                onChange={e => setModuleUnit(e.target.value)}
                style={{ width: '100%', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
              >
                <option value="All Modules">All Modules (Comprehensive)</option>
                <option value="Module 1: Foundations & Architecture">Module 1: Foundations & Architecture</option>
                <option value="Module 2: Core Analysis & Logic">Module 2: Core Analysis & Logic</option>
                <option value="Module 3: Advanced Optimization">Module 3: Advanced Optimization</option>
                <option value="Module 4: Systems Integration">Module 4: Systems Integration</option>
                <option value="Module 5: Real-World Applications">Module 5: Real-World Applications</option>
              </select>
            </div>

            {/* Difficulty / Bloom Level */}
            <div style={{ marginBottom: 16 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 6 }}>
                {role === 'teacher' ? 'Target Bloom\'s Taxonomy Level' : 'Difficulty Level'}
              </label>
              <select
                value={difficulty}
                onChange={e => setDifficulty(e.target.value)}
                style={{ width: '100%', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
              >
                <option value="Balanced: L1 to L4 (VTU Scheme)">Balanced: L1 to L4 (VTU Scheme)</option>
                <option value="L1/L2: Conceptual & Recall">L1/L2: Conceptual & Recall</option>
                <option value="L3/L4: Analytical & Problem-Solving">L3/L4: Analytical & Problem-Solving</option>
              </select>
            </div>

            {/* Question Count */}
            <div style={{ marginBottom: 16 }}>
              <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 6 }}>Total Questions</label>
              <div style={{ display: 'flex', gap: 8 }}>
                {[3, 5, 10].map(cnt => (
                  <button
                    key={cnt}
                    type="button"
                    onClick={() => setQCount(cnt)}
                    style={{
                      flex: 1, padding: '8px', borderRadius: 8,
                      border: qCount === cnt ? '2px solid #6366f1' : '1px solid #e2e8f0',
                      background: qCount === cnt ? '#eff6ff' : '#f8fafc',
                      color: qCount === cnt ? '#1d4ed8' : '#475569',
                      fontWeight: 700, fontSize: 12, cursor: 'pointer',
                    }}
                  >
                    {cnt} Questions
                  </button>
                ))}
              </div>
            </div>

            {/* Exam Timer Configuration (Student Practice & CIE) */}
            {role === 'student' && (
              <div style={{ marginBottom: 20 }}>
                <label style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 6 }}>
                  <span>⏱️ Exam Timer</span>
                  <span style={{ color: timerDurationMin > 0 ? '#4f46e5' : '#64748b', fontWeight: 700, fontSize: 11.5 }}>
                    {timerDurationMin > 0 ? `${timerDurationMin} Minutes` : 'Untimed Practice'}
                  </span>
                </label>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 6 }}>
                  {[15, 30, 45, 60].map(mins => (
                    <button
                      key={mins}
                      type="button"
                      onClick={() => {
                        setTimerDurationMin(mins)
                        if (!submitted && generatedQuestions.length === 0) {
                          setTimeRemaining(mins * 60)
                        }
                      }}
                      style={{
                        padding: '7px 4px', borderRadius: 8,
                        border: timerDurationMin === mins ? '2px solid #6366f1' : '1px solid #e2e8f0',
                        background: timerDurationMin === mins ? '#eff6ff' : '#f8fafc',
                        color: timerDurationMin === mins ? '#1d4ed8' : '#475569',
                        fontWeight: 700, fontSize: 11.5, cursor: 'pointer', textAlign: 'center',
                      }}
                    >
                      {mins}m
                    </button>
                  ))}
                </div>
                <div style={{ marginTop: 6, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <button
                    type="button"
                    onClick={() => {
                      setTimerDurationMin(0)
                      setTimeRemaining(0)
                    }}
                    style={{
                      background: 'none', border: 'none', padding: 0,
                      color: timerDurationMin === 0 ? '#6366f1' : '#94a3b8',
                      fontSize: 11, fontWeight: 600, cursor: 'pointer', textDecoration: timerDurationMin === 0 ? 'underline' : 'none',
                    }}
                  >
                    {timerDurationMin === 0 ? '✓ Untimed mode active' : 'Switch to untimed mode'}
                  </button>
                  {timerDurationMin > 0 && (
                    <span style={{ fontSize: 10.5, color: '#94a3b8' }}>Auto-submits at 00:00</span>
                  )}
                </div>
              </div>
            )}

            <button
              onClick={handleGenerate}
              disabled={!subject || generating}
              style={{
                width: '100%', padding: '12px', borderRadius: 12, border: 'none',
                background: subject && !generating ? 'linear-gradient(135deg,#06b6d4,#6366f1)' : '#e2e8f0',
                color: '#fff', fontSize: 14, fontWeight: 700, cursor: subject && !generating ? 'pointer' : 'not-allowed',
                boxShadow: subject && !generating ? '0 4px 14px rgba(99,102,241,.3)' : 'none',
              }}
            >
              {generating ? 'Generating via Curriculum AI...' : role === 'teacher' ? 'Generate Official CIE Paper →' : role === 'admin' || role === 'super_admin' ? 'Generate Standardized Paper →' : 'Generate Practice Test →'}
            </button>
          </div>

          {/* Output / Preview Area */}
          <div style={{ background: '#fff', borderRadius: 18, border: '1px solid #e2e8f0', padding: '24px 28px', boxShadow: '0 4px 16px rgba(0,0,0,.03)', minHeight: 400 }}>
            {generating ? (
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', gap: 14, minHeight: 340 }}>
                <div style={{ width: 44, height: 44, borderRadius: '50%', border: '3px solid #e2e8f0', borderTopColor: '#6366f1', animation: 'spinSlow 1s linear infinite' }} />
                <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a' }}>Synthesizing VTU Syllabus & Course Outcomes...</div>
                <div style={{ fontSize: 12, color: '#94a3b8' }}>Analyzing module topics and difficulty distributions</div>
              </div>
            ) : generatedQuestions.length === 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', minHeight: 340, textAlign: 'center', color: '#94a3b8' }}>
                <div style={{ fontSize: 36, marginBottom: 10 }}>📝</div>
                <h4 style={{ fontSize: 16, fontWeight: 700, color: '#334155', margin: '0 0 6px' }}>
                  No Assessment Generated Yet
                </h4>
                <p style={{ fontSize: 13, maxWidth: 380, lineHeight: 1.5 }}>
                  Select a course and click generate to synthesize tailored questions with Bloom's Taxonomy criteria and course outcomes.
                </p>
              </div>
            ) : (
              <div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid #e2e8f0', paddingBottom: 14, marginBottom: 20 }}>
                  <div>
                    <h3 style={{ fontSize: 17, fontWeight: 800, color: '#0f172a', margin: 0 }}>{subject}</h3>
                    <div style={{ fontSize: 12, color: '#64748b', marginTop: 3 }}>
                      {moduleUnit} &bull; {difficulty} &bull; Max Marks: {generatedQuestions.length * 10}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: 8 }}>
                    <button
                      type="button"
                      onClick={handleResetTest}
                      style={{ padding: '6px 12px', borderRadius: 8, border: '1px solid #fecaca', background: '#fff1f2', fontSize: 12, fontWeight: 600, color: '#e11d48', cursor: 'pointer' }}
                    >
                      Reset Test
                    </button>
                    <button
                      type="button"
                      onClick={() => setPrintModalOpen(true)}
                      style={{
                        padding: '6px 14px',
                        borderRadius: 8,
                        border: '1.5px solid #cbd5e1',
                        background: '#ffffff',
                        fontSize: 12,
                        fontWeight: 700,
                        color: '#1e293b',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 6,
                        boxShadow: '0 2px 5px rgba(0,0,0,0.04)',
                        transition: 'all 0.15s ease',
                      }}
                      onMouseEnter={e => {
                        e.currentTarget.style.borderColor = '#6366f1'
                        e.currentTarget.style.color = '#4338ca'
                      }}
                      onMouseLeave={e => {
                        e.currentTarget.style.borderColor = '#cbd5e1'
                        e.currentTarget.style.color = '#1e293b'
                      }}
                    >
                      <span>🖨️</span> Print / Export PDF
                    </button>
                  </div>
                </div>

                {/* ── Student Live Exam Timer Header Bar ── */}
                {role === 'student' && timerDurationMin > 0 && !submitted && (
                  <div
                    style={{
                      marginBottom: 20,
                      padding: '16px 20px',
                      borderRadius: 16,
                      background: timeRemaining <= 300
                        ? 'linear-gradient(135deg, rgba(254,242,242,0.96), rgba(254,226,226,0.92))'
                        : timerPaused
                        ? 'linear-gradient(135deg, rgba(254,249,195,0.95), rgba(254,243,199,0.9))'
                        : 'linear-gradient(135deg, #0f172a 0%, #1e1b4b 60%, #0c4a6e 100%)',
                      border: timeRemaining <= 300
                        ? '1.5px solid #f87171'
                        : timerPaused
                        ? '1.5px solid #facc15'
                        : '1px solid rgba(255,255,255,0.12)',
                      color: timeRemaining <= 300 ? '#991b1b' : timerPaused ? '#854d0e' : '#ffffff',
                      boxShadow: timeRemaining <= 300
                        ? '0 6px 20px rgba(239,68,68,0.15)'
                        : '0 8px 24px rgba(15,23,42,0.18)',
                      transition: 'all 0.3s ease',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
                        <div
                          style={{
                            width: 44,
                            height: 44,
                            borderRadius: 12,
                            background: timeRemaining <= 300
                              ? 'rgba(239,68,68,0.15)'
                              : timerPaused
                              ? 'rgba(234,179,8,0.2)'
                              : 'rgba(255,255,255,0.12)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontSize: 22,
                          }}
                        >
                          {timeRemaining <= 300 ? '🔥' : timerPaused ? '⏸️' : '⏱️'}
                        </div>
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <span
                              style={{
                                fontSize: 24,
                                fontWeight: 900,
                                fontFamily: 'JetBrains Mono, Menlo, monospace',
                                letterSpacing: '0.5px',
                                color: timeRemaining <= 300
                                  ? '#dc2626'
                                  : timerPaused
                                  ? '#b45309'
                                  : '#38bdf8',
                              }}
                            >
                              {formatTime(timeRemaining)}
                            </span>
                            <span
                              style={{
                                padding: '2px 8px',
                                borderRadius: 6,
                                fontSize: 11,
                                fontWeight: 700,
                                background: timeRemaining <= 300
                                  ? '#fee2e2'
                                  : timerPaused
                                  ? '#fef3c7'
                                  : 'rgba(56,189,248,0.15)',
                                color: timeRemaining <= 300
                                  ? '#b91c1c'
                                  : timerPaused
                                  ? '#92400e'
                                  : '#7dd3fc',
                              }}
                            >
                              {timeRemaining <= 300
                                ? '⚠️ Final 5 Minutes!'
                                : timerPaused
                                ? 'Exam Paused'
                                : 'Timer Running'}
                            </span>
                          </div>
                          <div
                            style={{
                              fontSize: 11.5,
                              color: timeRemaining <= 300
                                ? '#b91c1c'
                                : timerPaused
                                ? '#a16207'
                                : 'rgba(226,232,240,0.7)',
                              marginTop: 2,
                            }}
                          >
                            Total Duration: {timerDurationMin} Minutes &bull; Auto-submits on 00:00
                          </div>
                        </div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <div
                          style={{
                            padding: '6px 12px',
                            borderRadius: 8,
                            background: timeRemaining <= 300 || timerPaused ? 'rgba(0,0,0,0.06)' : 'rgba(255,255,255,0.1)',
                            fontSize: 12,
                            fontWeight: 600,
                          }}
                        >
                          Progress: <span style={{ fontWeight: 800 }}>{generatedQuestions.filter(q => !!studentAnswers[q.id]?.trim()).length}</span> of {generatedQuestions.length} answered
                        </div>
                        <button
                          type="button"
                          onClick={() => setTimerPaused(p => !p)}
                          style={{
                            padding: '6px 12px',
                            borderRadius: 8,
                            border: '1px solid',
                            borderColor: timeRemaining <= 300 ? '#fca5a5' : timerPaused ? '#fde047' : 'rgba(255,255,255,0.25)',
                            background: timeRemaining <= 300 ? '#fff' : timerPaused ? '#fff' : 'rgba(255,255,255,0.15)',
                            color: timeRemaining <= 300 ? '#dc2626' : timerPaused ? '#854d0e' : '#fff',
                            fontSize: 12,
                            fontWeight: 700,
                            cursor: 'pointer',
                          }}
                        >
                          {timerPaused ? '▶️ Resume' : '⏸️ Pause'}
                        </button>
                      </div>
                    </div>

                    {/* Progress Bar */}
                    <div style={{ marginTop: 12, width: '100%', height: 6, borderRadius: 9999, background: timeRemaining <= 300 ? 'rgba(239,68,68,0.2)' : 'rgba(255,255,255,0.15)', overflow: 'hidden' }}>
                      <div
                        style={{
                          height: '100%',
                          width: `${(timerDurationMin * 60) > 0 ? Math.max(0, Math.min(100, (timeRemaining / (timerDurationMin * 60)) * 100)) : 100}%`,
                          background: timeRemaining <= 300
                            ? '#ef4444'
                            : timeRemaining <= 600
                            ? '#f59e0b'
                            : 'linear-gradient(90deg, #06b6d4, #22c55e)',
                          borderRadius: 9999,
                          transition: 'width 1s linear, background 0.3s ease',
                        }}
                      />
                    </div>
                  </div>
                )}

                {/* Questions List */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
                  {generatedQuestions.map((q, idx) => (
                    <div key={q.id} style={{ padding: '16px 18px', borderRadius: 14, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 8 }}>
                        <span style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>Question {idx + 1}</span>
                        <div style={{ display: 'flex', gap: 6 }}>
                          <span style={{ padding: '2px 8px', borderRadius: 6, background: '#eff6ff', color: '#2563eb', fontSize: 11, fontWeight: 700 }}>{q.bloomLevel}</span>
                          <span style={{ padding: '2px 8px', borderRadius: 6, background: '#ecfdf5', color: '#059669', fontSize: 11, fontWeight: 700 }}>{q.co}</span>
                          <span style={{ padding: '2px 8px', borderRadius: 6, background: '#f1f5f9', color: '#475569', fontSize: 11, fontWeight: 700 }}>[{q.marks} Marks]</span>
                        </div>
                      </div>

                      <p style={{ fontSize: 13.5, color: '#1e293b', lineHeight: 1.6, margin: '6px 0 12px' }}>
                        {q.question}
                      </p>

                      {/* Options or Answer Box */}
                      {q.options ? (
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                          {q.options.map((opt, optIdx) => (
                            <label
                              key={optIdx}
                              style={{
                                display: 'flex', alignItems: 'center', gap: 8, padding: '8px 12px',
                                borderRadius: 8, border: '1px solid #e2e8f0', background: '#ffffff',
                                fontSize: 12.5, color: '#334155', cursor: 'pointer',
                              }}
                            >
                              <input
                                type="radio"
                                name={`q-${q.id}`}
                                checked={studentAnswers[q.id] === opt}
                                onChange={() => setStudentAnswers(prev => ({ ...prev, [q.id]: opt }))}
                              />
                              {opt}
                            </label>
                          ))}
                        </div>
                      ) : (
                        <textarea
                          placeholder="Type your structured engineering response here..."
                          value={studentAnswers[q.id] || ''}
                          onChange={e => setStudentAnswers({ ...studentAnswers, [q.id]: e.target.value })}
                          rows={3}
                          style={{
                            width: '100%', boxSizing: 'border-box', padding: '10px', borderRadius: 8,
                            border: '1px solid #cbd5e1', background: '#ffffff', fontSize: 12.5, outline: 'none',
                          }}
                        />
                      )}
                    </div>
                  ))}
                </div>

                {role === 'student' && !submitted && (
                  <div style={{ marginTop: 20, textAlign: 'right' }}>
                    <button
                      type="button"
                      onClick={() => handleSubmitTest(false)}
                      style={{
                        padding: '10px 24px', borderRadius: 10, border: 'none',
                        background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff',
                        fontSize: 13, fontWeight: 700, cursor: 'pointer',
                        boxShadow: '0 4px 14px rgba(99,102,241,.3)',
                      }}
                    >
                      Submit Test for AI Evaluation &rarr;
                    </button>
                  </div>
                )}

                {submitted && (
                  <div
                    style={{
                      marginTop: 20,
                      padding: '18px 22px',
                      borderRadius: 16,
                      background: autoSubmitted
                        ? 'linear-gradient(135deg, #fff7ed 0%, #ffedd5 100%)'
                        : '#ecfdf5',
                      border: autoSubmitted ? '1.5px solid #fed7aa' : '1px solid #a7f3d0',
                      color: autoSubmitted ? '#9a3412' : '#065f46',
                      boxShadow: '0 4px 16px rgba(0,0,0,0.04)',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 14 }}>
                      <div>
                        <div style={{ fontSize: 15, fontWeight: 800, display: 'flex', alignItems: 'center', gap: 8 }}>
                          {autoSubmitted ? '⏱️ Time Expired — Assessment Auto-Submitted!' : '🎉 Assessment Submitted Successfully!'}
                        </div>
                        <div style={{ fontSize: 13, color: autoSubmitted ? '#c2410c' : '#047857', marginTop: 4 }}>
                          {autoSubmitted
                            ? `The timer reached 00:00. All answered responses (${generatedQuestions.filter(q => !!studentAnswers[q.id]?.trim()).length} of ${generatedQuestions.length}) were frozen and sent for AI evaluation.`
                            : `Completed in ${Math.floor(timeSpentSec / 60)}m ${timeSpentSec % 60}s (out of ${timerDurationMin}m). Responses sent for AI scoring.`}
                        </div>
                      </div>
                      <div style={{ display: 'flex', gap: 10 }}>
                        <button
                          type="button"
                          onClick={() => onNav(ROUTES.STUDENT_MOCK_RESULTS)}
                          style={{
                            padding: '9px 18px', borderRadius: 10, border: 'none',
                            background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff',
                            fontSize: 13, fontWeight: 700, cursor: 'pointer',
                            boxShadow: '0 3px 12px rgba(99,102,241,.35)',
                          }}
                        >
                          View AI Evaluation Scorecard &rarr;
                        </button>
                        <button
                          type="button"
                          onClick={handleResetTest}
                          style={{
                            padding: '9px 16px', borderRadius: 10,
                            border: `1px solid ${autoSubmitted ? '#fed7aa' : '#a7f3d0'}`,
                            background: '#fff',
                            color: autoSubmitted ? '#9a3412' : '#065f46',
                            fontSize: 13, fontWeight: 600, cursor: 'pointer',
                          }}
                        >
                          Take Another Test
                        </button>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

        </div>

      </div>

      {/* ── PRINT & PDF EXPORT MODAL & LIVE PREVIEW SUITE ── */}
      {printModalOpen && (
        <div
          className="screen-only"
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(15, 23, 42, 0.72)',
            backdropFilter: 'blur(8px)',
            zIndex: 9999,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: 20,
            overflowY: 'auto',
          }}
          onClick={() => setPrintModalOpen(false)}
        >
          <div
            style={{
              background: '#ffffff',
              borderRadius: 20,
              maxWidth: 960,
              width: '100%',
              maxHeight: '92vh',
              display: 'flex',
              flexDirection: 'column',
              boxShadow: '0 25px 60px rgba(0,0,0,0.3)',
              overflow: 'hidden',
              border: '1px solid #e2e8f0',
            }}
            onClick={e => e.stopPropagation()}
          >
            {/* Modal Top Bar */}
            <div
              style={{
                padding: '16px 24px',
                borderBottom: '1px solid #e2e8f0',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                background: '#f8fafc',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <div
                  style={{
                    width: 40,
                    height: 40,
                    borderRadius: 10,
                    background: 'linear-gradient(135deg,#06b6d4,#6366f1)',
                    color: '#fff',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: 20,
                    boxShadow: '0 4px 12px rgba(99,102,241,0.25)',
                  }}
                >
                  🖨️
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 800, color: '#0f172a' }}>
                    VTU Examination Paper &amp; PDF Export Suite
                  </h3>
                  <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>
                    Generate official autonomous examination papers, USN grid headers &amp; evaluation scorecards
                  </div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setPrintModalOpen(false)}
                style={{
                  border: 'none',
                  background: '#f1f5f9',
                  width: 32,
                  height: 32,
                  borderRadius: 8,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: '#64748b',
                  fontSize: 16,
                  fontWeight: 700,
                }}
              >
                ✕
              </button>
            </div>

            {/* Modal Body: Settings & Live Preview */}
            <div style={{ flex: 1, overflowY: 'auto', padding: '18px 24px', display: 'flex', flexDirection: 'column', gap: 16 }}>
              {/* Document Mode & Toggles Toolbar */}
              <div
                style={{
                  display: 'flex',
                  flexWrap: 'wrap',
                  gap: 14,
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '12px 18px',
                  borderRadius: 14,
                  background: '#f8fafc',
                  border: '1.5px solid #e2e8f0',
                }}
              >
                {/* Mode Selector */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <span style={{ fontSize: 12.5, fontWeight: 700, color: '#334155' }}>Format:</span>
                  <div style={{ display: 'inline-flex', background: '#e2e8f0', borderRadius: 9, padding: 3 }}>
                    <button
                      type="button"
                      onClick={() => setPrintMode('question_paper')}
                      style={{
                        padding: '6px 14px',
                        borderRadius: 7,
                        border: 'none',
                        background: printMode === 'question_paper' ? '#2563eb' : 'transparent',
                        color: printMode === 'question_paper' ? '#ffffff' : '#475569',
                        fontSize: 12,
                        fontWeight: 700,
                        cursor: 'pointer',
                        transition: 'all 0.15s ease',
                      }}
                    >
                      📄 Official Question Paper
                    </button>
                    <button
                      type="button"
                      onClick={() => setPrintMode('evaluated_report')}
                      style={{
                        padding: '6px 14px',
                        borderRadius: 7,
                        border: 'none',
                        background: printMode === 'evaluated_report' ? '#059669' : 'transparent',
                        color: printMode === 'evaluated_report' ? '#ffffff' : '#475569',
                        fontSize: 12,
                        fontWeight: 700,
                        cursor: 'pointer',
                        transition: 'all 0.15s ease',
                      }}
                    >
                      📑 Evaluated Scorecard
                    </button>
                  </div>
                </div>

                {/* Option Checkboxes */}
                <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 16, fontSize: 12, color: '#334155' }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer', userSelect: 'none' }}>
                    <input
                      type="checkbox"
                      checked={printOptions.showRuledLines}
                      onChange={e => setPrintOptions(p => ({ ...p, showRuledLines: e.target.checked }))}
                    />
                    <span style={{ fontWeight: 600 }}>Ruled Writing Space</span>
                  </label>
                  <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer', userSelect: 'none' }}>
                    <input
                      type="checkbox"
                      checked={printOptions.showBloomCO}
                      onChange={e => setPrintOptions(p => ({ ...p, showBloomCO: e.target.checked }))}
                    />
                    <span style={{ fontWeight: 600 }}>Bloom Level &amp; CO</span>
                  </label>
                  <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer', userSelect: 'none' }}>
                    <input
                      type="checkbox"
                      checked={printOptions.showSignatures}
                      onChange={e => setPrintOptions(p => ({ ...p, showSignatures: e.target.checked }))}
                    />
                    <span style={{ fontWeight: 600 }}>Faculty Signatures</span>
                  </label>
                  <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer', userSelect: 'none' }}>
                    <input
                      type="checkbox"
                      checked={printOptions.showUsnBox}
                      onChange={e => setPrintOptions(p => ({ ...p, showUsnBox: e.target.checked }))}
                    />
                    <span style={{ fontWeight: 600 }}>USN 10-Box Grid</span>
                  </label>
                </div>
              </div>

              {/* A4 Paper Live Preview Box */}
              <div
                style={{
                  background: '#64748b',
                  borderRadius: 12,
                  padding: '24px 18px',
                  overflowY: 'auto',
                  maxHeight: '52vh',
                  display: 'flex',
                  justifyContent: 'center',
                  boxShadow: 'inset 0 2px 8px rgba(0,0,0,0.2)',
                }}
              >
                <VTUExamPrintDocument
                  collegeName={user?.college_name}
                  collegeCode={user?.college_code}
                  branch={user?.branch}
                  semester={user?.semester}
                  section={user?.section}
                  studentName={user?.full_name}
                  usn={user?.usn}
                  subject={subject}
                  moduleUnit={moduleUnit}
                  difficulty={difficulty}
                  questions={generatedQuestions}
                  studentAnswers={studentAnswers}
                  mode={printMode}
                  showRuledLines={printOptions.showRuledLines}
                  showBloomCO={printOptions.showBloomCO}
                  showSignatures={printOptions.showSignatures}
                  showUsnBox={printOptions.showUsnBox}
                  isPrintPreview={true}
                />
              </div>
            </div>

            {/* Modal Footer */}
            <div
              style={{
                padding: '14px 24px',
                borderTop: '1px solid #e2e8f0',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                background: '#f8fafc',
              }}
            >
              <div style={{ fontSize: 12, color: '#64748b', display: 'flex', alignItems: 'center', gap: 6 }}>
                <span>💡</span>
                <span>
                  Tip: In the browser print dialog, choose <strong>Destination: Save as PDF</strong> for a high-res vector PDF.
                </span>
              </div>
              <div style={{ display: 'flex', gap: 10 }}>
                <button
                  type="button"
                  onClick={() => setPrintModalOpen(false)}
                  style={{
                    padding: '8px 16px',
                    borderRadius: 9,
                    border: '1px solid #cbd5e1',
                    background: '#ffffff',
                    color: '#475569',
                    fontSize: 12.5,
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  Close
                </button>
                <button
                  type="button"
                  onClick={() => window.print()}
                  style={{
                    padding: '8px 22px',
                    borderRadius: 9,
                    border: 'none',
                    background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                    color: '#ffffff',
                    fontSize: 13,
                    fontWeight: 700,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 8,
                    boxShadow: '0 4px 14px rgba(99,102,241,0.3)',
                  }}
                >
                  <span>🖨️</span> Print / Save as PDF
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ── DEDICATED PRINT-ONLY EXAM PAPER CONTAINER (Visible ONLY during window.print()) ── */}
      <div className="print-only">
        <VTUExamPrintDocument
          collegeName={user?.college_name}
          collegeCode={user?.college_code}
          branch={user?.branch}
          semester={user?.semester}
          section={user?.section}
          studentName={user?.full_name}
          usn={user?.usn}
          subject={subject}
          moduleUnit={moduleUnit}
          difficulty={difficulty}
          questions={generatedQuestions}
          studentAnswers={studentAnswers}
          mode={printMode}
          showRuledLines={printOptions.showRuledLines}
          showBloomCO={printOptions.showBloomCO}
          showSignatures={printOptions.showSignatures}
          showUsnBox={printOptions.showUsnBox}
          isPrintPreview={false}
        />
      </div>
    </AppShell>
  )
}

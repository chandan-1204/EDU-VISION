import { useState } from 'react'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'

type NavFn = (p: string) => void

interface GeneratedQuestion {
  id: number
  question: string
  options?: string[]
  marks: number
  bloomLevel: string
  co: string
}

export default function TestGeneratorPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()
  const role = user?.role || 'student'

  // Form states
  const [subject, setSubject] = useState('')
  const [moduleUnit, setModuleUnit] = useState('All Modules')
  const [difficulty, setDifficulty] = useState('Medium — Applied Knowledge')
  const [qCount, setQCount] = useState(5)
  const [generating, setGenerating] = useState(false)
  const [generatedQuestions, setGeneratedQuestions] = useState<GeneratedQuestion[]>([])
  const [studentAnswers, setStudentAnswers] = useState<Record<number, string>>({})
  const [submitted, setSubmitted] = useState(false)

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

  const handleGenerate = () => {
    if (!subject) return
    setGenerating(true)
    setGeneratedQuestions([])
    setSubmitted(false)
    setStudentAnswers({})

    setTimeout(() => {
      setGenerating(false)
      const mockSet: GeneratedQuestion[] = [
        {
          id: 1,
          question: `Explain the fundamental architectural principles of ${subject.split('(')[0].trim()}. What are the critical design trade-offs?`,
          marks: 10,
          bloomLevel: 'L2 (Understand)',
          co: 'CO1',
          options: ['Modular Architecture & Layered Design', 'Monolithic Kernel Implementation', 'Microkernel Message Passing', 'Client-Server Remote Procedure Call'],
        },
        {
          id: 2,
          question: `Given a high-throughput transaction environment, analyze concurrency control and deadlock prevention in ${subject.split('(')[0].trim()}.`,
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
      ]
      setGeneratedQuestions(mockSet.slice(0, Math.min(qCount, 5)))
    }, 1200)
  }

  return (
    <AppShell active="testgen" onNav={onNav} title="Assessment & Test Generator">
      <div>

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
                ? `Standardize institutional question papers across departments and validate Outcome-Based Education (OBE) rubrics for ${user?.college_name || 'Sampoorna Institute (SZ)'}.`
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
            <div style={{ marginBottom: 20 }}>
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
                      onClick={() => window.print()}
                      style={{ padding: '6px 12px', borderRadius: 8, border: '1px solid #e2e8f0', background: '#f8fafc', fontSize: 12, fontWeight: 600, color: '#334155', cursor: 'pointer' }}
                    >
                      🖨️ Print / Export PDF
                    </button>
                  </div>
                </div>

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
                      onClick={() => setSubmitted(true)}
                      style={{
                        padding: '10px 24px', borderRadius: 10, border: 'none',
                        background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff',
                        fontSize: 13, fontWeight: 700, cursor: 'pointer',
                      }}
                    >
                      Submit Test for AI Evaluation &rarr;
                    </button>
                  </div>
                )}

                {submitted && (
                  <div style={{ marginTop: 20, padding: '14px 18px', borderRadius: 12, background: '#ecfdf5', border: '1px solid #a7f3d0', color: '#065f46', fontSize: 13 }}>
                    🎉 <strong>Assessment Submitted!</strong> Your answers have been recorded. Evaluation metrics will be processed into your Performance Intelligence Profile.
                  </div>
                )}
              </div>
            )}
          </div>

        </div>

      </div>
    </AppShell>
  )
}

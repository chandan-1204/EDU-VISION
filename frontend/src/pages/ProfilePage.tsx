import { useState, useEffect } from 'react'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'
import {
  fetchMyPerformanceProfile,
  fetchMyActivities,
  updateMyProfile,
  type StudentPerformanceProfileResponse,
  type StudentActivityItem,
} from '../services/api'

type NavFn = (p: string) => void

export default function ProfilePage({ onNav }: { onNav: NavFn }) {
  const { user, refreshUser } = useAuth()

  // Profile and activity state
  const [profile, setProfile] = useState<StudentPerformanceProfileResponse | null>(null)
  const [activities, setActivities] = useState<StudentActivityItem[]>([])
  const [loading, setLoading] = useState(true)

  const isStudent = user?.role === 'student'

  // Edit modal state
  const [isEditOpen, setIsEditOpen] = useState(false)
  const [editName, setEditName] = useState(user?.full_name || '')
  const [editPhone, setEditPhone] = useState(user?.phone_number || '')
  const [editSemester, setEditSemester] = useState<number>(user?.semester || 4)
  const [editSection, setEditSection] = useState(user?.section || 'A')
  const [saving, setSaving] = useState(false)
  const [saveSuccess, setSaveSuccess] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  useEffect(() => {
    if (user?.full_name) setEditName(user.full_name)
    setEditPhone(user?.phone_number || '')
    if (user?.semester) setEditSemester(user.semester)
    if (user?.section) setEditSection(user.section)
  }, [user])

  useEffect(() => {
    let active = true
    if (!isStudent) {
      setProfile(null)
      setActivities([])
      setLoading(false)
      return () => { active = false }
    }
    setLoading(true)

    Promise.allSettled([
      fetchMyPerformanceProfile(),
      fetchMyActivities(),
    ]).then(([perfRes, actRes]) => {
      if (!active) return
      if (perfRes.status === 'fulfilled') {
        setProfile(perfRes.value)
      }
      if (actRes.status === 'fulfilled') {
        setActivities(actRes.value)
      }
      setLoading(false)
    })

    return () => {
      active = false
    }
  }, [isStudent])

  // Save profile edits (students may update personal contact fields only;
  // registrar-controlled branch/semester/section are immutable server-side)
  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editName.trim() || editName.trim().length < 2) {
      setErrorMessage('Full name must contain at least 2 characters.')
      return
    }

    setSaving(true)
    setErrorMessage(null)

    try {
      const payload: {
        full_name: string
        phone_number: string | null
      } = {
        full_name: editName.trim(),
        phone_number: editPhone.trim() || null,
      }
      await updateMyProfile(payload)

      await refreshUser()
      setSaveSuccess(true)
      setTimeout(() => {
        setSaveSuccess(false)
        setIsEditOpen(false)
      }, 1200)
    } catch (err: any) {
      setErrorMessage(err?.message || 'Failed to update profile. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  // Format date safely
  const formatDate = (isoString: string) => {
    try {
      const d = new Date(isoString)
      const now = new Date()
      const diffDays = Math.floor((now.getTime() - d.getTime()) / (1000 * 3600 * 24))
      if (diffDays === 0) return 'Today'
      if (diffDays === 1) return 'Yesterday'
      if (diffDays < 7) return `${diffDays} days ago`
      return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })
    } catch {
      return 'Recent'
    }
  }

  const roleLabel = (user?.role || 'student').toUpperCase()
  const pageTitle =
    user?.role === 'teacher'
      ? 'Faculty Profile'
      : user?.role === 'admin' || user?.role === 'super_admin'
      ? 'Administrator Profile'
      : 'Student Profile & Academic Progress'
  const totalAttempts = profile?.total_attempts ?? profile?.total_evaluations ?? 0
  const hasEvaluations = totalAttempts > 0
  const overallScore = profile?.overall_performance_score ?? profile?.overall_score ?? null
  const skills: Array<{ topic: string; average_score: number; proficiency_level: string }> =
    profile?.topic_performance && profile.topic_performance.length > 0
      ? profile.topic_performance.map(t => ({
          topic: t.topic,
          average_score: t.average_score ?? 0,
          proficiency_level:
            t.strength_indicator
              ? t.strength_indicator.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
              : ((t.average_score ?? 0) >= 75 ? 'Strong' : (t.average_score ?? 0) >= 50 ? 'Developing' : 'Needs Focus'),
        }))
      : (profile?.topic_breakdown ?? [])

  return (
    <AppShell active="profile" onNav={onNav} title={pageTitle}>
      <div style={{ maxWidth: 1160, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 24 }}>

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 1. PROFILE HEADER CARD                                             */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        <div style={{
          background: 'var(--bg-card, #ffffff)',
          borderRadius: 20,
          padding: '28px 32px',
          border: '1px solid var(--border-color, #e2e8f0)',
          boxShadow: '0 4px 20px rgba(0,0,0,.04)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 22,
        }}>
          {/* Avatar & Core Identity */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 22 }}>
            <div style={{
              width: 82, height: 82, borderRadius: '50%',
              background: 'linear-gradient(135deg, #06b6d4 0%, #3b82f6 50%, #6366f1 100%)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontSize: 34, color: '#ffffff', fontWeight: 700,
              boxShadow: '0 6px 20px rgba(99,102,241,.32)',
              flexShrink: 0,
            }}>
              {user?.full_name ? user.full_name.charAt(0).toUpperCase() : '👤'}
            </div>

            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <h1 style={{ fontSize: 24, fontWeight: 800, color: 'var(--text-primary, #0f172a)', margin: 0, letterSpacing: '-0.3px' }}>
                  {user?.full_name || 'Enrolled Student'}
                </h1>
                <span style={{
                  padding: '2px 9px', borderRadius: 9999,
                  background: 'rgba(99,102,241,.1)', color: '#6366f1',
                  fontSize: 11, fontWeight: 700, letterSpacing: '0.5px',
                  border: '1px solid rgba(99,102,241,.25)',
                }}>
                  {roleLabel}
                </span>
                <span style={{
                  padding: '2px 9px', borderRadius: 9999,
                  background: 'rgba(16,185,129,.1)', color: '#059669',
                  fontSize: 11, fontWeight: 700,
                  border: '1px solid rgba(16,185,129,.25)',
                }}>
                  ✓ Verified
                </span>
              </div>

              <div style={{ marginTop: 6, fontSize: 13.5, color: 'var(--text-secondary, #64748b)', display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap' }}>
                <span><strong>Branch:</strong> {user?.branch || 'Computer Science & Engineering'}</span>
                <span>•</span>
                <span><strong>Semester:</strong> {user?.semester || 4}th (Section {user?.section || 'A'})</span>
                {user?.usn && (
                  <>
                    <span>•</span>
                    <span><strong>USN:</strong> <code style={{ background: 'rgba(241,245,249,1)', padding: '1px 6px', borderRadius: 6, fontSize: 12.5, color: '#334155' }}>{user.usn}</code></span>
                  </>
                )}
              </div>

              <div style={{ marginTop: 6, fontSize: 12.5, color: 'var(--text-secondary, #64748b)' }}>
                <span>🏫 {user?.college_name || 'Affiliated Institution'}{user?.college_code ? ` (${user.college_code})` : ''}</span>
                <span style={{ marginLeft: 12 }}>✉️ {user?.email}</span>
              </div>
            </div>
          </div>

          {/* Action Button */}
          <button
            onClick={() => setIsEditOpen(true)}
            style={{
              padding: '10px 20px',
              borderRadius: 12,
              border: '1.5px solid var(--border-color, #cbd5e1)',
              background: 'var(--bg-card, #ffffff)',
              color: 'var(--text-primary, #0f172a)',
              fontSize: 13.5,
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              boxShadow: '0 2px 8px rgba(0,0,0,.03)',
              transition: 'all .2s',
            }}
            onMouseEnter={e => {
              e.currentTarget.style.borderColor = '#6366f1'
              e.currentTarget.style.color = '#6366f1'
            }}
            onMouseLeave={e => {
              e.currentTarget.style.borderColor = 'var(--border-color, #cbd5e1)'
              e.currentTarget.style.color = 'var(--text-primary, #0f172a)'
            }}
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
              <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
            </svg>
            Edit Profile
          </button>
        </div>

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 2. ACADEMIC SNAPSHOT                                               */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        <div>
          <div style={{ fontSize: 15, fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
            <span>📈</span> Academic Snapshot
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 16 }}>
            {/* Card 1: CGPA / GPA */}
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 16, padding: '20px',
              border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                <span style={{ fontSize: 12, fontWeight: 700, color: 'var(--text-secondary, #94a3b8)', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                  Cumulative CGPA
                </span>
                <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 8, background: '#f1f5f9', color: '#64748b', fontWeight: 600 }}>
                  VTU Exam Portal
                </span>
              </div>
              <div style={{ fontSize: 26, fontWeight: 800, color: 'var(--text-primary, #0f172a)' }}>
                Not available
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)', marginTop: 6 }}>
                Official University marks card synchronization pending.
              </div>
            </div>

            {/* Card 2: Attendance */}
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 16, padding: '20px',
              border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                <span style={{ fontSize: 12, fontWeight: 700, color: 'var(--text-secondary, #94a3b8)', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                  Lecture Attendance
                </span>
                <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 8, background: '#f1f5f9', color: '#64748b', fontWeight: 600 }}>
                  Campus Biometrics
                </span>
              </div>
              <div style={{ fontSize: 26, fontWeight: 800, color: 'var(--text-primary, #0f172a)' }}>
                Not available
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)', marginTop: 6 }}>
                Institutional ERP biometric sync not yet configured.
              </div>
            </div>

            {/* Card 3: Assessment Score */}
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 16, padding: '20px',
              border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                <span style={{ fontSize: 12, fontWeight: 700, color: 'var(--text-secondary, #94a3b8)', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                  Assessment Average
                </span>
                <span style={{
                  fontSize: 11, padding: '2px 8px', borderRadius: 8,
                  background: hasEvaluations ? 'rgba(16,185,129,.1)' : '#f1f5f9',
                  color: hasEvaluations ? '#059669' : '#64748b',
                  fontWeight: 600,
                }}>
                  {hasEvaluations ? 'Live Metric' : 'No Attempts'}
                </span>
              </div>
              <div style={{ fontSize: 26, fontWeight: 800, color: hasEvaluations ? '#2563eb' : 'var(--text-primary, #0f172a)' }}>
                {overallScore != null ? `${overallScore.toFixed(1)}%` : 'Not available'}
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)', marginTop: 6 }}>
                {hasEvaluations ? `${totalAttempts} evaluated practice test(s) completed.` : 'Take a mock exam to compute your diagnostic score.'}
              </div>
            </div>

            {/* Card 4: Curriculum Credits */}
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 16, padding: '20px',
              border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                <span style={{ fontSize: 12, fontWeight: 700, color: 'var(--text-secondary, #94a3b8)', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                  Curriculum Credits
                </span>
                <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 8, background: '#f1f5f9', color: '#64748b', fontWeight: 600 }}>
                  VTU 2022 Scheme
                </span>
              </div>
              <div style={{ fontSize: 26, fontWeight: 800, color: 'var(--text-primary, #0f172a)' }}>
                Not available
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)', marginTop: 6 }}>
                Degree credit audit calculation in progress.
              </div>
            </div>
          </div>
        </div>

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 3. TWO-COLUMN LAYOUT: SKILLS & ACHIEVEMENTS                        */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: 20 }}>

          {/* ── 3A. My Skills ──────────────────────────────────────────────── */}
          <div style={{
            background: 'var(--bg-card, #ffffff)',
            borderRadius: 20, padding: '26px',
            border: '1px solid var(--border-color, #e2e8f0)',
            boxShadow: '0 4px 16px rgba(0,0,0,.03)',
            display: 'flex', flexDirection: 'column',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
              <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', display: 'flex', alignItems: 'center', gap: 8 }}>
                <span>🎯</span> My Skills & Topic Proficiency
              </div>
              {skills.length > 0 && (
                <span style={{ fontSize: 11.5, color: '#6366f1', fontWeight: 600 }}>
                  {skills.length} Evaluated Topics
                </span>
              )}
            </div>

            {loading ? (
              <div style={{ padding: '36px 0', textAlign: 'center', color: '#94a3b8', fontSize: 13 }}>
                Loading topic proficiency records...
              </div>
            ) : skills.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {skills.map((s, idx) => {
                  const pct = Math.min(100, Math.max(0, s.average_score))
                  const barColor = pct >= 75 ? '#10b981' : pct >= 50 ? '#3b82f6' : '#f59e0b'
                  return (
                    <div key={idx} style={{ padding: '12px 14px', borderRadius: 12, background: 'var(--bg-card-alt, #f8fafc)', border: '1px solid var(--border-color, #e2e8f0)' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                        <span style={{ fontSize: 13.5, fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
                          {s.topic}
                        </span>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          <span style={{ fontSize: 11, fontWeight: 600, color: '#64748b' }}>
                            {s.proficiency_level}
                          </span>
                          <span style={{ fontSize: 13, fontWeight: 700, color: barColor }}>
                            {pct.toFixed(0)}%
                          </span>
                        </div>
                      </div>
                      <div style={{ width: '100%', height: 7, borderRadius: 6, background: '#e2e8f0', overflow: 'hidden' }}>
                        <div style={{ width: `${pct}%`, height: '100%', borderRadius: 6, background: barColor, transition: 'width 0.6s ease' }} />
                      </div>
                    </div>
                  )
                })}
              </div>
            ) : (
              <div style={{
                padding: '36px 20px', textAlign: 'center',
                background: 'var(--bg-card-alt, #f8fafc)', borderRadius: 16,
                border: '1px dashed var(--border-color, #cbd5e1)',
                margin: 'auto 0',
              }}>
                <div style={{ fontSize: 32, marginBottom: 10 }}>📊</div>
                <h4 style={{ fontSize: 15, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>
                  No skill data available yet.
                </h4>
                <p style={{ fontSize: 13, color: 'var(--text-secondary, #64748b)', margin: '0 auto 16px', maxWidth: 320, lineHeight: 1.5 }}>
                  Complete assessments and learning activities to build your verified skill profile.
                </p>
                <button
                  onClick={() => onNav('testgen')}
                  style={{
                    padding: '8px 18px', borderRadius: 10, border: 'none',
                    background: 'linear-gradient(135deg,#06b6d4,#6366f1)',
                    color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer',
                  }}
                >
                  Generate Practice Test →
                </button>
              </div>
            )}
          </div>

          {/* ── 3B. Achievements ────────────────────────────────────────────── */}
          <div style={{
            background: 'var(--bg-card, #ffffff)',
            borderRadius: 20, padding: '26px',
            border: '1px solid var(--border-color, #e2e8f0)',
            boxShadow: '0 4px 16px rgba(0,0,0,.03)',
            display: 'flex', flexDirection: 'column',
          }}>
            <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginBottom: 18, display: 'flex', alignItems: 'center', gap: 8 }}>
              <span>🏆</span> Verified Academic Milestones
            </div>

            {hasEvaluations ? (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12 }}>
                <div style={{ padding: '14px', borderRadius: 14, background: 'rgba(99,102,241,.06)', border: '1px solid rgba(99,102,241,.18)', display: 'flex', gap: 10, alignItems: 'center' }}>
                  <div style={{ fontSize: 24 }}>🎓</div>
                  <div>
                    <div style={{ fontSize: 13, fontWeight: 700, color: '#4338ca' }}>Accredited Identity</div>
                    <div style={{ fontSize: 11, color: '#64748b' }}>Verified VTU College Registry</div>
                  </div>
                </div>

                <div style={{ padding: '14px', borderRadius: 14, background: 'rgba(16,185,129,.06)', border: '1px solid rgba(16,185,129,.18)', display: 'flex', gap: 10, alignItems: 'center' }}>
                  <div style={{ fontSize: 24 }}>⚡</div>
                  <div>
                    <div style={{ fontSize: 13, fontWeight: 700, color: '#047857' }}>Active Assessor</div>
                    <div style={{ fontSize: 11, color: '#64748b' }}>{totalAttempts} test(s) completed</div>
                  </div>
                </div>

                <div style={{ padding: '14px', borderRadius: 14, background: 'rgba(14,165,233,.06)', border: '1px solid rgba(14,165,233,.18)', display: 'flex', gap: 10, alignItems: 'center' }}>
                  <div style={{ fontSize: 24 }}>🎯</div>
                  <div>
                    <div style={{ fontSize: 13, fontWeight: 700, color: '#0369a1' }}>Scheme Aligned</div>
                    <div style={{ fontSize: 11, color: '#64748b' }}>{profile?.scheme_alignment?.primary_scheme || 'VTU 2022'}</div>
                  </div>
                </div>

                <div style={{ padding: '14px', borderRadius: 14, background: 'rgba(245,158,11,.06)', border: '1px solid rgba(245,158,11,.18)', display: 'flex', gap: 10, alignItems: 'center' }}>
                  <div style={{ fontSize: 24 }}>🛡️</div>
                  <div>
                    <div style={{ fontSize: 13, fontWeight: 700, color: '#b45309' }}>Academic Integrity</div>
                    <div style={{ fontSize: 11, color: '#64748b' }}>Bloom's Taxonomy Compliant</div>
                  </div>
                </div>
              </div>
            ) : (
              <div style={{
                padding: '36px 20px', textAlign: 'center',
                background: 'var(--bg-card-alt, #f8fafc)', borderRadius: 16,
                border: '1px dashed var(--border-color, #cbd5e1)',
                margin: 'auto 0',
              }}>
                <div style={{ fontSize: 32, marginBottom: 10 }}>🎖️</div>
                <h4 style={{ fontSize: 15, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>
                  No achievements yet
                </h4>
                <p style={{ fontSize: 13, color: 'var(--text-secondary, #64748b)', margin: '0 auto', maxWidth: 320, lineHeight: 1.5 }}>
                  Complete mock exams, practice tests, and curriculum milestones to unlock your academic badges.
                </p>
              </div>
            )}
          </div>
        </div>

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 4. TWO-COLUMN LAYOUT: RECENT ACTIVITY & CAREER SNAPSHOT            */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: 20 }}>

          {/* ── 4A. Recent Activity ────────────────────────────────────────── */}
          <div style={{
            background: 'var(--bg-card, #ffffff)',
            borderRadius: 20, padding: '26px',
            border: '1px solid var(--border-color, #e2e8f0)',
            boxShadow: '0 4px 16px rgba(0,0,0,.03)',
            display: 'flex', flexDirection: 'column',
          }}>
            <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginBottom: 18, display: 'flex', alignItems: 'center', gap: 8 }}>
              <span>⚡</span> Recent Activity
            </div>

            {loading ? (
              <div style={{ padding: '36px 0', textAlign: 'center', color: '#94a3b8', fontSize: 13 }}>
                Loading activity log...
              </div>
            ) : activities.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {activities.map((act) => (
                  <div key={act.id} style={{
                    padding: '12px 14px', borderRadius: 12,
                    background: 'var(--bg-card-alt, #f8fafc)',
                    border: '1px solid var(--border-color, #e2e8f0)',
                    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <div style={{ width: 30, height: 30, borderRadius: 8, background: 'rgba(16,185,129,.12)', color: '#059669', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14 }}>
                        ✓
                      </div>
                      <div>
                        <div style={{ fontSize: 13.5, fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
                          {act.title}
                        </div>
                        <div style={{ fontSize: 11.5, color: '#94a3b8' }}>
                          {formatDate(act.submitted_at)}
                        </div>
                      </div>
                    </div>

                    {act.score_percentage != null && (
                      <span style={{
                        padding: '3px 9px', borderRadius: 8,
                        background: act.score_percentage >= 70 ? 'rgba(16,185,129,.1)' : 'rgba(59,130,246,.1)',
                        color: act.score_percentage >= 70 ? '#059669' : '#2563eb',
                        fontSize: 12.5, fontWeight: 700,
                      }}>
                        {act.score_percentage}%
                      </span>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div style={{
                padding: '36px 20px', textAlign: 'center',
                background: 'var(--bg-card-alt, #f8fafc)', borderRadius: 16,
                border: '1px dashed var(--border-color, #cbd5e1)',
                margin: 'auto 0',
              }}>
                <div style={{ fontSize: 32, marginBottom: 10 }}>📝</div>
                <h4 style={{ fontSize: 15, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>
                  No recent activity
                </h4>
                <p style={{ fontSize: 13, color: 'var(--text-secondary, #64748b)', margin: '0 auto', maxWidth: 320, lineHeight: 1.5 }}>
                  Your completed mock exams, evaluation attempts, and practice sessions will appear here.
                </p>
              </div>
            )}
          </div>

          {/* ── 4B. Career Snapshot ────────────────────────────────────────── */}
          <div style={{
            background: 'var(--bg-card, #ffffff)',
            borderRadius: 20, padding: '26px',
            border: '1px solid var(--border-color, #e2e8f0)',
            boxShadow: '0 4px 16px rgba(0,0,0,.03)',
            display: 'flex', flexDirection: 'column',
          }}>
            <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginBottom: 18, display: 'flex', alignItems: 'center', gap: 8 }}>
              <span>🚀</span> Career Development
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 16, flex: 1, justifyContent: 'space-between' }}>
              <div>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--text-secondary, #94a3b8)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                  Target Professional Role
                </div>
                <div style={{ fontSize: 17, fontWeight: 800, color: 'var(--text-primary, #0f172a)', marginTop: 2 }}>
                  Software Engineer / Applied Systems Developer
                </div>
                <div style={{ fontSize: 12.5, color: '#6366f1', fontWeight: 600, marginTop: 2 }}>
                  Alignd with {user?.branch || 'Computer Science & Engineering'}
                </div>
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                  <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary, #64748b)' }}>Career Readiness Index</span>
                  <span style={{ fontSize: 13, fontWeight: 800, color: hasEvaluations ? '#2563eb' : '#64748b' }}>
                    {hasEvaluations && overallScore != null ? `${overallScore.toFixed(0)}%` : 'Not computed'}
                  </span>
                </div>
                <div style={{ width: '100%', height: 8, borderRadius: 6, background: '#e2e8f0', overflow: 'hidden' }}>
                  <div style={{
                    width: hasEvaluations && overallScore != null ? `${overallScore}%` : '0%',
                    height: '100%', borderRadius: 6,
                    background: 'linear-gradient(90deg, #06b6d4, #6366f1)',
                  }} />
                </div>
              </div>

              <div style={{ padding: '14px', borderRadius: 14, background: 'var(--bg-card-alt, #f8fafc)', border: '1px solid var(--border-color, #e2e8f0)' }}>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>
                  Current Semester Focus
                </div>
                <div style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginTop: 2 }}>
                  Semester {user?.semester || 4}: Algorithms (DAA), OS, DBMS & Concurrency
                </div>
                <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)', marginTop: 4 }}>
                  Target Milestone: Pre-placement Technical Summer Internship
                </div>
              </div>

              <button
                onClick={() => onNav('career')}
                style={{
                  width: '100%', padding: '12px', borderRadius: 12, border: 'none',
                  background: 'linear-gradient(135deg,#06b6d4 0%,#3b82f6 50%,#6366f1 100%)',
                  color: '#ffffff', fontSize: 13.5, fontWeight: 700, cursor: 'pointer',
                  boxShadow: '0 4px 14px rgba(99,102,241,.3)',
                  transition: 'opacity .2s',
                }}
                onMouseEnter={e => { e.currentTarget.style.opacity = '0.92' }}
                onMouseLeave={e => { e.currentTarget.style.opacity = '1' }}
              >
                View Full 8-Semester Career Roadmap →
              </button>
            </div>
          </div>
        </div>

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 5. EDIT PROFILE MODAL                                              */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {isEditOpen && (
          <div style={{
            position: 'fixed', inset: 0,
            background: 'rgba(15,23,42,.6)', backdropFilter: 'blur(4px)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            zIndex: 1000, padding: 20,
          }}>
            <div style={{
              background: 'var(--bg-card, #ffffff)',
              borderRadius: 22, maxWidth: 520, width: '100%',
              border: '1px solid var(--border-color, #e2e8f0)',
              boxShadow: '0 20px 60px rgba(0,0,0,.25)',
              overflow: 'hidden',
              animation: 'fadeIn .2s ease',
            }}>
              {/* Modal Header */}
              <div style={{
                padding: '20px 24px', borderBottom: '1px solid var(--border-color, #e2e8f0)',
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                background: 'var(--bg-card-alt, #f8fafc)',
              }}>
                <div>
                  <h3 style={{ fontSize: 18, fontWeight: 800, color: 'var(--text-primary, #0f172a)', margin: 0 }}>
                    Edit Student Profile
                  </h3>
                  <p style={{ fontSize: 12.5, color: 'var(--text-secondary, #64748b)', margin: '3px 0 0' }}>
                    Update your personal academic details.
                  </p>
                </div>
                <button
                  onClick={() => setIsEditOpen(false)}
                  style={{ border: 'none', background: 'none', cursor: 'pointer', color: '#94a3b8', fontSize: 20 }}
                >
                  ✕
                </button>
              </div>

              {/* Form Body */}
              <form onSubmit={handleSaveProfile} style={{ padding: '24px' }}>
                {errorMessage && (
                  <div style={{
                    padding: '10px 14px', borderRadius: 10,
                    background: '#fef2f2', border: '1px solid #fecaca',
                    color: '#dc2626', fontSize: 13, marginBottom: 16,
                  }}>
                    {errorMessage}
                  </div>
                )}

                {saveSuccess && (
                  <div style={{
                    padding: '10px 14px', borderRadius: 10,
                    background: '#f0fdf4', border: '1px solid #bbf7d0',
                    color: '#16a34a', fontSize: 13, marginBottom: 16,
                    fontWeight: 600,
                  }}>
                    ✓ Profile updated successfully!
                  </div>
                )}

                <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  {/* Full Name */}
                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: 'var(--text-primary, #374151)', marginBottom: 5 }}>
                      Full Name *
                    </label>
                    <input
                      type="text"
                      value={editName}
                      onChange={e => setEditName(e.target.value)}
                      required
                      placeholder="e.g. Chandan PR"
                      style={{
                        width: '100%', padding: '10px 14px', borderRadius: 10,
                        border: '1.5px solid var(--border-color, #cbd5e1)',
                        background: 'var(--bg-card, #ffffff)', color: 'var(--text-primary, #0f172a)',
                        fontSize: 14, outline: 'none', fontFamily: 'Inter,sans-serif',
                      }}
                    />
                  </div>

                  {/* Phone Number */}
                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: 'var(--text-primary, #374151)', marginBottom: 5 }}>
                      Phone Number (Optional)
                    </label>
                    <input
                      type="tel"
                      value={editPhone}
                      onChange={e => setEditPhone(e.target.value)}
                      placeholder="e.g. +91 9876543210"
                      style={{
                        width: '100%', padding: '10px 14px', borderRadius: 10,
                        border: '1.5px solid var(--border-color, #cbd5e1)',
                        background: 'var(--bg-card, #ffffff)', color: 'var(--text-primary, #0f172a)',
                        fontSize: 14, outline: 'none', fontFamily: 'Inter,sans-serif',
                      }}
                    />
                  </div>

                  {/* Semester & Section (Read-Only — Managed by Institutional Registrar) */}
                  {isStudent && (
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                      <div>
                        <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: 'var(--text-primary, #374151)', marginBottom: 5 }}>
                          Current Semester
                        </label>
                        <input
                          type="text"
                          value={editSemester ? `${editSemester}th Semester` : 'Not assigned'}
                          readOnly
                          disabled
                          style={{
                            width: '100%', padding: '10px 12px', borderRadius: 10,
                            border: '1.5px solid var(--border-color, #e2e8f0)',
                            background: 'var(--bg-card-alt, #f1f5f9)', color: '#64748b',
                            fontSize: 14, fontFamily: 'Inter,sans-serif',
                          }}
                        />
                      </div>

                      <div>
                        <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: 'var(--text-primary, #374151)', marginBottom: 5 }}>
                          Section
                        </label>
                        <input
                          type="text"
                          value={editSection ? `Section ${editSection}` : 'Not assigned'}
                          readOnly
                          disabled
                          style={{
                            width: '100%', padding: '10px 12px', borderRadius: 10,
                            border: '1.5px solid var(--border-color, #e2e8f0)',
                            background: 'var(--bg-card-alt, #f1f5f9)', color: '#64748b',
                            fontSize: 14, fontFamily: 'Inter,sans-serif',
                          }}
                        />
                      </div>
                    </div>
                  )}

                  {/* Immutable Institutional Metadata */}
                  <div style={{
                    marginTop: 6, padding: '12px 14px', borderRadius: 12,
                    background: 'var(--bg-card-alt, #f8fafc)', border: '1px solid var(--border-color, #e2e8f0)',
                  }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', marginBottom: 4 }}>
                      🔒 Locked Institutional Records (Registrar Controlled)
                    </div>
                    <div style={{ fontSize: 12.5, color: '#475569', display: 'flex', flexDirection: 'column', gap: 2 }}>
                      <span><strong>Email:</strong> {user?.email}</span>
                      <span><strong>USN:</strong> {user?.usn || 'Not assigned'}</span>
                      <span><strong>Institution:</strong> {user?.college_name || 'Affiliated Institution'}{user?.college_code ? ` (${user.college_code})` : ''}</span>
                    </div>
                  </div>
                </div>

                {/* Form Buttons */}
                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 12, marginTop: 22 }}>
                  <button
                    type="button"
                    onClick={() => setIsEditOpen(false)}
                    style={{
                      padding: '10px 18px', borderRadius: 10,
                      border: '1.5px solid var(--border-color, #cbd5e1)',
                      background: 'transparent', color: 'var(--text-secondary, #64748b)',
                      fontSize: 13.5, fontWeight: 600, cursor: 'pointer',
                    }}
                  >
                    Cancel
                  </button>

                  <button
                    type="submit"
                    disabled={saving}
                    style={{
                      padding: '10px 22px', borderRadius: 10, border: 'none',
                      background: 'linear-gradient(135deg,#06b6d4,#6366f1)',
                      color: '#ffffff', fontSize: 13.5, fontWeight: 700, cursor: 'pointer',
                      boxShadow: '0 4px 14px rgba(99,102,241,.3)',
                      opacity: saving ? 0.7 : 1,
                    }}
                  >
                    {saving ? 'Saving...' : 'Save Changes'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

      </div>
    </AppShell>
  )
}

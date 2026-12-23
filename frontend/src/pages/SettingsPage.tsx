import { useState, useEffect } from 'react'
import { AppShell } from '../components/AppShell'
import { LanguageSelector } from '../components/LanguageSelector'
import { useAuth } from '../context/AuthContext'
import { changePassword, requestAccountDeactivation } from '../services/api'
import {
  getSettings,
  saveSettings,
  type AppSettings,
} from '../services/settingsStore'

type NavFn = (p: string) => void

export default function SettingsPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()
  const [settings, setSettings] = useState<AppSettings>(() => getSettings())

  // Save status badge
  const [saveStatus, setSaveStatus] = useState<'idle' | 'saving' | 'saved'>('idle')

  // Password modal
  const [isPasswordModalOpen, setIsPasswordModalOpen] = useState(false)
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [pwdLoading, setPwdLoading] = useState(false)
  const [pwdError, setPwdError] = useState<string | null>(null)
  const [pwdSuccess, setPwdSuccess] = useState(false)

  // Privacy Info Modal
  const [isPrivacyModalOpen, setIsPrivacyModalOpen] = useState(false)

  // Download Data Modal
  const [isDownloadModalOpen, setIsDownloadModalOpen] = useState(false)

  // Delete Account Modal
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false)
  const [deleteConfirmationInput, setDeleteConfirmationInput] = useState('')
  const [deleteLoading, setDeleteLoading] = useState(false)
  const [deleteFeedback, setDeleteFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  // Active settings tab
  const [activeTab, setActiveTab] = useState<
    'account' | 'appearance' | 'ai' | 'notifications' | 'privacy' | 'accessibility'
  >('account')

  // Handle setting updates with auto-save
  const updateSetting = <K extends keyof AppSettings>(key: K, value: AppSettings[K]) => {
    setSaveStatus('saving')
    const next = saveSettings({ [key]: value })
    setSettings(next)
    setTimeout(() => {
      setSaveStatus('saved')
      setTimeout(() => setSaveStatus('idle'), 1800)
    }, 250)
  }

  // Toggle learning methods
  const toggleLearningMethod = (method: string) => {
    const current = settings.preferredLearningMethods || []
    const updated = current.includes(method)
      ? current.filter(m => m !== method)
      : [...current, method]
    updateSetting('preferredLearningMethods', updated)
  }

  // Handle password submission
  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setPwdError(null)

    if (newPassword.length < 8) {
      setPwdError('New password must be at least 8 characters long.')
      return
    }
    if (new TextEncoder().encode(newPassword).length > 72) {
      setPwdError('New password must be at most 72 bytes long.')
      return
    }
    if (!/[A-Z]/.test(newPassword) || !/[a-z]/.test(newPassword) || !/\d/.test(newPassword) || !/[^A-Za-z0-9]/.test(newPassword)) {
      setPwdError('Password must include uppercase, lowercase, a digit, and a special character.')
      return
    }

    if (newPassword !== confirmPassword) {
      setPwdError('New passwords do not match.')
      return
    }

    setPwdLoading(true)
    try {
      await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      })
      setPwdSuccess(true)
      setTimeout(() => {
        setPwdSuccess(false)
        setIsPasswordModalOpen(false)
        setCurrentPassword('')
        setNewPassword('')
        setConfirmPassword('')
      }, 1400)
    } catch (err: any) {
      setPwdError(err?.message || 'Failed to update password. Please check your current password.')
    } finally {
      setPwdLoading(false)
    }
  }

  return (
    <AppShell active="settings" onNav={onNav} title="Application Settings & Preferences">
      <div style={{ maxWidth: 1100, margin: '0 auto' }}>

        {/* Top Header & Save Status */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
          <div>
            <h2 style={{ fontSize: 22, fontWeight: 800, color: 'var(--text-primary, #0f172a)', margin: 0, letterSpacing: '-0.3px' }}>
              System Preferences
            </h2>
            <p style={{ fontSize: 13, color: 'var(--text-secondary, #64748b)', margin: '4px 0 0' }}>
              Configure appearance, AI behaviors, alerts, and security for your EDU-VISION account.
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            {saveStatus === 'saving' && (
              <span style={{ fontSize: 12, color: '#6366f1', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 5 }}>
                <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#6366f1', display: 'inline-block', animation: 'pulseG 1s infinite' }} />
                Saving...
              </span>
            )}
            {saveStatus === 'saved' && (
              <span style={{ fontSize: 12, color: '#16a34a', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 4 }}>
                ✓ Saved to preferences
              </span>
            )}
          </div>
        </div>

        {/* Navigation Tabs */}
        <div style={{
          display: 'flex', gap: 8, overflowX: 'auto', paddingBottom: 6, marginBottom: 22,
          borderBottom: '1px solid var(--border-color, #e2e8f0)',
        }}>
          {[
            { id: 'account', label: 'Account & Security', icon: '👤' },
            { id: 'appearance', label: 'Appearance', icon: '🎨' },
            { id: 'ai', label: 'AI Preferences', icon: '🤖' },
            { id: 'notifications', label: 'Notifications', icon: '🔔' },
            { id: 'privacy', label: 'Privacy & Data', icon: '🔒' },
            { id: 'accessibility', label: 'Accessibility', icon: '👁️' },
          ].map(tab => {
            const isActive = activeTab === tab.id
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                style={{
                  padding: '9px 16px', borderRadius: 12, border: 'none',
                  background: isActive ? 'linear-gradient(135deg,rgba(6,182,212,.12),rgba(99,102,241,.12))' : 'transparent',
                  color: isActive ? '#6366f1' : 'var(--text-secondary, #64748b)',
                  fontWeight: isActive ? 700 : 500, fontSize: 13.5, cursor: 'pointer',
                  display: 'flex', alignItems: 'center', gap: 7, whiteSpace: 'nowrap',
                  borderBottom: isActive ? '2.5px solid #6366f1' : '2.5px solid transparent',
                  transition: 'all .15s',
                }}
              >
                <span>{tab.icon}</span>
                <span>{tab.label}</span>
              </button>
            )
          })}
        </div>

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 1. ACCOUNT SETTINGS                                                */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'account' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
            {/* Identity Card */}
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 18, padding: '24px',
              border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
            }}>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 16px' }}>
                Account Identity & Credentials
              </h3>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 16 }}>
                <div>
                  <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary, #94a3b8)', textTransform: 'uppercase' }}>
                    Email Address
                  </div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginTop: 4, display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span>{user?.email}</span>
                    <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 8, background: 'rgba(16,185,129,.1)', color: '#059669', fontWeight: 600 }}>
                      ✓ Verified
                    </span>
                  </div>
                </div>

                <div>
                  <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary, #94a3b8)', textTransform: 'uppercase' }}>
                    Account Role
                  </div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginTop: 4, textTransform: 'capitalize' }}>
                    {user?.role || 'student'}
                  </div>
                </div>

                <div>
                  <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary, #94a3b8)', textTransform: 'uppercase' }}>
                    Affiliated Institution
                  </div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginTop: 4 }}>
                    {user?.college_name || 'Affiliated Institution'}{user?.college_code ? ` (${user.college_code})` : ''}
                  </div>
                </div>
              </div>
            </div>

            {/* Password & Security Card */}
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 18, padding: '24px',
              border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
            }}>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 16px' }}>
                Authentication & Security
              </h3>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 14, paddingBottom: 16, borderBottom: '1px solid var(--border-color, #f1f5f9)' }}>
                <div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>
                    Account Password
                  </div>
                  <div style={{ fontSize: 12.5, color: 'var(--text-secondary, #64748b)', marginTop: 2 }}>
                    Secured using bcrypt encryption (rounds: 12).
                  </div>
                </div>

                <button
                  onClick={() => setIsPasswordModalOpen(true)}
                  style={{
                    padding: '9px 18px', borderRadius: 10,
                    border: '1.5px solid var(--border-color, #cbd5e1)',
                    background: 'var(--bg-card, #ffffff)', color: 'var(--text-primary, #0f172a)',
                    fontSize: 13, fontWeight: 600, cursor: 'pointer',
                  }}
                >
                  Change Password
                </button>
              </div>

              {/* Two-factor authentication */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 14, paddingTop: 16, paddingBottom: 16, borderBottom: '1px solid var(--border-color, #f1f5f9)' }}>
                <div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)', display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span>Two-Factor Authentication (2FA)</span>
                    <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 8, background: 'rgba(16,185,129,.1)', color: '#059669', fontWeight: 600 }}>
                      Active
                    </span>
                  </div>
                  <div style={{ fontSize: 12.5, color: 'var(--text-secondary, #64748b)', marginTop: 2 }}>
                    Institutional email OTP verification protects account authorization.
                  </div>
                </div>
              </div>

              {/* Active Session Info */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 14, paddingTop: 16 }}>
                <div>
                  <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>
                    Active Browser Session
                  </div>
                  <div style={{ fontSize: 12.5, color: 'var(--text-secondary, #64748b)', marginTop: 2 }}>
                    Token stored securely in session memory (cleared on browser close to mitigate XSS exposure).
                  </div>
                </div>
                <span style={{ fontSize: 12, color: '#10b981', fontWeight: 600 }}>
                  ● Connected
                </span>
              </div>
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 2. APPEARANCE                                                      */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'appearance' && (
          <div style={{
            background: 'var(--bg-card, #ffffff)', borderRadius: 18, padding: '24px',
            border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
          }}>
            <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 16px' }}>
              Theme & Interface Styling
            </h3>

            {/* Theme selector */}
            <div style={{ marginBottom: 24 }}>
              <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary, #374151)', marginBottom: 10 }}>
                Application Color Theme
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 12 }}>
                {[
                  { id: 'light', title: 'Light Theme', desc: 'Crisp daylight interface', icon: '☀️' },
                  { id: 'dark', title: 'Dark Theme', desc: 'Deep midnight slate mode', icon: '🌙' },
                  { id: 'system', title: 'System Default', desc: 'Match your operating system', icon: '💻' },
                ].map(t => {
                  const isSelected = settings.theme === t.id
                  return (
                    <div
                      key={t.id}
                      onClick={() => updateSetting('theme', t.id as any)}
                      style={{
                        padding: '16px', borderRadius: 14, cursor: 'pointer',
                        border: isSelected ? '2px solid #6366f1' : '1.5px solid var(--border-color, #e2e8f0)',
                        background: isSelected ? 'rgba(99,102,241,.06)' : 'var(--bg-card-alt, #f8fafc)',
                        transition: 'all .2s',
                      }}
                    >
                      <div style={{ fontSize: 24, marginBottom: 8 }}>{t.icon}</div>
                      <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>{t.title}</div>
                      <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)', marginTop: 2 }}>{t.desc}</div>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Language Selection */}
            <div style={{ marginBottom: 24, paddingTop: 18, borderTop: '1px solid var(--border-color, #f1f5f9)' }}>
              <LanguageSelector variant="card" />
            </div>

            {/* Compact mode */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: 18, borderTop: '1px solid var(--border-color, #f1f5f9)' }}>
              <div>
                <div style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>
                  Compact Interface Mode
                </div>
                <div style={{ fontSize: 12.5, color: 'var(--text-secondary, #64748b)', marginTop: 2 }}>
                  Reduces card and table padding to display more information on laptops and tablets.
                </div>
              </div>

              <input
                type="checkbox"
                checked={settings.compactMode}
                onChange={e => updateSetting('compactMode', e.target.checked)}
                style={{ width: 20, height: 20, accentColor: '#6366f1', cursor: 'pointer' }}
              />
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 3. AI PREFERENCES                                                  */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'ai' && (
          <div style={{
            background: 'var(--bg-card, #ffffff)', borderRadius: 18, padding: '24px',
            border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
            display: 'flex', flexDirection: 'column', gap: 24,
          }}>
            <div>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>
                AI Model & Pedagogical Behavior
              </h3>
              <p style={{ fontSize: 13, color: 'var(--text-secondary, #64748b)', margin: 0 }}>
                Customize how the EDU-VISION curriculum intelligence engine explains concepts and analyzes questions.
              </p>
            </div>

            {/* Response Style */}
            <div>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 700, color: 'var(--text-primary, #374151)', marginBottom: 8 }}>
                AI Response Style
              </label>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 12 }}>
                {[
                  { id: 'concise', label: 'Concise', desc: 'Direct, focused bullet points' },
                  { id: 'balanced', label: 'Balanced', desc: 'Explanations with code & examples' },
                  { id: 'detailed', label: 'Detailed', desc: 'In-depth derivation & theory' },
                ].map(opt => {
                  const isSelected = settings.aiResponseStyle === opt.id
                  return (
                    <div
                      key={opt.id}
                      onClick={() => updateSetting('aiResponseStyle', opt.id as any)}
                      style={{
                        padding: '14px', borderRadius: 12, cursor: 'pointer',
                        border: isSelected ? '2px solid #6366f1' : '1.5px solid var(--border-color, #e2e8f0)',
                        background: isSelected ? 'rgba(99,102,241,.06)' : 'var(--bg-card-alt, #f8fafc)',
                      }}
                    >
                      <div style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>● {opt.label}</div>
                      <div style={{ fontSize: 11.5, color: 'var(--text-secondary, #64748b)', marginTop: 3 }}>{opt.desc}</div>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Difficulty Level */}
            <div>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 700, color: 'var(--text-primary, #374151)', marginBottom: 8 }}>
                AI Difficulty Level
              </label>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 12 }}>
                {[
                  { id: 'beginner', label: 'Beginner', desc: 'Foundational principles & analogies' },
                  { id: 'intermediate', label: 'Intermediate', desc: 'Applied engineering & VTU syllabus' },
                  { id: 'advanced', label: 'Advanced', desc: 'Complex algorithms & edge cases' },
                ].map(opt => {
                  const isSelected = settings.aiDifficulty === opt.id
                  return (
                    <div
                      key={opt.id}
                      onClick={() => updateSetting('aiDifficulty', opt.id as any)}
                      style={{
                        padding: '14px', borderRadius: 12, cursor: 'pointer',
                        border: isSelected ? '2px solid #06b6d4' : '1.5px solid var(--border-color, #e2e8f0)',
                        background: isSelected ? 'rgba(6,182,212,.08)' : 'var(--bg-card-alt, #f8fafc)',
                      }}
                    >
                      <div style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>● {opt.label}</div>
                      <div style={{ fontSize: 11.5, color: 'var(--text-secondary, #64748b)', marginTop: 3 }}>{opt.desc}</div>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Feature Toggles */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14, paddingTop: 14, borderTop: '1px solid var(--border-color, #f1f5f9)' }}>
              {[
                { key: 'personalizedRecommendations', label: 'Personalized Recommendations', desc: 'AI recommends study steps based on identified diagnostic gaps.' },
                { key: 'aiPerformanceAnalysis', label: 'AI Performance Analysis', desc: 'Evaluate test submissions using VTU Bloom’s taxonomy scoring.' },
                { key: 'aiStudySuggestions', label: 'AI Study Suggestions', desc: 'Receive prompt reminders for high-weightage semester topics.' },
              ].map(toggle => (
                <div key={toggle.key} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <div style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>{toggle.label}</div>
                    <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)' }}>{toggle.desc}</div>
                  </div>
                  <input
                    type="checkbox"
                    checked={Boolean(settings[toggle.key as keyof AppSettings])}
                    onChange={e => updateSetting(toggle.key as any, e.target.checked)}
                    style={{ width: 19, height: 19, accentColor: '#6366f1', cursor: 'pointer' }}
                  />
                </div>
              ))}
            </div>

            {/* Preferred Learning Methods */}
            <div style={{ paddingTop: 14, borderTop: '1px solid var(--border-color, #f1f5f9)' }}>
              <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary, #374151)', marginBottom: 10 }}>
                Preferred Learning Methods (Select all that apply)
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 10 }}>
                {[
                  { id: 'examples', label: 'Real-World Examples' },
                  { id: 'practice_questions', label: 'Practice Questions & MCQs' },
                  { id: 'step_by_step', label: 'Step-by-Step Explanations' },
                  { id: 'videos', label: 'Video Lecture References' },
                  { id: 'visual', label: 'Visual Diagrams & Architectural Charts' },
                ].map(item => {
                  const isChecked = (settings.preferredLearningMethods || []).includes(item.id)
                  return (
                    <label key={item.id} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: 'var(--text-primary, #374151)', cursor: 'pointer' }}>
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => toggleLearningMethod(item.id)}
                        style={{ width: 17, height: 17, accentColor: '#6366f1' }}
                      />
                      {item.label}
                    </label>
                  )
                })}
              </div>
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 4. NOTIFICATIONS                                                   */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'notifications' && (
          <div style={{
            background: 'var(--bg-card, #ffffff)', borderRadius: 18, padding: '24px',
            border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
            display: 'flex', flexDirection: 'column', gap: 20,
          }}>
            <div>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>
                Notification Channels & Academic Alerts
              </h3>
              <p style={{ fontSize: 13, color: 'var(--text-secondary, #64748b)', margin: 0 }}>
                Configure real-time WebSocket notifications and institutional event triggers.
              </p>
            </div>

            {/* Notification Frequency */}
            <div>
              <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary, #374151)', marginBottom: 8 }}>
                Notification Preference Level
              </div>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                {[
                  { id: 'all', label: 'All Notifications' },
                  { id: 'important', label: 'Important Only (Recommended)' },
                  { id: 'minimal', label: 'Minimal / Urgent Only' },
                ].map(opt => {
                  const isSelected = settings.notificationPreference === opt.id
                  return (
                    <div
                      key={opt.id}
                      onClick={() => updateSetting('notificationPreference', opt.id as any)}
                      style={{
                        padding: '10px 16px', borderRadius: 10, cursor: 'pointer',
                        border: isSelected ? '2px solid #6366f1' : '1.5px solid var(--border-color, #e2e8f0)',
                        background: isSelected ? 'rgba(99,102,241,.06)' : 'var(--bg-card-alt, #f8fafc)',
                        fontSize: 13, fontWeight: isSelected ? 700 : 500,
                        color: isSelected ? '#6366f1' : 'var(--text-primary, #374151)',
                      }}
                    >
                      {opt.label}
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Category Toggles */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14, paddingTop: 14, borderTop: '1px solid var(--border-color, #f1f5f9)' }}>
              {[
                { key: 'academicAlerts', label: 'Academic Alerts', desc: 'Official college notifications, faculty notices, and exam schedules.' },
                { key: 'assessmentResults', label: 'Assessment Results', desc: 'Instant feedback when mock tests and evaluations are processed.' },
                { key: 'assignmentReminders', label: 'Assignment Reminders', desc: 'Coursework deadlines and internal assessment submission dates.' },
                { key: 'aiRecommendations', label: 'AI Recommendations', desc: 'New study recommendations based on diagnosed performance gaps.' },
                { key: 'careerUpdates', label: 'Career Updates', desc: 'Placement milestones, internship opportunities, and skill alerts.' },
                { key: 'learningStreak', label: 'Learning Streak', desc: 'Weekly review summary and study streak progress alerts.' },
              ].map(item => (
                <div key={item.key} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <div style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>{item.label}</div>
                    <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)' }}>{item.desc}</div>
                  </div>
                  <input
                    type="checkbox"
                    checked={Boolean(settings[item.key as keyof AppSettings])}
                    onChange={e => updateSetting(item.key as any, e.target.checked)}
                    style={{ width: 19, height: 19, accentColor: '#6366f1', cursor: 'pointer' }}
                  />
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 5. PRIVACY & DATA                                                  */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'privacy' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 18, padding: '24px',
              border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
              display: 'flex', flexDirection: 'column', gap: 16,
            }}>
              <div>
                <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>
                  Privacy Controls & Data Permissions
                </h3>
                <p style={{ fontSize: 13, color: 'var(--text-secondary, #64748b)', margin: 0 }}>
                  Manage how your academic evaluation history and profile are shared within your institution.
                </p>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {[
                  { key: 'personalizedAiAnalysis', label: 'Personalized AI Analysis', desc: 'Permit EDU-VISION to aggregate evaluation attempts into explainable learner profiles.' },
                  { key: 'useAcademicData', label: 'Use Academic Data for Recommendations', desc: 'Permit syllabus-level gap diagnosis to tailor practice quizzes.' },
                  { key: 'showProfilePublicly', label: 'Show Profile to Other Users', desc: 'Allow peers within your department cohort to see your academic achievements.' },
                  { key: 'showAchievementsPublicly', label: 'Show Achievements Publicly', desc: 'Display earned accreditation badges on department leaderboards.' },
                ].map(item => (
                  <div key={item.key} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <div style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>{item.label}</div>
                      <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)' }}>{item.desc}</div>
                    </div>
                    <input
                      type="checkbox"
                      checked={Boolean(settings[item.key as keyof AppSettings])}
                      onChange={e => updateSetting(item.key as any, e.target.checked)}
                      style={{ width: 19, height: 19, accentColor: '#6366f1', cursor: 'pointer' }}
                    />
                  </div>
                ))}
              </div>

              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', paddingTop: 14, borderTop: '1px solid var(--border-color, #f1f5f9)' }}>
                <button
                  onClick={() => setIsPrivacyModalOpen(true)}
                  style={{
                    padding: '9px 16px', borderRadius: 10,
                    border: '1.5px solid var(--border-color, #cbd5e1)',
                    background: 'var(--bg-card, #ffffff)', color: 'var(--text-primary, #0f172a)',
                    fontSize: 13, fontWeight: 600, cursor: 'pointer',
                  }}
                >
                  View Privacy Information
                </button>

                <button
                  onClick={() => setIsDownloadModalOpen(true)}
                  style={{
                    padding: '9px 16px', borderRadius: 10,
                    border: '1.5px solid var(--border-color, #cbd5e1)',
                    background: 'var(--bg-card, #ffffff)', color: 'var(--text-primary, #0f172a)',
                    fontSize: 13, fontWeight: 600, cursor: 'pointer',
                  }}
                >
                  Download My Data
                </button>
              </div>
            </div>

            {/* Danger Zone: Account Deletion */}
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 18, padding: '24px',
              border: '1.5px solid rgba(239,68,68,.3)', boxShadow: '0 2px 12px rgba(239,68,68,.04)',
            }}>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: '#dc2626', margin: '0 0 6px' }}>
                Danger Zone: Account Deactivation
              </h3>
              <p style={{ fontSize: 13, color: 'var(--text-secondary, #64748b)', margin: '0 0 16px', lineHeight: 1.5 }}>
                Deactivating your account will remove active session access. Under VTU accreditation guidelines, official academic examination records remain archived in institutional database audits.
              </p>

              <button
                onClick={() => setIsDeleteModalOpen(true)}
                style={{
                  padding: '10px 18px', borderRadius: 10, border: 'none',
                  background: '#ef4444', color: '#ffffff',
                  fontSize: 13, fontWeight: 700, cursor: 'pointer',
                }}
              >
                Request Account Deletion
              </button>
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 6. ACCESSIBILITY                                                   */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {activeTab === 'accessibility' && (
          <div style={{
            background: 'var(--bg-card, #ffffff)', borderRadius: 18, padding: '24px',
            border: '1px solid var(--border-color, #e2e8f0)', boxShadow: '0 2px 12px rgba(0,0,0,.03)',
            display: 'flex', flexDirection: 'column', gap: 20,
          }}>
            <div>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>
                Accessibility & Readability Controls
              </h3>
              <p style={{ fontSize: 13, color: 'var(--text-secondary, #64748b)', margin: 0 }}>
                Adjust visual scaling, contrast, and motion globally across the EDU-VISION platform.
              </p>
            </div>

            {/* Font Size Scaling */}
            <div>
              <div style={{ fontSize: 13, fontWeight: 700, color: 'var(--text-primary, #374151)', marginBottom: 8 }}>
                Text Font Scale
              </div>
              <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
                {[
                  { id: 'sm', label: 'A− (Compact 14px)' },
                  { id: 'base', label: 'A (Standard 16px)' },
                  { id: 'lg', label: 'A+ (Enlarged 18px)' },
                ].map(item => {
                  const isSelected = settings.fontSize === item.id
                  return (
                    <button
                      key={item.id}
                      onClick={() => updateSetting('fontSize', item.id as any)}
                      style={{
                        padding: '10px 18px', borderRadius: 10, cursor: 'pointer',
                        border: isSelected ? '2px solid #6366f1' : '1.5px solid var(--border-color, #e2e8f0)',
                        background: isSelected ? 'rgba(99,102,241,.08)' : 'var(--bg-card-alt, #f8fafc)',
                        fontSize: 13.5, fontWeight: isSelected ? 700 : 500,
                        color: isSelected ? '#6366f1' : 'var(--text-primary, #374151)',
                      }}
                    >
                      {item.label}
                    </button>
                  )
                })}
              </div>
            </div>

            {/* High Contrast & Motion */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14, paddingTop: 14, borderTop: '1px solid var(--border-color, #f1f5f9)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <div style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>High Contrast Mode</div>
                  <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)' }}>Strengthens card borders and input focus indicators for enhanced visual distinction.</div>
                </div>
                <input
                  type="checkbox"
                  checked={settings.highContrast}
                  onChange={e => updateSetting('highContrast', e.target.checked)}
                  style={{ width: 19, height: 19, accentColor: '#6366f1', cursor: 'pointer' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <div style={{ fontSize: 13.5, fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>Reduce Animations</div>
                  <div style={{ fontSize: 12, color: 'var(--text-secondary, #64748b)' }}>Disables background brain pulses and UI transitions to minimize motion sensitivity.</div>
                </div>
                <input
                  type="checkbox"
                  checked={settings.reduceAnimations}
                  onChange={e => updateSetting('reduceAnimations', e.target.checked)}
                  style={{ width: 19, height: 19, accentColor: '#6366f1', cursor: 'pointer' }}
                />
              </div>
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* MODAL: CHANGE PASSWORD                                             */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {isPasswordModalOpen && (
          <div style={{
            position: 'fixed', inset: 0,
            background: 'rgba(15,23,42,.6)', backdropFilter: 'blur(4px)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            zIndex: 1000, padding: 20,
          }}>
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 20,
              maxWidth: 460, width: '100%',
              border: '1px solid var(--border-color, #e2e8f0)',
              boxShadow: '0 20px 60px rgba(0,0,0,.25)',
              overflow: 'hidden',
            }}>
              <div style={{
                padding: '20px 24px', borderBottom: '1px solid var(--border-color, #e2e8f0)',
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                background: 'var(--bg-card-alt, #f8fafc)',
              }}>
                <h3 style={{ fontSize: 17, fontWeight: 800, color: 'var(--text-primary, #0f172a)', margin: 0 }}>
                  Change Account Password
                </h3>
                <button onClick={() => setIsPasswordModalOpen(false)} style={{ border: 'none', background: 'none', cursor: 'pointer', fontSize: 20, color: '#94a3b8' }}>
                  ✕
                </button>
              </div>

              <form onSubmit={handleChangePassword} style={{ padding: 24, display: 'flex', flexDirection: 'column', gap: 14 }}>
                {pwdError && (
                  <div style={{ padding: '10px 14px', borderRadius: 10, background: '#fef2f2', border: '1px solid #fecaca', color: '#dc2626', fontSize: 13 }}>
                    {pwdError}
                  </div>
                )}
                {pwdSuccess && (
                  <div style={{ padding: '10px 14px', borderRadius: 10, background: '#f0fdf4', border: '1px solid #bbf7d0', color: '#16a34a', fontSize: 13, fontWeight: 600 }}>
                    ✓ Password updated successfully!
                  </div>
                )}

                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: 'var(--text-primary, #374151)', marginBottom: 5 }}>
                    Current Password
                  </label>
                  <input
                    type="password"
                    value={currentPassword}
                    onChange={e => setCurrentPassword(e.target.value)}
                    required
                    style={{ width: '100%', padding: '10px 12px', borderRadius: 10, border: '1.5px solid var(--border-color, #cbd5e1)', background: 'var(--bg-card, #ffffff)', color: 'var(--text-primary, #0f172a)', fontSize: 14, outline: 'none' }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: 'var(--text-primary, #374151)', marginBottom: 5 }}>
                    New Password (Min. 8 characters)
                  </label>
                  <input
                    type="password"
                    value={newPassword}
                    onChange={e => setNewPassword(e.target.value)}
                    required
                    minLength={8}
                    style={{ width: '100%', padding: '10px 12px', borderRadius: 10, border: '1.5px solid var(--border-color, #cbd5e1)', background: 'var(--bg-card, #ffffff)', color: 'var(--text-primary, #0f172a)', fontSize: 14, outline: 'none' }}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: 'var(--text-primary, #374151)', marginBottom: 5 }}>
                    Confirm New Password
                  </label>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={e => setConfirmPassword(e.target.value)}
                    required
                    style={{ width: '100%', padding: '10px 12px', borderRadius: 10, border: '1.5px solid var(--border-color, #cbd5e1)', background: 'var(--bg-card, #ffffff)', color: 'var(--text-primary, #0f172a)', fontSize: 14, outline: 'none' }}
                  />
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 10 }}>
                  <button
                    type="button"
                    onClick={() => setIsPasswordModalOpen(false)}
                    style={{ padding: '9px 16px', borderRadius: 10, border: '1.5px solid var(--border-color, #cbd5e1)', background: 'transparent', color: 'var(--text-secondary, #64748b)', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={pwdLoading}
                    style={{ padding: '9px 20px', borderRadius: 10, border: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff', fontSize: 13, fontWeight: 700, cursor: 'pointer', opacity: pwdLoading ? 0.7 : 1 }}
                  >
                    {pwdLoading ? 'Updating...' : 'Save Password'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* MODAL: PRIVACY POLICY INFORMATION                                  */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {isPrivacyModalOpen && (
          <div style={{
            position: 'fixed', inset: 0,
            background: 'rgba(15,23,42,.6)', backdropFilter: 'blur(4px)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            zIndex: 1000, padding: 20,
          }}>
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 20,
              maxWidth: 540, width: '100%',
              border: '1px solid var(--border-color, #e2e8f0)',
              boxShadow: '0 20px 60px rgba(0,0,0,.25)',
              overflow: 'hidden',
            }}>
              <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--border-color, #e2e8f0)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'var(--bg-card-alt, #f8fafc)' }}>
                <h3 style={{ fontSize: 17, fontWeight: 800, color: 'var(--text-primary, #0f172a)', margin: 0 }}>
                  Institutional Privacy Policy
                </h3>
                <button onClick={() => setIsPrivacyModalOpen(false)} style={{ border: 'none', background: 'none', cursor: 'pointer', fontSize: 20, color: '#94a3b8' }}>
                  ✕
                </button>
              </div>
              <div style={{ padding: '24px', fontSize: 13.5, color: 'var(--text-secondary, #475569)', lineHeight: 1.6, maxHeight: '60vh', overflowY: 'auto' }}>
                <h4 style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>1. Data Storage & Multi-Tenant Isolation</h4>
                <p style={{ margin: '0 0 14px' }}>
                  All student evaluation attempts, diagnostic learning gaps, and performance profiles are strictly isolated by your affiliated institution code (e.g. <code>SZ</code>). Cross-college data leakage is blocked by row-level cryptographic access boundaries.
                </p>

                <h4 style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>2. AI Evaluation Ethics & Non-Causality</h4>
                <p style={{ margin: '0 0 14px' }}>
                  In accordance with EDU-VISION academic guidelines, score improvements following AI recommendations are treated as observational correlations. The platform does not claim causal attribution without controlled pre- and post-tests.
                </p>

                <h4 style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary, #0f172a)', margin: '0 0 6px' }}>3. Academic Record Retention</h4>
                <p style={{ margin: 0 }}>
                  VTU internal assessment records and semester CIE papers are maintained in persistent audit tables to satisfy National Board of Accreditation (NBA Criterion 3) compliance audits.
                </p>
              </div>
              <div style={{ padding: '16px 24px', borderTop: '1px solid var(--border-color, #e2e8f0)', textAlign: 'right' }}>
                <button onClick={() => setIsPrivacyModalOpen(false)} style={{ padding: '8px 18px', borderRadius: 10, border: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}>
                  Understood
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* MODAL: DOWNLOAD MY DATA (COMING SOON)                              */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {isDownloadModalOpen && (
          <div style={{
            position: 'fixed', inset: 0,
            background: 'rgba(15,23,42,.6)', backdropFilter: 'blur(4px)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            zIndex: 1000, padding: 20,
          }}>
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 20,
              maxWidth: 460, width: '100%', textAlign: 'center',
              padding: '32px 24px',
              border: '1px solid var(--border-color, #e2e8f0)',
              boxShadow: '0 20px 60px rgba(0,0,0,.25)',
            }}>
              <div style={{ fontSize: 40, marginBottom: 12 }}>📦</div>
              <h3 style={{ fontSize: 18, fontWeight: 800, color: 'var(--text-primary, #0f172a)', margin: '0 0 8px' }}>
                Download Data Archive
              </h3>
              <p style={{ fontSize: 13.5, color: 'var(--text-secondary, #64748b)', margin: '0 0 20px', lineHeight: 1.6 }}>
                Institutional academic export is currently in scheduled deployment. A consolidated ZIP archive of your test evaluations, diagnostic reports, and activity logs will be available here once approved by your college administrator.
              </p>
              <button
                onClick={() => setIsDownloadModalOpen(false)}
                style={{ padding: '9px 22px', borderRadius: 10, border: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff', fontSize: 13.5, fontWeight: 600, cursor: 'pointer' }}
              >
                Close
              </button>
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* MODAL: DELETE ACCOUNT CONFIRMATION                                 */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {isDeleteModalOpen && (
          <div style={{
            position: 'fixed', inset: 0,
            background: 'rgba(15,23,42,.6)', backdropFilter: 'blur(4px)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            zIndex: 1000, padding: 20,
          }}>
            <div style={{
              background: 'var(--bg-card, #ffffff)', borderRadius: 20,
              maxWidth: 480, width: '100%',
              border: '1.5px solid #ef4444',
              boxShadow: '0 20px 60px rgba(0,0,0,.25)',
              overflow: 'hidden',
            }}>
              <div style={{ padding: '20px 24px', background: '#fef2f2', borderBottom: '1px solid #fee2e2' }}>
                <h3 style={{ fontSize: 17, fontWeight: 800, color: '#dc2626', margin: 0 }}>
                  Confirm Account Deactivation Request
                </h3>
              </div>
              <div style={{ padding: '24px', fontSize: 13.5, color: 'var(--text-secondary, #475569)', lineHeight: 1.6 }}>
                <p style={{ margin: '0 0 12px' }}>
                  Are you sure you want to deactivate your student account (<strong>{user?.email}</strong>)?
                </p>
                <p style={{ margin: '0 0 16px', fontSize: 12.5, color: '#64748b' }}>
                  To confirm, type <strong style={{ color: '#dc2626' }}>DELETE</strong> in the box below:
                </p>
                <input
                  type="text"
                  value={deleteConfirmationInput}
                  onChange={e => setDeleteConfirmationInput(e.target.value)}
                  placeholder="Type DELETE to confirm"
                  style={{ width: '100%', padding: '10px 12px', borderRadius: 10, border: '1.5px solid var(--border-color, #cbd5e1)', background: 'var(--bg-card, #ffffff)', color: 'var(--text-primary, #0f172a)', fontSize: 14, outline: 'none' }}
                />
                {deleteFeedback && (
                  <div
                    role="alert"
                    style={{
                      marginTop: 12,
                      padding: '10px 12px',
                      borderRadius: 10,
                      fontSize: 13,
                      background: deleteFeedback.type === 'success' ? '#f0fdf4' : '#fef2f2',
                      border: `1px solid ${deleteFeedback.type === 'success' ? '#bbf7d0' : '#fecaca'}`,
                      color: deleteFeedback.type === 'success' ? '#166534' : '#b91c1c',
                    }}
                  >
                    {deleteFeedback.text}
                  </div>
                )}
              </div>
              <div style={{ padding: '16px 24px', borderTop: '1px solid var(--border-color, #e2e8f0)', display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  onClick={() => { setIsDeleteModalOpen(false); setDeleteConfirmationInput(''); setDeleteFeedback(null) }}
                  style={{ padding: '9px 16px', borderRadius: 10, border: '1.5px solid var(--border-color, #cbd5e1)', background: 'transparent', color: 'var(--text-secondary, #64748b)', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  disabled={deleteConfirmationInput !== 'DELETE' || deleteLoading}
                  onClick={async () => {
                    setDeleteLoading(true)
                    setDeleteFeedback(null)
                    try {
                      const res = await requestAccountDeactivation()
                      setDeleteFeedback({
                        type: 'success',
                        text: res.message || 'Deactivation request submitted to your institutional administrator.',
                      })
                      setDeleteConfirmationInput('')
                    } catch (err: unknown) {
                      setDeleteFeedback({
                        type: 'error',
                        text: err instanceof Error ? err.message : 'Unable to submit deactivation request.',
                      })
                    } finally {
                      setDeleteLoading(false)
                    }
                  }}
                  style={{
                    padding: '9px 20px', borderRadius: 10, border: 'none',
                    background: deleteConfirmationInput === 'DELETE' && !deleteLoading ? '#ef4444' : '#cbd5e1',
                    color: '#fff', fontSize: 13, fontWeight: 700,
                    cursor: deleteConfirmationInput === 'DELETE' && !deleteLoading ? 'pointer' : 'not-allowed',
                  }}
                >
                  {deleteLoading ? 'Submitting...' : 'Confirm Request'}
                </button>
              </div>
            </div>
          </div>
        )}

      </div>
    </AppShell>
  )
}

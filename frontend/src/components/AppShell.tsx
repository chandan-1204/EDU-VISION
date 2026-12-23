import { useEffect, useState, useRef } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Logo } from './Shared'
import { LanguageSelector } from './LanguageSelector'
import { useAuth } from '../context/AuthContext'
import {
  NotificationItem,
  getNotifications,
  getUnreadNotificationCount,
  markAllNotificationsAsRead,
  markNotificationAsRead,
} from '../services/api'
import { notificationWs } from '../services/notificationWs'
import { resolveLegacyNav, updateDocumentTitle } from '../router/navigation'

type NavFn = (p: string) => void

const NAV_ITEMS = [
  { id: 'dashboard',    label: 'Dashboard',      icon: <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg> },
  { id: 'chatbot',      label: 'AI Chatbot',     icon: <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z"/></svg> },
  { id: 'rag',          label: 'RAG Assistant',  icon: <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg> },
  { id: 'testgen',      label: 'Test Generator', icon: <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg> },
  { id: 'performance',  label: 'Performance',    icon: <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg> },
  { id: 'career',       label: 'Career Roadmap', icon: <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polygon points="3 11 22 2 13 21 11 13 3 11"/></svg> },
  { id: 'library',      label: 'My Library',     icon: <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg> },
  { id: 'profile',      label: 'Profile',        icon: <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg> },
  { id: 'settings',     label: 'Settings',       icon: <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg> },
]

export function AppShell({ children, active, onNav, title }: {
  children: React.ReactNode
  active?: string
  onNav?: NavFn
  title?: string
}) {
  const { t } = useTranslation(['navigation', 'notifications', 'common', 'auth'])
  const navigate = useNavigate()
  const location = useLocation()
  const [collapsed, setCollapsed] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)
  const [unreadCount, setUnreadCount] = useState(0)
  const [recentNotifs, setRecentNotifs] = useState<NotificationItem[]>([])
  const { user, logout } = useAuth()
  const notifRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (notifRef.current && !notifRef.current.contains(event.target as Node)) {
        setNotifOpen(false)
      }
    }
    if (notifOpen) {
      document.addEventListener('mousedown', handleClickOutside)
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
    }
  }, [notifOpen])

  const getNavLabel = (id: string, fallback: string): string => {
    switch (id) {
      case 'dashboard':
        return user?.role === 'teacher'
          ? t('navigation:teacherDashboard', 'Teacher Dashboard')
          : user?.role === 'admin' || user?.role === 'super_admin'
          ? t('navigation:adminDashboard', 'Admin Dashboard')
          : t('navigation:dashboard', fallback)
      case 'chatbot':
        return t('navigation:chatbot', fallback)
      case 'rag':
        return t('navigation:rag', fallback)
      case 'testgen':
        return t('navigation:mockExam', fallback)
      case 'performance':
        return t('navigation:performance', fallback)
      case 'career':
        return t('navigation:career', fallback)
      case 'library':
        return t('navigation:study', fallback)
      case 'profile':
        return t('navigation:profile', fallback)
      case 'settings':
        return t('navigation:settings', fallback)
      case 'admin-dashboard':
        return t('navigation:administration', fallback)
      default:
        return fallback
    }
  }

  useEffect(() => {
    if (title) {
      updateDocumentTitle(title)
    }
  }, [title])

  const handleNav = (p: string) => {
    const canonical = resolveLegacyNav(p, user?.role)
    navigate(canonical)
    if (onNav) {
      try {
        onNav(p)
      } catch {}
    }
  }

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  // Determine current active item from URL pathname or active prop
  const currentActive = (() => {
    const p = location.pathname
    if (p.includes('/performance')) return 'performance'
    if (p.includes('/study') || p.includes('/library') || p.includes('/documents')) return 'library'
    if (p.includes('/mock-exam') || p.includes('/testgen') || p.includes('/testresults')) return 'testgen'
    if (p.includes('/chatbot')) return 'chatbot'
    if (p.includes('/rag')) return 'rag'
    if (p.includes('/career')) return 'career'
    if (p.includes('/profile')) return 'profile'
    if (p.includes('/settings')) return 'settings'
    if (p.includes('/notifications')) return 'notifications'
    if (p.includes('/admin')) return 'admin-dashboard'
    if (p.includes('/dashboard')) return 'dashboard'
    return active || 'dashboard'
  })()

  useEffect(() => {
    if (!user) return

    // Baseline unread count query
    getUnreadNotificationCount()
      .then(res => setUnreadCount(res.unread_count))
      .catch(() => {})

    // Real-time WebSocket event listener
    const unsubWs = notificationWs.subscribe(event => {
      if (event.type === 'INITIAL_SYNC' || event.type === 'UNREAD_COUNT_SYNC') {
        setUnreadCount(event.unread_count)
      } else if (event.type === 'NEW_NOTIFICATION') {
        setUnreadCount(event.unread_count)
        setRecentNotifs(prev => [
          event.notification,
          ...prev.filter(n => n.id !== event.notification.id),
        ].slice(0, 6))
      }
    })

    // On reconnect: sync missed notifications
    const unsubReconnect = notificationWs.onReconnect(() => {
      getUnreadNotificationCount()
        .then(res => setUnreadCount(res.unread_count))
        .catch(() => {})
      getNotifications({ limit: 6 })
        .then(res => setRecentNotifs(res))
        .catch(() => {})
    })

    return () => {
      unsubWs()
      unsubReconnect()
    }
  }, [user])

  useEffect(() => {
    if (!notifOpen || !user) return
    getNotifications({ limit: 6 })
      .then(res => setRecentNotifs(res))
      .catch(() => {})
  }, [notifOpen, user])

  const handleMarkAllRead = async () => {
    try {
      await markAllNotificationsAsRead()
      setUnreadCount(0)
      setRecentNotifs(prev => prev.map(n => ({ ...n, is_read: true })))
    } catch {}
  }

  const handleItemClick = async (item: NotificationItem) => {
    if (!item.is_read) {
      markNotificationAsRead(item.id).catch(() => {})
      setUnreadCount(prev => Math.max(0, prev - 1))
      setRecentNotifs(prev => prev.map(n => (n.id === item.id ? { ...n, is_read: true } : n)))
    }
    setNotifOpen(false)
    const t = item.notification_type.toUpperCase()
    if (t === 'LEARNING_GAP' || t === 'RECOMMENDATION' || t === 'STUDENT_PERFORMANCE') {
      if (user?.role === 'student') {
        handleNav('performance')
        return
      }
      if (user?.role === 'teacher') {
        handleNav('dashboard')
        return
      }
    } else if (t === 'FACULTY_ATTENTION' || t === 'INTERVENTION' || t === 'INTERVENTION_OUTCOME') {
      handleNav('dashboard')
      return
    } else if (t === 'SYSTEM' || t === 'ACADEMIC_REMINDER') {
      if (user?.role === 'admin' || user?.role === 'super_admin') {
        handleNav('admin-dashboard')
        return
      }
    }
    handleNav('notifications')
  }

  return (
    <div className="app-shell-root" style={{ display: 'flex', height: '100vh', fontFamily: 'Inter,sans-serif', background: 'var(--bg-app, #f0f4ff)', overflow: 'hidden' }}>

      {/* ── SIDEBAR ── */}
      <aside className="app-shell-aside print-hide" style={{ width: collapsed ? 68 : 232, flexShrink: 0, background: 'var(--bg-card, #fff)', borderRight: '1px solid var(--border-color, rgba(226,232,240,.8))', display: 'flex', flexDirection: 'column', transition: 'width .25s cubic-bezier(.4,0,.2,1)', overflow: 'hidden' }}>
        {/* Logo */}
        <div style={{ padding: collapsed ? '18px 0' : '18px 16px', display: 'flex', alignItems: 'center', justifyContent: collapsed ? 'center' : 'space-between', borderBottom: '1px solid rgba(226,232,240,.6)', flexShrink: 0 }}>
          {!collapsed && <Logo />}
          {collapsed && (
            <img
              src="/edu_vision_icon.png"
              alt="EDU VISION"
              style={{ width: 34, height: 34, objectFit: 'contain', borderRadius: 8, filter: 'drop-shadow(0 2px 6px rgba(6,182,212,.35))' }}
            />
          )}

          <button onClick={() => setCollapsed(!collapsed)} style={{ border: 'none', background: 'none', cursor: 'pointer', color: '#94a3b8', display: 'flex', padding: 4, borderRadius: 7, flexShrink: 0 }}>
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              {collapsed ? <path d="M9 18l6-6-6-6"/> : <path d="M15 18l-6-6 6-6"/>}
            </svg>
          </button>
        </div>

        {/* Nav items */}
        <nav style={{ flex: 1, overflowY: 'auto', padding: '10px 8px' }}>
          {[
            ...NAV_ITEMS.slice(0, 1),
            ...((user?.role === 'admin' || user?.role === 'super_admin') ? [{
              id: 'admin-dashboard',
              label: 'Administration',
              icon: (
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                </svg>
              )
            }] : []),
            ...NAV_ITEMS.slice(1),
          ].map(item => {
            const isActive = currentActive === item.id
            const displayLabel = getNavLabel(item.id, item.label)
            return (
              <button key={item.id} onClick={() => handleNav(item.id)}
                title={collapsed ? displayLabel : undefined}
                style={{ width: '100%', display: 'flex', alignItems: 'center', gap: 11, padding: collapsed ? '10px 0' : '10px 12px', justifyContent: collapsed ? 'center' : 'flex-start', borderRadius: 11, border: 'none', cursor: 'pointer', marginBottom: 3, fontFamily: 'Inter,sans-serif', fontSize: 13.5, fontWeight: isActive ? 600 : 500, transition: 'all .18s', background: isActive ? 'linear-gradient(135deg,rgba(6,182,212,.1),rgba(99,102,241,.1))' : 'transparent', color: isActive ? '#6366f1' : '#64748b', borderLeft: isActive && !collapsed ? '3px solid #6366f1' : '3px solid transparent' }}
                onMouseEnter={e => { if (!isActive) { e.currentTarget.style.background = 'rgba(248,250,252,1)'; e.currentTarget.style.color = '#374151' } }}
                onMouseLeave={e => { if (!isActive) { e.currentTarget.style.background = 'transparent'; e.currentTarget.style.color = '#64748b' } }}>
                <span style={{ flexShrink: 0, opacity: isActive ? 1 : 0.75 }}>{item.icon}</span>
                {!collapsed && <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{displayLabel}</span>}
              </button>
            )
          })}
        </nav>

        {/* User + Logout */}
        <div style={{ padding: collapsed ? '12px 0' : '12px 10px', borderTop: '1px solid rgba(226,232,240,.6)', flexShrink: 0, display: 'flex', flexDirection: 'column', gap: 6, alignItems: collapsed ? 'center' : 'flex-start' }}>
          {collapsed ? (
            <button
              onClick={handleLogout}
              title="Logout"
              style={{ width: 36, height: 36, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 15 }}
            >👤</button>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', gap: 9, padding: '9px 10px', borderRadius: 11, background: '#f8fafc', border: '1px solid #e2e8f0', width: '100%' }}>
              <div style={{ width: 32, height: 32, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14, flexShrink: 0 }}>👤</div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontSize: 12.5, fontWeight: 600, color: '#0f172a', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{user?.full_name ?? '—'}</div>
                <div style={{ fontSize: 11, color: '#94a3b8', textTransform: 'capitalize' }}>{user?.role ?? 'guest'}</div>
              </div>
              <button
                onClick={handleLogout}
                title="Logout"
                style={{ border: 'none', background: 'none', cursor: 'pointer', color: '#94a3b8', padding: 4, borderRadius: 7, display: 'flex', flexShrink: 0 }}
                onMouseEnter={e => { (e.currentTarget as HTMLButtonElement).style.color = '#ef4444' }}
                onMouseLeave={e => { (e.currentTarget as HTMLButtonElement).style.color = '#94a3b8' }}
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
              </button>
            </div>
          )}
        </div>
      </aside>

      {/* ── MAIN ── */}
      <div className="app-shell-content" style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden', minWidth: 0 }}>
        {/* Top bar */}
        <header className="app-shell-header print-hide" style={{
          height: 60,
          background: 'rgba(255,255,255,.94)',
          backdropFilter: 'blur(20px)',
          borderBottom: '1px solid rgba(226,232,240,.7)',
          display: 'flex',
          alignItems: 'center',
          gap: 14,
          padding: '0 24px',
          flexShrink: 0,
          position: 'relative',
          zIndex: 1000,
        }}>
          <div style={{ flex: 1, display: 'flex', alignItems: 'center', gap: 10 }}>
            {title && <h1 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', whiteSpace: 'nowrap' }}>{title}</h1>}
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '7px 13px', borderRadius: 11, background: '#f8fafc', border: '1px solid #e2e8f0', maxWidth: 340, flex: 1 }}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              <input placeholder={t('common:search', 'Search anything...')} style={{ border: 'none', outline: 'none', background: 'transparent', fontSize: 13.5, color: '#374151', fontFamily: 'Inter,sans-serif', flex: 1 }} />
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            {/* Language Selector */}
            <LanguageSelector variant="compact" />

            {/* Notifs */}
            <div ref={notifRef} style={{ position: 'relative', zIndex: 1001 }}>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation()
                  setNotifOpen(!notifOpen)
                }}
                title={t('notifications:title', 'Notifications & Academic Alerts')}
                aria-label={t('notifications:title', 'Notifications & Academic Alerts')}
                style={{
                  width: 38,
                  height: 38,
                  borderRadius: 11,
                  border: '1.5px solid #e2e8f0',
                  background: notifOpen ? '#f1f5f9' : '#f8fafc',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: notifOpen ? '#4f46e5' : '#64748b',
                  position: 'relative',
                  transition: 'all 0.15s ease',
                }}
              >
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
                  <path d="M13.73 21a2 2 0 0 1-3.46 0" />
                </svg>
                {unreadCount > 0 && (
                  <div
                    style={{
                      position: 'absolute',
                      top: -3,
                      right: -3,
                      minWidth: 18,
                      height: 18,
                      borderRadius: 9,
                      background: '#ef4444',
                      color: '#ffffff',
                      fontSize: 10.5,
                      fontWeight: 700,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      padding: '0 4px',
                      border: '2px solid white',
                      boxShadow: '0 2px 6px rgba(239,68,68,.35)',
                    }}
                  >
                    {unreadCount > 99 ? '99+' : unreadCount}
                  </div>
                )}
              </button>

              {notifOpen && (
                <div
                  style={{
                    position: 'absolute',
                    top: 48,
                    right: 0,
                    width: 360,
                    background: '#ffffff',
                    borderRadius: 16,
                    border: '1px solid #cbd5e1',
                    boxShadow: '0 20px 50px rgba(0,0,0,.22), 0 4px 14px rgba(0,0,0,.08)',
                    zIndex: 10000,
                    overflow: 'hidden',
                    animation: 'fadeIn .18s ease',
                  }}
                >
                  <div
                    style={{
                      padding: '13px 18px',
                      borderBottom: '1px solid #e2e8f0',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      background: '#f8fafc',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                      <span style={{ fontSize: 13.5, fontWeight: 700, color: '#0f172a' }}>{t('notifications:title', 'Academic Alerts')}</span>
                      {unreadCount > 0 && (
                        <span style={{ fontSize: 11, background: '#fee2e2', color: '#ef4444', fontWeight: 700, padding: '1.5px 7px', borderRadius: 10 }}>
                          {unreadCount}
                        </span>
                      )}
                    </div>
                    {unreadCount > 0 && (
                      <span
                        onClick={handleMarkAllRead}
                        style={{ fontSize: 11.5, color: '#6366f1', fontWeight: 600, cursor: 'pointer' }}
                      >
                        {t('notifications:markAllRead', 'Mark all read')}
                      </span>
                    )}
                  </div>

                  {recentNotifs.length === 0 ? (
                    <div style={{ padding: '30px 18px', textAlign: 'center', color: '#94a3b8', fontSize: 13 }}>
                      {t('notifications:empty', '🎉 All caught up! No notifications.')}
                    </div>
                  ) : (
                    <div style={{ maxHeight: 340, overflowY: 'auto' }}>
                      {recentNotifs.map(n => (
                        <div
                          key={n.id}
                          onClick={() => handleItemClick(n)}
                          style={{
                            padding: '12px 16px',
                            display: 'flex',
                            gap: 12,
                            alignItems: 'flex-start',
                            borderBottom: '1px solid #f1f5f9',
                            background: n.is_read ? '#ffffff' : 'rgba(99,102,241,.05)',
                            cursor: 'pointer',
                            transition: 'background 0.15s ease',
                          }}
                          onMouseEnter={e => {
                            e.currentTarget.style.background = '#f8fafc'
                          }}
                          onMouseLeave={e => {
                            e.currentTarget.style.background = n.is_read ? '#ffffff' : 'rgba(99,102,241,.05)'
                          }}
                        >
                          <span style={{ fontSize: 20, marginTop: 1, flexShrink: 0 }}>
                            {n.notification_type === 'LEARNING_GAP' ? '🧠' : n.notification_type === 'RECOMMENDATION' ? '💡' : n.severity === 'HIGH' ? '⚠️' : '🔔'}
                          </span>
                          <div style={{ flex: 1, minWidth: 0 }}>
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
                              <div style={{ fontSize: 13, fontWeight: n.is_read ? 600 : 700, color: '#0f172a', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                {n.title}
                              </div>
                              {!n.is_read && (
                                <span style={{ fontSize: 10, padding: '1px 6px', borderRadius: 999, background: '#fee2e2', color: '#ef4444', fontWeight: 700, flexShrink: 0 }}>
                                  NEW
                                </span>
                              )}
                            </div>
                            <div style={{ fontSize: 12, color: '#475569', marginTop: 3, display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden', lineHeight: 1.4 }}>
                              {n.message}
                            </div>
                            <div style={{ fontSize: 10.5, color: '#94a3b8', marginTop: 4 }}>
                              {n.created_at ? new Date(n.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Recent'}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  <div
                    onClick={() => {
                      setNotifOpen(false)
                      handleNav('notifications')
                    }}
                    style={{
                      padding: '11px 16px',
                      background: '#f8fafc',
                      borderTop: '1px solid #e2e8f0',
                      textAlign: 'center',
                      fontSize: 12.5,
                      fontWeight: 700,
                      color: '#4f46e5',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: 6,
                      transition: 'background 0.15s ease',
                    }}
                    onMouseEnter={e => { (e.currentTarget as HTMLElement).style.background = '#f1f5f9' }}
                    onMouseLeave={e => { (e.currentTarget as HTMLElement).style.background = '#f8fafc' }}
                  >
                    <span>{t('notifications:viewAll', 'View all in Notification Center')} &rarr;</span>
                  </div>
                </div>
              )}
            </div>

            {/* Back to landing */}
            <button onClick={() => handleNav('landing')} title={t('navigation:home', 'Home')} aria-label={t('navigation:home', 'Home')} style={{ padding: '7px 14px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', cursor: 'pointer', fontSize: 12.5, fontWeight: 600, color: '#64748b', fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', gap: 6 }}>
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>
              {t('navigation:home', 'Home')}
            </button>

            {/* Logout shortcut in topbar */}
            {user && (
              <button onClick={handleLogout} title={t('auth:logout', 'Logout')} aria-label={t('auth:logout', 'Logout')} style={{ padding: '7px 12px', borderRadius: 10, border: '1.5px solid rgba(239,68,68,.22)', background: 'rgba(239,68,68,.06)', cursor: 'pointer', fontSize: 12.5, fontWeight: 600, color: '#dc2626', fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', gap: 5 }}>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
                {t('auth:logout', 'Logout')}
              </button>
            )}

            {/* Avatar */}
            <div
              onClick={() => handleNav('profile')}
              title={t('navigation:profile', 'My Profile')}
              aria-label={t('navigation:profile', 'My Profile')}
              style={{ width: 36, height: 36, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 15, cursor: 'pointer', boxShadow: '0 3px 10px rgba(99,102,241,.3)' }}
            >
              👤
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="app-shell-main" style={{ flex: 1, overflowY: 'auto', padding: 22, position: 'relative' }}>
          {children}
        </main>
      </div>

      {/* Floating AI button */}
      <button
        className="floating-ai-btn print-hide"
        onClick={() => handleNav('chatbot')}
        title={t('navigation:chatbot', 'AI Chatbot')}
        aria-label={t('navigation:chatbot', 'AI Chatbot')}
        style={{
          position: 'fixed', bottom: 26, right: 26, width: 60, height: 60,
          borderRadius: '50%', border: '2.5px solid #ffffff', cursor: 'pointer',
          background: 'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)',
          boxShadow: '0 8px 26px rgba(6,182,212,.45)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          zIndex: 200, animation: 'pulseG 3.5s ease-in-out infinite',
          padding: 0, overflow: 'hidden',
          transition: 'transform .2s',
        }}
        onMouseEnter={e => { e.currentTarget.style.transform = 'scale(1.08)' }}
        onMouseLeave={e => { e.currentTarget.style.transform = 'scale(1)' }}
      >
        <img
          src="/edu_vision_ai_bot.png"
          alt={t('navigation:chatbot', 'AI Chatbot')}
          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
        />
      </button>

      {/* ── MOBILE BOTTOM NAVIGATION BAR ── */}
      <nav className="mobile-bottom-nav print-hide" aria-label="Mobile Navigation">
        {[
          { id: 'dashboard', label: 'Home', icon: <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg> },
          { id: 'chatbot', label: 'AI Chat', icon: <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z"/></svg> },
          { id: 'testgen', label: 'Exam', icon: <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg> },
          { id: 'library', label: 'Library', icon: <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg> },
          { id: 'profile', label: 'Profile', icon: <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg> },
        ].map(item => {
          const isActive = currentActive === item.id
          return (
            <button
              key={item.id}
              onClick={() => handleNav(item.id)}
              style={{
                flex: 1,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 2,
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                color: isActive ? '#6366f1' : '#64748b',
                padding: '4px 0',
                transition: 'color .15s',
              }}
            >
              <span style={{ transform: isActive ? 'scale(1.12)' : 'scale(1)', transition: 'transform .15s' }}>
                {item.icon}
              </span>
              <span style={{ fontSize: 10, fontWeight: isActive ? 700 : 500 }}>
                {item.label}
              </span>
            </button>
          )
        })}
      </nav>
    </div>
  )
}


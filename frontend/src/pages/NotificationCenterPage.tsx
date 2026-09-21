import { useEffect, useState } from 'react'
import { AppShell } from '../components/AppShell'
import {
  NotificationItem,
  getNotifications,
  getUnreadNotificationCount,
  markAllNotificationsAsRead,
  markNotificationAsRead,
} from '../services/api'
import { useAuth } from '../context/AuthContext'
import { notificationWs } from '../services/notificationWs'

type NavFn = (page: string) => void

type TabCategory = 'all' | 'unread' | 'academic' | 'intervention' | 'system'

export default function NotificationCenterPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()
  const [activeTab, setActiveTab] = useState<TabCategory>('all')
  const [notifications, setNotifications] = useState<NotificationItem[]>([])
  const [unreadCount, setUnreadCount] = useState<number>(0)
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)
  const [actionInProgress, setActionInProgress] = useState<string | null>(null)

  const fetchNotifications = async () => {
    setLoading(true)
    setError(null)
    try {
      const [notifsData, countData] = await Promise.all([
        getNotifications({ limit: 100 }),
        getUnreadNotificationCount(),
      ])
      setNotifications(notifsData)
      setUnreadCount(countData.unread_count)
    } catch (err: any) {
      setError(err?.message || 'Failed to load notifications.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchNotifications()

    // Real-time WebSocket event listener
    const unsubWs = notificationWs.subscribe(event => {
      if (event.type === 'NEW_NOTIFICATION') {
        setNotifications(prev => [
          event.notification,
          ...prev.filter(n => n.id !== event.notification.id),
        ])
        setUnreadCount(event.unread_count)
      } else if (event.type === 'UNREAD_COUNT_SYNC' || event.type === 'INITIAL_SYNC') {
        setUnreadCount(event.unread_count)
      }
    })

    // On reconnection: catch up on any missed notifications
    const unsubReconnect = notificationWs.onReconnect(() => {
      fetchNotifications()
    })

    return () => {
      unsubWs()
      unsubReconnect()
    }
  }, [])

  const handleMarkAsRead = async (id: string, e?: React.MouseEvent) => {
    if (e) e.stopPropagation()
    setActionInProgress(id)
    try {
      await markNotificationAsRead(id)
      setNotifications(prev =>
        prev.map(n => (n.id === id ? { ...n, is_read: true, read_at: new Date().toISOString() } : n)),
      )
      setUnreadCount(prev => Math.max(0, prev - 1))
    } catch (err: any) {
      // Non-blocking notification update failure
    } finally {
      setActionInProgress(null)
    }
  }

  const handleMarkAllAsRead = async () => {
    setActionInProgress('all')
    try {
      await markAllNotificationsAsRead()
      setNotifications(prev => prev.map(n => ({ ...n, is_read: true, read_at: new Date().toISOString() })))
      setUnreadCount(0)
    } catch (err: any) {
      setError(err?.message || 'Failed to mark all as read.')
    } finally {
      setActionInProgress(null)
    }
  }

  const handleNotificationClick = async (notif: NotificationItem) => {
    if (!notif.is_read) {
      handleMarkAsRead(notif.id)
    }

    // Role-informed navigation
    const type = notif.notification_type.toUpperCase()
    if (type === 'LEARNING_GAP' || type === 'RECOMMENDATION' || type === 'STUDENT_PERFORMANCE') {
      if (user?.role === 'student') {
        onNav('performance')
        return
      }
      if (user?.role === 'teacher') {
        onNav('dashboard')
        return
      }
    } else if (type === 'FACULTY_ATTENTION' || type === 'INTERVENTION' || type === 'INTERVENTION_OUTCOME') {
      if (user?.role === 'teacher') {
        onNav('dashboard')
        return
      }
      if (user?.role === 'student') {
        onNav('dashboard')
        return
      }
    } else if (type === 'SYSTEM' || type === 'ACADEMIC_REMINDER') {
      if (user?.role === 'admin' || user?.role === 'super_admin') {
        onNav('admin-dashboard')
        return
      }
    }
  }

  // Tab Filtering
  const filteredNotifications = notifications.filter(n => {
    if (activeTab === 'unread') return !n.is_read
    if (activeTab === 'academic') {
      return ['STUDENT_PERFORMANCE', 'LEARNING_GAP', 'RECOMMENDATION'].includes(n.notification_type.toUpperCase())
    }
    if (activeTab === 'intervention') {
      return ['INTERVENTION', 'INTERVENTION_OUTCOME', 'FACULTY_ATTENTION'].includes(n.notification_type.toUpperCase())
    }
    if (activeTab === 'system') {
      return ['SYSTEM', 'ACADEMIC_REMINDER'].includes(n.notification_type.toUpperCase())
    }
    return true
  })

  const getSeverityBadge = (sev: string) => {
    const s = sev.toUpperCase()
    if (s === 'HIGH') {
      return { bg: '#fee2e2', text: '#ef4444', border: '#fca5a5', label: 'High Severity' }
    }
    if (s === 'MEDIUM') {
      return { bg: '#ffedd5', text: '#f97316', border: '#fdba74', label: 'Priority' }
    }
    if (s === 'LOW') {
      return { bg: '#e0e7ff', text: '#6366f1', border: '#c7d2fe', label: 'Opportunity' }
    }
    return { bg: '#f1f5f9', text: '#475569', border: '#cbd5e1', label: 'Informational' }
  }

  const getTypeIcon = (type: string) => {
    const t = type.toUpperCase()
    if (t === 'LEARNING_GAP') return '🧠'
    if (t === 'RECOMMENDATION') return '💡'
    if (t === 'STUDENT_PERFORMANCE') return '📊'
    if (t === 'FACULTY_ATTENTION') return '⚠️'
    if (t === 'INTERVENTION' || t === 'INTERVENTION_OUTCOME') return '🎯'
    if (t === 'ACADEMIC_REMINDER') return '⏰'
    return '🔔'
  }

  const formatTimestamp = (iso: string) => {
    try {
      const d = new Date(iso)
      return d.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      })
    } catch {
      return iso
    }
  }

  return (
    <AppShell active="notifications" onNav={onNav} title="Notification Center">
      <div style={{ maxWidth: 1040, margin: '0 auto', paddingBottom: 60 }}>
        {/* Header Title & Actions */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24, flexWrap: 'wrap', gap: 16 }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <h1 style={{ fontSize: 26, fontWeight: 800, color: '#0f172a', margin: 0, letterSpacing: '-0.5px' }}>
                Academic Alerts & Notifications
              </h1>
              {unreadCount > 0 && (
                <span style={{ background: '#ef4444', color: '#fff', fontSize: 12, fontWeight: 700, padding: '3px 9px', borderRadius: 999 }}>
                  {unreadCount} Unread
                </span>
              )}
            </div>
            <p style={{ fontSize: 13.5, color: '#64748b', margin: '6px 0 0' }}>
              Actionable, institution-governed academic intelligence updates and progress notifications.
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <button
              onClick={fetchNotifications}
              title="Refresh notifications"
              style={{
                background: '#f8fafc',
                border: '1px solid #e2e8f0',
                borderRadius: 10,
                padding: '9px 14px',
                fontSize: 13,
                fontWeight: 600,
                color: '#475569',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: 6,
              }}
            >
              🔄 Refresh
            </button>
            {unreadCount > 0 && (
              <button
                onClick={handleMarkAllAsRead}
                disabled={actionInProgress === 'all'}
                style={{
                  background: 'linear-gradient(135deg,#06b6d4,#6366f1)',
                  border: 'none',
                  borderRadius: 10,
                  padding: '9px 16px',
                  fontSize: 13,
                  fontWeight: 600,
                  color: '#ffffff',
                  cursor: actionInProgress === 'all' ? 'not-allowed' : 'pointer',
                  boxShadow: '0 2px 8px rgba(99,102,241,0.25)',
                }}
              >
                {actionInProgress === 'all' ? 'Marking...' : 'Mark all as read'}
              </button>
            )}
          </div>
        </div>

        {/* Tab Filters */}
        <div style={{ display: 'flex', gap: 8, borderBottom: '1px solid #e2e8f0', paddingBottom: 12, marginBottom: 24, overflowX: 'auto' }}>
          {[
            { id: 'all', label: 'All Notifications', count: notifications.length },
            { id: 'unread', label: 'Unread', count: unreadCount },
            { id: 'academic', label: 'Academic & Mastery', count: notifications.filter(n => ['STUDENT_PERFORMANCE', 'LEARNING_GAP', 'RECOMMENDATION'].includes(n.notification_type.toUpperCase())).length },
            { id: 'intervention', label: 'Interventions & Faculty', count: notifications.filter(n => ['INTERVENTION', 'INTERVENTION_OUTCOME', 'FACULTY_ATTENTION'].includes(n.notification_type.toUpperCase())).length },
            { id: 'system', label: 'System & Governance', count: notifications.filter(n => ['SYSTEM', 'ACADEMIC_REMINDER'].includes(n.notification_type.toUpperCase())).length },
          ].map(tab => {
            const isActive = activeTab === tab.id
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as TabCategory)}
                style={{
                  background: isActive ? '#f0fdf4' : 'transparent',
                  border: isActive ? '1.5px solid #22c55e' : '1px solid transparent',
                  color: isActive ? '#15803d' : '#64748b',
                  fontWeight: isActive ? 700 : 500,
                  padding: '7px 15px',
                  borderRadius: 20,
                  fontSize: 13,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  whiteSpace: 'nowrap',
                  transition: 'all 0.15s',
                }}
              >
                <span>{tab.label}</span>
                <span
                  style={{
                    background: isActive ? '#dcfce7' : '#f1f5f9',
                    color: isActive ? '#166534' : '#64748b',
                    fontSize: 11,
                    padding: '2px 7px',
                    borderRadius: 999,
                    fontWeight: 600,
                  }}
                >
                  {tab.count}
                </span>
              </button>
            )
          })}
        </div>

        {/* Error State */}
        {error && (
          <div style={{ background: '#fef2f2', border: '1px solid #fecaca', borderRadius: 12, padding: '16px 20px', color: '#b91c1c', marginBottom: 20, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <span>⚠️ {error}</span>
            <button onClick={fetchNotifications} style={{ background: '#ef4444', color: '#fff', border: 'none', borderRadius: 8, padding: '6px 12px', fontSize: 12, cursor: 'pointer' }}>
              Retry
            </button>
          </div>
        )}

        {/* Loading State */}
        {loading && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {[1, 2, 3, 4].map(idx => (
              <div
                key={idx}
                style={{
                  background: '#ffffff',
                  borderRadius: 14,
                  padding: 20,
                  border: '1px solid #f1f5f9',
                  display: 'flex',
                  gap: 16,
                  alignItems: 'center',
                }}
              >
                <div style={{ width: 44, height: 44, borderRadius: 12, background: '#f1f5f9' }} />
                <div style={{ flex: 1 }}>
                  <div style={{ height: 16, width: '40%', background: '#f1f5f9', borderRadius: 4, marginBottom: 8 }} />
                  <div style={{ height: 12, width: '70%', background: '#f1f5f9', borderRadius: 4 }} />
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Empty State */}
        {!loading && filteredNotifications.length === 0 && (
          <div
            style={{
              background: '#ffffff',
              borderRadius: 18,
              border: '1px solid #e2e8f0',
              padding: '60px 24px',
              textAlign: 'center',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <div style={{ width: 68, height: 68, borderRadius: 22, background: '#f8fafc', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 32, marginBottom: 16 }}>
              🎉
            </div>
            <h3 style={{ fontSize: 18, fontWeight: 700, color: '#0f172a', margin: '0 0 6px' }}>
              No notifications in this view
            </h3>
            <p style={{ fontSize: 13.5, color: '#64748b', maxWidth: 420, margin: 0 }}>
              {activeTab === 'unread'
                ? 'You are all caught up! No unread academic alerts requiring your attention.'
                : 'No alerts found for this category. New academic intelligence updates will appear here automatically.'}
            </p>
          </div>
        )}

        {/* Notifications Listing */}
        {!loading && filteredNotifications.length > 0 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {filteredNotifications.map(item => {
              const badge = getSeverityBadge(item.severity)
              const icon = getTypeIcon(item.notification_type)

              return (
                <div
                  key={item.id}
                  onClick={() => handleNotificationClick(item)}
                  style={{
                    background: item.is_read ? '#ffffff' : '#f8fafc',
                    borderRadius: 14,
                    padding: '18px 22px',
                    border: item.is_read ? '1px solid #e2e8f0' : '1.5px solid #c7d2fe',
                    borderLeft: `5px solid ${item.is_read ? '#cbd5e1' : '#6366f1'}`,
                    boxShadow: item.is_read ? '0 1px 3px rgba(0,0,0,0.03)' : '0 4px 14px rgba(99,102,241,0.08)',
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 16,
                    cursor: 'pointer',
                    transition: 'all 0.18s ease-in-out',
                  }}
                  onMouseEnter={e => {
                    e.currentTarget.style.transform = 'translateY(-1px)'
                    e.currentTarget.style.boxShadow = '0 6px 18px rgba(0,0,0,0.08)'
                  }}
                  onMouseLeave={e => {
                    e.currentTarget.style.transform = 'translateY(0)'
                    e.currentTarget.style.boxShadow = item.is_read
                      ? '0 1px 3px rgba(0,0,0,0.03)'
                      : '0 4px 14px rgba(99,102,241,0.08)'
                  }}
                >
                  {/* Icon Avatar */}
                  <div
                    style={{
                      width: 44,
                      height: 44,
                      borderRadius: 12,
                      background: item.is_read ? '#f1f5f9' : '#e0e7ff',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: 22,
                      flexShrink: 0,
                    }}
                  >
                    {icon}
                  </div>

                  {/* Main Content */}
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, marginBottom: 4 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                        <span style={{ fontSize: 15, fontWeight: item.is_read ? 600 : 700, color: '#0f172a' }}>
                          {item.title}
                        </span>
                        {!item.is_read && (
                          <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#6366f1' }} />
                        )}
                        <span
                          style={{
                            background: badge.bg,
                            color: badge.text,
                            border: `1px solid ${badge.border}`,
                            fontSize: 10.5,
                            fontWeight: 700,
                            padding: '2px 7px',
                            borderRadius: 6,
                            textTransform: 'uppercase',
                            letterSpacing: '0.4px',
                          }}
                        >
                          {badge.label}
                        </span>
                      </div>

                      <span style={{ fontSize: 12, color: '#94a3b8', whiteSpace: 'nowrap' }}>
                        {formatTimestamp(item.created_at)}
                      </span>
                    </div>

                    <p style={{ fontSize: 13.5, color: '#475569', lineHeight: 1.5, margin: '4px 0 8px' }}>
                      {item.message}
                    </p>

                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 8 }}>
                      <span style={{ fontSize: 11.5, color: '#6366f1', fontWeight: 600 }}>
                        Click to view related academic intelligence →
                      </span>

                      {!item.is_read && (
                        <button
                          onClick={e => handleMarkAsRead(item.id, e)}
                          disabled={actionInProgress === item.id}
                          style={{
                            background: 'transparent',
                            border: '1px solid #cbd5e1',
                            borderRadius: 6,
                            padding: '4px 10px',
                            fontSize: 11.5,
                            fontWeight: 600,
                            color: '#64748b',
                            cursor: 'pointer',
                            transition: 'all 0.15s',
                          }}
                          onMouseEnter={e => {
                            e.currentTarget.style.background = '#f1f5f9'
                            e.currentTarget.style.color = '#0f172a'
                          }}
                          onMouseLeave={e => {
                            e.currentTarget.style.background = 'transparent'
                            e.currentTarget.style.color = '#64748b'
                          }}
                        >
                          {actionInProgress === item.id ? 'Marking...' : 'Mark as read'}
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </AppShell>
  )
}

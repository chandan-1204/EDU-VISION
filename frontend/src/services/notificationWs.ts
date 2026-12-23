/**
 * frontend/src/services/notificationWs.ts
 * ---------------------------------------
 * Phase 47 (Hardened) — Real-Time Notification WebSocket Client.
 *
 * Security upgrades:
 *   - Derives ws:/wss: URL strictly from getApiBaseUrl() (supports mobile/custom hosts)
 *   - Obtains a short-lived, single-use opaque ticket via POST /notifications/ws-ticket
 *     so long-lived JWTs are NEVER placed in WebSocket URL query strings
 *   - Caps reconnection retries to avoid endless hammering when offline or logged out
 */

import { getApiBaseUrl, getWsTicket, type NotificationItem } from './api'

export type NotificationWsEvent =
  | { type: 'INITIAL_SYNC'; unread_count: number; user_id: string; college_id?: string | null; connected_at: string }
  | { type: 'NEW_NOTIFICATION'; notification: NotificationItem; unread_count: number }
  | { type: 'UNREAD_COUNT_SYNC'; unread_count: number }
  | { type: 'pong'; timestamp?: string }

type Listener = (event: NotificationWsEvent) => void
type ReconnectListener = () => void

const MAX_RETRIES = 10

export function buildNotificationWsUrl(apiBaseUrl: string, ticket: string): string {
  const cleaned = apiBaseUrl.trim().replace(/\/$/, '')
  let wsBase: string
  try {
    const parsed = new URL(cleaned)
    const wsProtocol = parsed.protocol === 'https:' ? 'wss:' : 'ws:'
    const apiPath = parsed.pathname.replace(/\/$/, '')
    wsBase = `${wsProtocol}//${parsed.host}${apiPath}`
  } catch {
    const isHttps = typeof window !== 'undefined' && window.location.protocol === 'https:'
    const host = typeof window !== 'undefined' ? window.location.host : 'localhost:8000'
    wsBase = `${isHttps ? 'wss:' : 'ws:'}//${host}/api/v1`
  }
  return `${wsBase}/notifications/ws?ticket=${encodeURIComponent(ticket)}`
}

class NotificationWsService {
  private ws: WebSocket | null = null
  private listeners: Set<Listener> = new Set()
  private reconnectListeners: Set<ReconnectListener> = new Set()
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private pingTimer: ReturnType<typeof setInterval> | null = null
  private retryCount: number = 0
  private intentionalClose: boolean = false
  private connecting: boolean = false
  private wasConnected: boolean = false

  /**
   * Connect to the authenticated notification WebSocket endpoint using a single-use ticket.
   */
  public connect(tokenOverride?: string): void {
    const token =
      tokenOverride ||
      (typeof window !== 'undefined' ? sessionStorage.getItem('edu_vision_token') : null)
    if (!token) {
      return
    }

    if (
      this.connecting ||
      (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING))
    ) {
      return
    }

    this.intentionalClose = false
    this.connecting = true
    this.clearTimers()

    void this.openWithTicket()
  }

  private async openWithTicket(): Promise<void> {
    try {
      const { ticket } = await getWsTicket()
      if (this.intentionalClose || !ticket) {
        this.connecting = false
        return
      }

      const wsUrl = buildNotificationWsUrl(getApiBaseUrl(), ticket)
      const ws = new WebSocket(wsUrl)
      this.ws = ws

      ws.onopen = () => {
        this.connecting = false
        this.retryCount = 0
        this.startHeartbeat()

        if (this.wasConnected) {
          this.reconnectListeners.forEach(cb => {
            try { cb() } catch {}
          })
        }
        this.wasConnected = true
      }

      ws.onmessage = (event: MessageEvent) => {
        try {
          const data: NotificationWsEvent = JSON.parse(event.data)
          this.listeners.forEach(listener => {
            try { listener(data) } catch {}
          })
        } catch {
          // Ignore malformed/non-JSON frames
        }
      }

      ws.onerror = () => {
        // Handled in onclose
      }

      ws.onclose = (event: CloseEvent) => {
        this.connecting = false
        this.clearHeartbeat()
        this.ws = null

        // Policy violation / invalid ticket / deactivated user or intentional close: stop retrying
        if (this.intentionalClose || event.code === 1008 || event.code === 4401 || event.code === 4403) {
          return
        }

        this.scheduleReconnect()
      }
    } catch (err) {
      this.connecting = false
      if (err instanceof Error && (err.message === '__401__' || err.message === '__403__')) {
        return
      }
      this.scheduleReconnect()
    }
  }

  /**
   * Schedule automatic reconnection with bounded exponential backoff.
   */
  private scheduleReconnect(): void {
    if (this.intentionalClose || this.reconnectTimer) return
    if (this.retryCount >= MAX_RETRIES) return

    const delay = Math.min(30000, 1000 * Math.pow(1.6, this.retryCount))
    this.retryCount++

    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null
      this.connect()
    }, delay)
  }

  /**
   * Disconnect intentionally (e.g., on logout).
   */
  public disconnect(): void {
    this.intentionalClose = true
    this.connecting = false
    this.clearTimers()
    this.clearHeartbeat()
    if (this.ws) {
      try {
        this.ws.close(1000, 'User logged out')
      } catch {}
      this.ws = null
    }
    this.wasConnected = false
    this.retryCount = 0
  }

  public subscribe(listener: Listener): () => void {
    this.listeners.add(listener)
    return () => {
      this.listeners.delete(listener)
    }
  }

  public onReconnect(callback: ReconnectListener): () => void {
    this.reconnectListeners.add(callback)
    return () => {
      this.reconnectListeners.delete(callback)
    }
  }

  private startHeartbeat(): void {
    this.clearHeartbeat()
    this.pingTimer = setInterval(() => {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        try {
          this.ws.send(JSON.stringify({ type: 'ping' }))
        } catch {}
      }
    }, 25000)
  }

  private clearHeartbeat(): void {
    if (this.pingTimer) {
      clearInterval(this.pingTimer)
      this.pingTimer = null
    }
  }

  private clearTimers(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
  }

  public isConnected(): boolean {
    return !!this.ws && this.ws.readyState === WebSocket.OPEN
  }
}

export const notificationWs = new NotificationWsService()

/**
 * frontend/src/services/notificationWs.ts
 * ---------------------------------------
 * Phase 47 — Real-Time Notification WebSocket Client.
 *
 * Features:
 *   - Authenticated WebSocket connection using JWT
 *   - Automatic exponential-backoff reconnection
 *   - Clean disconnection on user logout
 *   - Subscriptions for real-time notification events and unread counts
 *   - Automatic missed-notification synchronization callback on reconnection
 *   - Polling fallback compatibility
 */

import { NotificationItem } from './api'

export type NotificationWsEvent =
  | { type: 'INITIAL_SYNC'; unread_count: number; user_id: string; college_id?: string | null; connected_at: string }
  | { type: 'NEW_NOTIFICATION'; notification: NotificationItem; unread_count: number }
  | { type: 'UNREAD_COUNT_SYNC'; unread_count: number }
  | { type: 'pong'; timestamp?: string }

type Listener = (event: NotificationWsEvent) => void
type ReconnectListener = () => void

class NotificationWsService {
  private ws: WebSocket | null = null
  private listeners: Set<Listener> = new Set()
  private reconnectListeners: Set<ReconnectListener> = new Set()
  private reconnectTimer: any = null
  private pingTimer: any = null
  private retryCount: number = 0
  private intentionalClose: boolean = false
  private wasConnected: boolean = false

  /**
   * Connect to the authenticated notification WebSocket endpoint.
   */
  public connect(tokenOverride?: string): void {
    const token = tokenOverride || (typeof window !== 'undefined' ? sessionStorage.getItem('edu_vision_token') : null)
    if (!token) {
      return
    }

    // Do not re-open if already connected or connecting
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
      return
    }

    this.intentionalClose = false
    this.clearTimers()

    try {
      const isHttps = typeof window !== 'undefined' && window.location.protocol === 'https:'
      const wsProtocol = isHttps ? 'wss:' : 'ws:'

      // Determine backend host
      let wsHost = 'localhost:8000'
      if (typeof window !== 'undefined') {
        const hostname = window.location.hostname
        if (hostname === 'localhost' || hostname === '127.0.0.1') {
          wsHost = `${hostname}:8000`
        } else {
          wsHost = window.location.host
        }
      }

      const wsUrl = `${wsProtocol}//${wsHost}/api/v1/notifications/ws?token=${encodeURIComponent(token)}`
      this.ws = new WebSocket(wsUrl)

      this.ws.onopen = () => {
        this.retryCount = 0
        // Start ping heartbeat every 25 seconds
        this.startHeartbeat()

        // If previously connected and reconnected, notify reconnect listeners to sync missed notifications
        if (this.wasConnected) {
          this.reconnectListeners.forEach(cb => {
            try { cb() } catch {}
          })
        }
        this.wasConnected = true
      }

      this.ws.onmessage = (event: MessageEvent) => {
        try {
          const data: NotificationWsEvent = JSON.parse(event.data)
          this.listeners.forEach(listener => {
            try { listener(data) } catch {}
          })
        } catch {
          // Non-JSON or raw text ignored
        }
      }

      this.ws.onerror = () => {
        // Handled in onclose
      }

      this.ws.onclose = (event: CloseEvent) => {
        this.clearHeartbeat()
        this.ws = null

        // If closed intentionally (logout) or policy violation (token invalid/expired 1008), do not reconnect
        if (this.intentionalClose || event.code === 1008) {
          return
        }

        // Controlled exponential backoff reconnection (1s -> 2s -> 4s -> max 16s)
        this.scheduleReconnect()
      }
    } catch {
      this.scheduleReconnect()
    }
  }

  /**
   * Schedule automatic reconnection with exponential backoff.
   */
  private scheduleReconnect(): void {
    if (this.intentionalClose || this.reconnectTimer) return

    const delay = Math.min(16000, 1000 * Math.pow(1.6, this.retryCount))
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

  /**
   * Subscribe to real-time notification events.
   * Returns an unsubscribe cleanup function.
   */
  public subscribe(listener: Listener): () => void {
    this.listeners.add(listener)
    return () => {
      this.listeners.delete(listener)
    }
  }

  /**
   * Subscribe to reconnection events (to trigger missed-notification synchronization).
   */
  public onReconnect(callback: ReconnectListener): () => void {
    this.reconnectListeners.add(callback)
    return () => {
      this.reconnectListeners.delete(callback)
    }
  }

  /**
   * Send heartbeat ping to keep connection alive.
   */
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

  /**
   * Check if WebSocket is currently open.
   */
  public isConnected(): boolean {
    return !!this.ws && this.ws.readyState === WebSocket.OPEN
  }
}

export const notificationWs = new NotificationWsService()

/**
 * src/components/ErrorBoundary.tsx
 * ---------------------------------
 * Global React ErrorBoundary preventing blank screens on unexpected UI errors.
 */

import React from 'react'

interface ErrorBoundaryState {
  hasError: boolean
  message: string
}

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  ErrorBoundaryState
> {
  constructor(props: { children: React.ReactNode }) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      message: error?.message || 'An unexpected interface error occurred.',
    }
  }

  componentDidCatch(error: Error, info: React.ErrorInfo): void {
    console.error('[EDU-VISION] Uncaught UI error:', error, info.componentStack)
  }

  private handleReload = () => {
    this.setState({ hasError: false, message: '' })
    window.location.assign('/')
  }

  render() {
    if (!this.state.hasError) {
      return this.props.children
    }

    return (
      <div
        role="alert"
        style={{
          minHeight: '100vh',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: 'linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0c4a6e 100%)',
          padding: 24,
          fontFamily: 'Inter, sans-serif',
        }}
      >
        <div
          style={{
            maxWidth: 460,
            width: '100%',
            background: '#ffffff',
            borderRadius: 20,
            padding: '32px 28px',
            boxShadow: '0 24px 60px rgba(0,0,0,0.35)',
            textAlign: 'center',
          }}
        >
          <div style={{ fontSize: 38, marginBottom: 12 }}>⚠️</div>
          <h1 style={{ fontSize: 20, fontWeight: 800, color: '#0f172a', margin: '0 0 8px' }}>
            Something went wrong
          </h1>
          <p style={{ fontSize: 13.5, color: '#64748b', lineHeight: 1.6, margin: '0 0 18px' }}>
            EDU-VISION encountered an unexpected rendering error. Your saved academic data is safe.
          </p>
          <div
            style={{
              fontSize: 12,
              color: '#b91c1c',
              background: '#fef2f2',
              border: '1px solid #fecaca',
              borderRadius: 10,
              padding: '8px 12px',
              marginBottom: 20,
              wordBreak: 'break-word',
            }}
          >
            {this.state.message}
          </div>
          <div style={{ display: 'flex', gap: 10, justifyContent: 'center' }}>
            <button
              type="button"
              onClick={() => window.location.reload()}
              style={{
                padding: '10px 18px',
                borderRadius: 10,
                border: '1.5px solid #cbd5e1',
                background: '#fff',
                color: '#334155',
                fontSize: 13,
                fontWeight: 700,
                cursor: 'pointer',
              }}
            >
              Reload Page
            </button>
            <button
              type="button"
              onClick={this.handleReload}
              style={{
                padding: '10px 18px',
                borderRadius: 10,
                border: 'none',
                background: 'linear-gradient(135deg,#06b6d4,#6366f1)',
                color: '#fff',
                fontSize: 13,
                fontWeight: 700,
                cursor: 'pointer',
              }}
            >
              Return Home
            </button>
          </div>
        </div>
      </div>
    )
  }
}

export default ErrorBoundary

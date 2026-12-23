/**
 * src/components/rag/DiagramCard.tsx — Phase 29
 * ----------------------------------------------------------
 * Renders a single textbook figure returned by the backend RAG pipeline.
 *
 * Phase 29 additions:
 *  - Collapsible "Context from Textbook" accordion showing `context_text`
 *    (surrounding page text extracted near the figure during ingestion).
 *    Shown as italic blockquote below the caption, clearly labeled.
 *    Only shown when backend provides `context_text`.
 *
 * IMAGE URL RESOLUTION:
 *  The backend returns image_url as a relative path, e.g.:
 *    /uploads/diagrams/<doc_id>/p1_i0.png
 *  The backend serves this via a static mount at /uploads/.
 *  We resolve it to an absolute URL using resolveImageUrl() from api.ts.
 *
 * RULES:
 *  - Always labeled "TEXTBOOK FIGURE" — never mixed with the interactive visualizer.
 *  - Shows the actual image when resolvable (relative /uploads/ paths or absolute http URLs).
 *  - Falls back to a clean metadata card on image load error or empty URL.
 *  - Never fabricates image content.
 *  - Never exposes internal filesystem paths to the user.
 *  - Provides a "View larger" lightbox for any successfully loaded image.
 */

import { useState } from 'react'
import { resolveImageUrl } from '../../services/api'
import type { AskDiagram } from '../../services/api'

// A URL is "displayable" if it's an absolute http(s) URL OR a signed/protected backend path
function isDisplayableUrl(url: string): boolean {
  if (!url || !url.trim()) return false
  const u = url.trim()
  return (
    /^https?:\/\//.test(u) ||
    u.startsWith('/api/v1/documents/content') ||
    u.startsWith('/api/v1/documents/') ||
    u.startsWith('/uploads/')
  )
}

// ── Context text accordion (Phase 29) ─────────────────────────────────────────
function ContextAccordion({ contextText }: { contextText: string }) {
  const [open, setOpen] = useState(false)
  return (
    <div style={{ marginTop: 12 }}>
      <button
        onClick={() => setOpen(o => !o)}
        style={{
          display: 'inline-flex', alignItems: 'center', gap: 5,
          padding: '4px 10px', borderRadius: 20,
          border: '1px solid rgba(99,102,241,.25)',
          background: open ? 'rgba(99,102,241,.07)' : 'transparent',
          color: '#6366f1', fontSize: 10.5, fontWeight: 600,
          fontFamily: 'Inter,sans-serif', cursor: 'pointer', transition: 'all .12s',
        }}
        aria-expanded={open}
      >
        <svg
          width="10" height="10"
          viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
          style={{ transition: 'transform .15s', transform: open ? 'rotate(90deg)' : 'rotate(0deg)' }}
        >
          <polyline points="9 18 15 12 9 6" />
        </svg>
        {open ? 'Hide surrounding context' : 'Show surrounding context'}
      </button>

      {open && (
        <div style={{
          marginTop: 10,
          padding: '10px 14px',
          borderLeft: '3px solid rgba(99,102,241,.3)',
          background: 'rgba(99,102,241,.04)',
          borderRadius: '0 10px 10px 0',
          animation: 'fadeIn .15s ease',
        }}>
          <div style={{
            fontSize: 9.5, fontWeight: 800, color: '#6366f1',
            letterSpacing: '.5px', textTransform: 'uppercase', marginBottom: 6,
          }}>
            Surrounding page text
          </div>
          <p style={{
            fontSize: 12.5, color: '#374151', lineHeight: 1.7,
            margin: 0, fontStyle: 'italic',
          }}>
            {contextText}
          </p>
        </div>
      )}
    </div>
  )
}

// ── Lightbox ──────────────────────────────────────────────────────────────────
function Lightbox({ url, caption, onClose }: { url: string; caption: string; onClose: () => void }) {
  return (
    <div
      onClick={onClose}
      role="dialog"
      aria-label={`Enlarged view of ${caption}`}
      style={{
        position: 'fixed', inset: 0, zIndex: 9999,
        background: 'rgba(15,23,42,.92)', backdropFilter: 'blur(8px)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: 32, cursor: 'zoom-out',
        animation: 'fadeIn .18s ease',
      }}
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{
          maxWidth: 'min(1000px, 92vw)', maxHeight: '92vh',
          display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16,
        }}
      >
        <img
          src={url}
          alt={caption}
          style={{
            maxWidth: '100%', maxHeight: '78vh',
            borderRadius: 12,
            boxShadow: '0 32px 80px rgba(0,0,0,.6)',
            objectFit: 'contain',
            background: '#fff',
          }}
        />
        {caption && (
          <p style={{ fontSize: 13, color: 'rgba(255,255,255,.78)', fontStyle: 'italic', textAlign: 'center', maxWidth: 600 }}>
            {caption}
          </p>
        )}
        <button
          onClick={onClose}
          style={{
            padding: '9px 24px', borderRadius: 10, border: 'none',
            background: 'rgba(255,255,255,.15)', color: 'white', cursor: 'pointer',
            fontSize: 13, fontFamily: 'Inter,sans-serif', fontWeight: 600,
            backdropFilter: 'blur(4px)',
          }}
        >
          ✕ Close
        </button>
      </div>
    </div>
  )
}

// ── Image loading states ───────────────────────────────────────────────────────
function ImageSkeleton() {
  return (
    <div style={{
      background: 'linear-gradient(90deg, #f1f5f9 25%, #e2e8f0 50%, #f1f5f9 75%)',
      backgroundSize: '200% 100%',
      animation: 'gradShift 1.5s ease infinite',
      minHeight: 180, display: 'flex', alignItems: 'center', justifyContent: 'center',
    }}>
      <div style={{ textAlign: 'center', color: '#94a3b8' }}>
        <div style={{ fontSize: 28, marginBottom: 6 }}>🖼</div>
        <p style={{ fontSize: 11.5 }}>Loading figure…</p>
      </div>
    </div>
  )
}

function ImageError({ diag }: { diag: AskDiagram }) {
  return (
    <div style={{
      background: 'rgba(248,250,252,.9)', padding: '18px 20px',
      display: 'flex', alignItems: 'flex-start', gap: 12, minHeight: 80,
    }}>
      <div style={{
        width: 42, height: 42, borderRadius: 10, flexShrink: 0,
        background: 'rgba(99,102,241,.1)', border: '1px solid rgba(99,102,241,.2)',
        display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 20,
      }}>
        📐
      </div>
      <div>
        <div style={{ fontSize: 12.5, fontWeight: 600, color: '#374151', lineHeight: 1.5 }}>
          {diag.caption ?? 'Textbook Figure'}
        </div>
        <div style={{ fontSize: 11.5, color: '#94a3b8', marginTop: 4 }}>
          Image could not be loaded from the server.
        </div>
        <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 2, fontStyle: 'italic' }}>
          📖 Refer to page {diag.page} of {diag.source_filename ?? 'your textbook'}.
        </div>
      </div>
    </div>
  )
}

// ── Figure with real image ─────────────────────────────────────────────────────
function ImageFigureCard({ diag, index }: { diag: AskDiagram; index: number }) {
  const [zoomed, setZoomed]     = useState(false)
  const [loaded, setLoaded]     = useState(false)
  const [imgError, setImgError] = useState(false)

  const resolvedUrl = resolveImageUrl(diag.image_url)
  const caption     = diag.caption ?? `Figure ${index + 1}`
  const figLabel    = diag.topic ? `Figure — ${diag.topic}` : caption

  return (
    <>
      <div style={{
        borderRadius: 16, border: '1.5px solid rgba(99,102,241,.22)',
        overflow: 'hidden', background: '#fff',
        boxShadow: '0 4px 20px rgba(0,0,0,.06)',
        marginBottom: 24,
      }}>
        {/* ── Header ── */}
        <div style={{
          padding: '12px 20px',
          background: 'linear-gradient(135deg,rgba(99,102,241,.07),rgba(6,182,212,.05))',
          borderBottom: '1px solid rgba(99,102,241,.12)',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span style={{
              fontSize: 11, fontWeight: 800, color: '#6366f1', letterSpacing: '.6px',
              background: 'rgba(99,102,241,.12)', padding: '4px 10px', borderRadius: 20,
              textTransform: 'uppercase',
            }}>
              Textbook Figure
            </span>
            {diag.is_full_page && (
              <span style={{
                fontSize: 11, fontWeight: 700, color: '#06b6d4',
                background: 'rgba(6,182,212,.12)', padding: '4px 10px', borderRadius: 20,
                textTransform: 'uppercase',
              }}>
                Full Page
              </span>
            )}
          </div>
          {!imgError && loaded && (
            <button
              onClick={() => setZoomed(true)}
              style={{
                padding: '6px 14px', borderRadius: 10,
                border: '1px solid rgba(99,102,241,.3)', background: '#ffffff',
                cursor: 'pointer', fontSize: 12.5, color: '#6366f1', fontWeight: 600,
                fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', gap: 6,
                boxShadow: '0 2px 6px rgba(99,102,241,.1)',
                transition: 'all .15s',
              }}
              onMouseEnter={e => { e.currentTarget.style.background = 'rgba(99,102,241,.06)' }}
              onMouseLeave={e => { e.currentTarget.style.background = '#ffffff' }}
            >
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>
              </svg>
              View Full Size
            </button>
          )}
        </div>

        {/* ── Large image area ── */}
        {!imgError ? (
          <div
            onClick={() => loaded && setZoomed(true)}
            style={{
              background: '#f8fafc', padding: '20px 24px',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              minHeight: loaded ? 'auto' : 240,
              cursor: loaded ? 'zoom-in' : 'default',
              position: 'relative',
              borderBottom: '1px solid rgba(226,232,240,.7)',
            }}
          >
            {!loaded && !imgError && <ImageSkeleton />}
            <img
              src={resolvedUrl}
              alt={figLabel}
              onLoad={() => setLoaded(true)}
              onError={() => setImgError(true)}
              style={{
                maxWidth: '100%',
                maxHeight: 560,
                width: 'auto',
                borderRadius: 10,
                objectFit: 'contain',
                display: loaded ? 'block' : 'none',
                boxShadow: '0 4px 16px rgba(0,0,0,.08)',
                background: '#ffffff',
              }}
            />
          </div>
        ) : (
          <ImageError diag={diag} />
        )}

        {/* ── Caption + source + context ── */}
        <div style={{
          padding: '16px 20px',
          background: 'rgba(248,250,252,.6)',
        }}>
          <p style={{ fontSize: 14.5, color: '#1e293b', margin: '0 0 10px', fontStyle: 'italic', lineHeight: 1.6, fontWeight: 500 }}>
            {caption}
          </p>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#6366f1" strokeWidth="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                <polyline points="14 2 14 8 20 8"/>
              </svg>
              <span style={{ fontSize: 13, color: '#475569', fontWeight: 600 }}>
                {diag.source_filename ?? 'Textbook'}
              </span>
            </div>
            <span style={{ fontSize: 12, color: '#cbd5e1' }}>•</span>
            <span style={{ fontSize: 13, color: '#64748b', fontWeight: 500 }}>Page {diag.page}</span>
            {diag.topic && (
              <>
                <span style={{ fontSize: 12, color: '#cbd5e1' }}>•</span>
                <span style={{
                  fontSize: 12, fontWeight: 600, color: '#06b6d4',
                  background: 'rgba(6,182,212,.1)', padding: '2px 10px', borderRadius: 20,
                }}>
                  {diag.topic}
                </span>
              </>
            )}
          </div>

          {/* Phase 29: Context from textbook */}
          {diag.context_text?.trim() && (
            <ContextAccordion contextText={diag.context_text.trim()} />
          )}
        </div>
      </div>

      {zoomed && <Lightbox url={resolvedUrl} caption={caption} onClose={() => setZoomed(false)} />}
    </>
  )
}

// ── Metadata-only card (empty URL or unresolvable) ────────────────────────────
function MetadataFigureCard({ diag, index }: { diag: AskDiagram; index: number }) {
  const caption = diag.caption ?? `Figure ${index + 1}`

  return (
    <div style={{
      borderRadius: 14, border: '1.5px dashed rgba(99,102,241,.22)',
      overflow: 'hidden', background: '#fff', marginBottom: 16,
    }}>
      <div style={{
        padding: '10px 16px',
        background: 'rgba(99,102,241,.03)',
        borderBottom: '1px solid rgba(99,102,241,.08)',
        display: 'flex', alignItems: 'center', gap: 8,
      }}>
        <span style={{
          fontSize: 10, fontWeight: 800, color: '#8b5cf6', letterSpacing: '.5px',
          background: 'rgba(139,92,246,.1)', padding: '2px 8px', borderRadius: 20,
          textTransform: 'uppercase',
        }}>
          Referenced Figure
        </span>
        <span style={{ fontSize: 11.5, color: '#64748b' }}>
          {diag.source_filename ?? 'Textbook'} · Page {diag.page}
        </span>
      </div>

      <div style={{ padding: '16px 18px', display: 'flex', gap: 14, alignItems: 'flex-start' }}>
        <div style={{
          width: 48, height: 48, borderRadius: 12, flexShrink: 0,
          background: 'linear-gradient(135deg,rgba(99,102,241,.1),rgba(6,182,212,.1))',
          border: '1px solid rgba(99,102,241,.18)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 22,
        }}>
          📐
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 13.5, fontWeight: 600, color: '#0f172a', lineHeight: 1.45, marginBottom: 5 }}>
            {caption}
          </div>
          {diag.topic && (
            <div style={{ fontSize: 12, color: '#64748b', marginBottom: 4 }}>
              Topic: {diag.topic}
            </div>
          )}
          <div style={{ fontSize: 11.5, color: '#94a3b8', lineHeight: 1.6, fontStyle: 'italic' }}>
            📖 Refer to page {diag.page} of your textbook for this figure.
          </div>

          {/* Phase 29: Context from textbook */}
          {diag.context_text?.trim() && (
            <ContextAccordion contextText={diag.context_text.trim()} />
          )}
        </div>
      </div>
    </div>
  )
}

// ── Public component ──────────────────────────────────────────────────────────
export default function DiagramCard({ diag, index }: { diag: AskDiagram; index: number }) {
  // Show real image for /uploads/ relative paths and absolute http URLs
  if (isDisplayableUrl(diag.image_url)) {
    return <ImageFigureCard diag={diag} index={index} />
  }
  // Fall back to metadata card
  return <MetadataFigureCard diag={diag} index={index} />
}

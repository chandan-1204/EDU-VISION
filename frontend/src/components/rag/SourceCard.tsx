/**
 * src/components/rag/SourceCard.tsx — Phase 29
 * -----------------------------------------------
 * Renders a single RAG source citation.
 *
 * Phase 29 additions:
 *  - Collapsible "Evidence Excerpt" accordion when `snippet` is present.
 *    The snippet is the first ~300 chars of the retrieved chunk text.
 *    Clearly labeled as a textbook excerpt — never fabricated.
 *
 * Rules:
 *  - Shows document name, page, relevance bar, relevance score.
 *  - Colour-coded per index. Hover lift effect.
 *  - Snippet accordion only shown when backend provides it.
 *  - Never fabricates missing source data.
 */

import { useState } from 'react'
import type { AskSourceItem } from '../../services/api'

const PALETTE = ['#6366f1', '#3b82f6', '#06b6d4', '#8b5cf6', '#f59e0b', '#10b981']
const col = (i: number) => PALETTE[i % PALETTE.length]

interface SourceCardProps {
  source: AskSourceItem
  index: number
  total: number
}

// Guess doc type from filename extension / name heuristic
function guessDocType(source: string): { label: string; icon: string } {
  const lower = source.toLowerCase()
  if (lower.includes('question') || lower.includes('qp') || lower.includes('exam')) return { label: 'Question Paper', icon: '📋' }
  if (lower.includes('scheme') || lower.includes('solution')) return { label: 'Scheme', icon: '📝' }
  if (lower.includes('note') || lower.includes('lecture')) return { label: 'Notes', icon: '📓' }
  if (lower.includes('book') || lower.includes('text')) return { label: 'Textbook', icon: '📚' }
  return { label: 'Document', icon: '📄' }
}

export default function SourceCard({ source, index, total }: SourceCardProps) {
  const color = col(index)
  const { label, icon } = guessDocType(source.source)
  const relevancePct = source.score != null ? Math.round(source.score * 100) : null
  const hasSnippet = Boolean(source.snippet?.trim())
  const [snippetOpen, setSnippetOpen] = useState(false)

  // Shorten long filenames
  const displayName = source.source.length > 48
    ? source.source.slice(0, 45) + '…'
    : source.source

  return (
    <div
      style={{
        borderRadius: 11,
        border: `1.5px solid ${color}22`,
        background: 'rgba(248,250,252,.9)',
        marginBottom: index < total - 1 ? 8 : 0,
        overflow: 'hidden',
        transition: 'border-color .15s, box-shadow .15s, transform .15s',
      }}
      onMouseEnter={e => {
        e.currentTarget.style.borderColor = `${color}55`
        e.currentTarget.style.boxShadow = `0 4px 16px ${color}18`
        e.currentTarget.style.transform = 'translateY(-1px)'
      }}
      onMouseLeave={e => {
        e.currentTarget.style.borderColor = `${color}22`
        e.currentTarget.style.boxShadow = 'none'
        e.currentTarget.style.transform = 'translateY(0)'
      }}
    >
      {/* ── Main row ── */}
      <div style={{ display: 'flex', gap: 10, padding: '11px 12px' }}>
        {/* Icon */}
        <div style={{
          width: 34, height: 34, borderRadius: 9, flexShrink: 0,
          background: `${color}12`, border: `1px solid ${color}28`,
          display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16,
        }}>
          {icon}
        </div>

        {/* Content */}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{
            fontSize: 12.5, fontWeight: 600, color: '#0f172a',
            whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
            marginBottom: 2,
          }}
            title={source.source}
          >
            {displayName}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <span style={{ fontSize: 11, color: '#64748b' }}>Page {source.page}</span>
            <span style={{
              fontSize: 10.5, fontWeight: 600, color,
              background: `${color}12`, padding: '1px 7px', borderRadius: 20,
            }}>
              {label}
            </span>
          </div>

          {/* Relevance bar */}
          {relevancePct !== null && (
            <div style={{ marginTop: 6 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 3 }}>
                <span style={{ fontSize: 10, color: '#94a3b8' }}>Relevance</span>
                <span style={{ fontSize: 10, fontWeight: 600, color }}>{relevancePct}%</span>
              </div>
              <div style={{
                height: 3, borderRadius: 2, background: `${color}18`, overflow: 'hidden',
              }}>
                <div style={{
                  height: '100%', width: `${relevancePct}%`,
                  background: `linear-gradient(90deg, ${color}88, ${color})`,
                  borderRadius: 2,
                  animation: 'barFill .6s ease forwards',
                }} />
              </div>
            </div>
          )}

          {/* ── Snippet toggle button (Phase 29) ── */}
          {hasSnippet && (
            <button
              onClick={() => setSnippetOpen(o => !o)}
              style={{
                marginTop: 8,
                display: 'inline-flex',
                alignItems: 'center',
                gap: 5,
                padding: '3px 9px',
                borderRadius: 20,
                border: `1px solid ${color}30`,
                background: snippetOpen ? `${color}0e` : 'transparent',
                color: color,
                fontSize: 10.5,
                fontWeight: 600,
                fontFamily: 'Inter,sans-serif',
                cursor: 'pointer',
                transition: 'all .12s',
              }}
              aria-expanded={snippetOpen}
            >
              <svg
                width="10" height="10"
                viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
                style={{ transition: 'transform .15s', transform: snippetOpen ? 'rotate(90deg)' : 'rotate(0deg)' }}
              >
                <polyline points="9 18 15 12 9 6" />
              </svg>
              {snippetOpen ? 'Hide excerpt' : 'Show excerpt'}
            </button>
          )}
        </div>
      </div>

      {/* ── Collapsible excerpt accordion (Phase 29) ── */}
      {hasSnippet && snippetOpen && (
        <div style={{
          padding: '10px 14px 12px',
          borderTop: `1px solid ${color}18`,
          background: `${color}06`,
          animation: 'fadeIn .15s ease',
        }}>
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: 6,
            marginBottom: 7,
          }}>
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
              <polyline points="14 2 14 8 20 8"/>
            </svg>
            <span style={{
              fontSize: 9.5, fontWeight: 800, color, letterSpacing: '.5px',
              textTransform: 'uppercase',
            }}>
              Textbook Excerpt — Page {source.page}
            </span>
          </div>
          <p className="rag-snippet-text">
            {source.snippet}
          </p>
        </div>
      )}
    </div>
  )
}

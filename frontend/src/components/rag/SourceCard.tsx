/**
 * src/components/rag/SourceCard.tsx — Phase 28.2
 * -----------------------------------------------
 * Renders a single RAG source citation.
 * Shows document name, page, relevance bar, and relevance score.
 * Colour-coded per index. Hover lift effect.
 */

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

  // Shorten long filenames
  const displayName = source.source.length > 48
    ? source.source.slice(0, 45) + '…'
    : source.source

  return (
    <div
      style={{
        display: 'flex',
        gap: 10,
        padding: '11px 12px',
        borderRadius: 11,
        background: 'rgba(248,250,252,.9)',
        border: `1.5px solid ${color}22`,
        marginBottom: index < total - 1 ? 8 : 0,
        transition: 'border-color .15s, box-shadow .15s, transform .15s',
        cursor: 'default',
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
      </div>
    </div>
  )
}

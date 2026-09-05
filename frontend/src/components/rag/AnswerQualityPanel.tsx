/**
 * src/components/rag/AnswerQualityPanel.tsx — Phase 28.2
 * -------------------------------------------------------
 * Renders `answer_quality` dict as animated progress bars.
 *
 * Known score keys (0–1 floats):
 *   overall_score, grounding_score, structure_score,
 *   diagram_score, equation_score, depth_score,
 *   scheme_coverage, requirement_coverage
 *
 * Colour coding:
 *   >= 0.80  → green  (#10b981)
 *   >= 0.50  → amber  (#f59e0b)
 *   <  0.50  → red    (#ef4444)
 *
 * Missing / non-numeric keys are skipped.
 * Non-0–1 booleans/strings rendered as plain text rows.
 */

// ── Score bar row ─────────────────────────────────────────────────────────────
const SCORE_KEYS: { key: string; label: string }[] = [
  { key: 'overall_score',        label: 'Overall Quality' },
  { key: 'grounding_score',      label: 'Grounding' },
  { key: 'requirement_coverage', label: 'Requirement Coverage' },
  { key: 'scheme_coverage',      label: 'Scheme Coverage' },
  { key: 'structure_score',      label: 'Structure' },
  { key: 'depth_score',          label: 'Depth' },
  { key: 'diagram_score',        label: 'Diagram Coverage' },
  { key: 'equation_score',       label: 'Equation Accuracy' },
]

function scoreColor(v: number): string {
  if (v >= 0.8) return '#10b981'
  if (v >= 0.5) return '#f59e0b'
  return '#ef4444'
}

function ScoreBar({ label, value }: { label: string; value: number }) {
  const pct = Math.round(value * 100)
  const color = scoreColor(value)
  const blocks = Math.round(pct / 5)   // 0–20 filled blocks
  const total = 20

  return (
    <div style={{ marginBottom: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
        <span style={{ fontSize: 12, color: '#374151', fontWeight: 500 }}>{label}</span>
        <span style={{ fontSize: 12, fontWeight: 700, color }}>{pct}%</span>
      </div>
      <div style={{ display: 'flex', gap: 2, alignItems: 'center' }}>
        {Array.from({ length: total }).map((_, i) => (
          <div
            key={i}
            style={{
              flex: 1, height: 6, borderRadius: 2,
              background: i < blocks ? color : `${color}20`,
              transition: `background .3s ease ${i * 18}ms`,
            }}
          />
        ))}
      </div>
    </div>
  )
}

// ── Text row for non-numeric fields ──────────────────────────────────────────
function TextRow({ label, value }: { label: string; value: string }) {
  return (
    <div style={{
      display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start',
      padding: '6px 0', borderBottom: '1px solid rgba(226,232,240,.5)', gap: 10,
    }}>
      <span style={{ fontSize: 11.5, color: '#64748b', textTransform: 'capitalize', flexShrink: 0 }}>
        {label.replace(/_/g, ' ')}
      </span>
      <span style={{ fontSize: 11.5, fontWeight: 600, color: '#0f172a', textAlign: 'right', maxWidth: '55%', wordBreak: 'break-word' }}>
        {value}
      </span>
    </div>
  )
}

// ── Main component ────────────────────────────────────────────────────────────
interface AnswerQualityPanelProps {
  data: Record<string, unknown>
}

export default function AnswerQualityPanel({ data }: AnswerQualityPanelProps) {
  if (!data || !Object.keys(data).length) return null

  const renderedKeys = new Set<string>()
  const bars: React.ReactNode[] = []
  const texts: React.ReactNode[] = []

  // Known score bars first
  for (const { key, label } of SCORE_KEYS) {
    const val = data[key]
    if (val === undefined || val === null) continue
    renderedKeys.add(key)
    const num = typeof val === 'number' ? val : parseFloat(String(val))
    if (!isNaN(num) && num >= 0 && num <= 1) {
      bars.push(<ScoreBar key={key} label={label} value={num} />)
    }
  }

  // Remaining fields as text rows
  for (const [k, v] of Object.entries(data)) {
    if (renderedKeys.has(k)) continue
    if (v === null || v === undefined) continue
    const str = typeof v === 'object' ? JSON.stringify(v) : String(v)
    if (!str || str === '{}' || str === '[]') continue
    texts.push(
      <TextRow key={k} label={k.replace(/_/g, ' ')} value={str} />
    )
  }

  if (!bars.length && !texts.length) return null

  return (
    <div>
      {bars.length > 0 && <div style={{ marginBottom: texts.length ? 12 : 0 }}>{bars}</div>}
      {texts.length > 0 && <div>{texts}</div>}
    </div>
  )
}

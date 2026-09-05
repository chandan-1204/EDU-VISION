/**
 * src/components/rag/StudyIntelligencePanel.tsx — Phase 28.2
 * -----------------------------------------------------------
 * Renders the `study_intelligence` dict from AskResponse as rich subsections.
 *
 * Known key groups:
 *  - Topic arrays      → chip tags (covered_topics, related_topics, revision_topics, priority_topics)
 *  - Question arrays   → bullet list (recommended_questions, must_practice_questions)
 *  - String fields     → badge/text (exam_focus, difficulty, exam_prediction)
 *  - Numeric fields    → badge (recommended_marks, difficulty_score)
 *  - Guidance strings  → blockquote style (scheme_guidance, previous_question_intelligence)
 *  - Unknown fields    → key-value row
 *
 * Rules:
 *  - Only renders present, non-empty fields
 *  - Never invents missing values
 *  - Handles nested objects gracefully
 */

const PALETTE = ['#6366f1', '#06b6d4', '#10b981', '#f59e0b', '#8b5cf6', '#3b82f6']
const pc = (i: number) => PALETTE[i % PALETTE.length]

// Groups define how to render by key name pattern
interface GroupDef {
  keys: string[]
  label: string
  render: 'chips' | 'bullets' | 'badge' | 'quote' | 'number'
  color?: string
}

const GROUPS: GroupDef[] = [
  { keys: ['covered_topics', 'topics_covered'],           label: 'Covered Topics',       render: 'chips',   color: '#10b981' },
  { keys: ['related_topics'],                             label: 'Related Topics',        render: 'chips',   color: '#06b6d4' },
  { keys: ['revision_topics', 'topics_to_revise'],        label: 'Revision Topics',       render: 'chips',   color: '#f59e0b' },
  { keys: ['priority_topics'],                            label: 'Priority Topics',       render: 'chips',   color: '#6366f1' },
  { keys: ['recommended_questions', 'practice_questions', 'must_practice_questions'], label: 'Recommended Questions', render: 'bullets', color: '#8b5cf6' },
  { keys: ['exam_focus', 'focus_area'],                   label: 'Exam Focus',            render: 'badge',   color: '#6366f1' },
  { keys: ['difficulty', 'difficulty_level'],             label: 'Difficulty',            render: 'badge',   color: '#f59e0b' },
  { keys: ['exam_prediction', 'prediction'],              label: 'Exam Prediction',       render: 'badge',   color: '#3b82f6' },
  { keys: ['recommended_marks', 'marks'],                 label: 'Recommended Marks',     render: 'number',  color: '#10b981' },
  { keys: ['scheme_guidance', 'scheme_notes'],            label: 'Scheme Guidance',       render: 'quote',   color: '#64748b' },
  { keys: ['previous_question_intelligence', 'prev_q'],   label: 'Previous Q Intelligence', render: 'quote', color: '#64748b' },
]

// Helpers
function isStringArray(v: unknown): v is string[] {
  return Array.isArray(v) && v.every(x => typeof x === 'string')
}

function toStringArray(v: unknown): string[] {
  if (isStringArray(v)) return v
  if (typeof v === 'string') return v.split(',').map(s => s.trim()).filter(Boolean)
  return []
}

function toString(v: unknown): string {
  if (typeof v === 'string') return v
  if (typeof v === 'number') return String(v)
  if (Array.isArray(v)) return v.join(', ')
  if (v && typeof v === 'object') return JSON.stringify(v)
  return ''
}

// ── Sub-renderers ─────────────────────────────────────────────────────────────
function ChipsSection({ label, items, color }: { label: string; items: string[]; color: string }) {
  if (!items.length) return null
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={subLabel}>{label}</div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
        {items.map((t, i) => (
          <span key={i} style={{
            fontSize: 11.5, fontWeight: 600,
            color, background: `${color}14`, border: `1px solid ${color}30`,
            padding: '3px 10px', borderRadius: 20,
          }}>
            {t}
          </span>
        ))}
      </div>
    </div>
  )
}

function BulletsSection({ label, items, color }: { label: string; items: string[]; color: string }) {
  if (!items.length) return null
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={subLabel}>{label}</div>
      <ul style={{ margin: 0, padding: 0, listStyle: 'none' }}>
        {items.map((q, i) => (
          <li key={i} style={{ display: 'flex', gap: 8, alignItems: 'flex-start', marginBottom: 5 }}>
            <span style={{ fontSize: 12, color, fontWeight: 700, flexShrink: 0, marginTop: 2 }}>›</span>
            <span style={{ fontSize: 12.5, color: '#374151', lineHeight: 1.6 }}>{q}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

function BadgeSection({ label, value, color }: { label: string; value: string; color: string }) {
  if (!value) return null
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={subLabel}>{label}</div>
      <span style={{
        display: 'inline-block', fontSize: 12.5, fontWeight: 600,
        color, background: `${color}14`, border: `1px solid ${color}30`,
        padding: '4px 12px', borderRadius: 8,
      }}>
        {value}
      </span>
    </div>
  )
}

function NumberSection({ label, value, color }: { label: string; value: string; color: string }) {
  if (!value) return null
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={subLabel}>{label}</div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <span style={{
          fontSize: 20, fontWeight: 800, color,
          background: `${color}10`, padding: '4px 14px', borderRadius: 10,
        }}>
          {value}
        </span>
        <span style={{ fontSize: 11.5, color: '#94a3b8' }}>marks</span>
      </div>
    </div>
  )
}

function QuoteSection({ label, value }: { label: string; value: string }) {
  if (!value) return null
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={subLabel}>{label}</div>
      <div style={{
        padding: '9px 12px', borderLeft: '3px solid #cbd5e1',
        background: 'rgba(241,245,249,.8)', borderRadius: '0 8px 8px 0',
      }}>
        <p style={{ fontSize: 12.5, color: '#374151', lineHeight: 1.65, margin: 0, fontStyle: 'italic' }}>
          {value}
        </p>
      </div>
    </div>
  )
}

function KVSection({ keyName, value, colorIdx }: { keyName: string; value: string; colorIdx: number }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', padding: '6px 0', borderBottom: '1px solid rgba(226,232,240,.5)', gap: 12 }}>
      <span style={{ fontSize: 11.5, color: '#64748b', textTransform: 'capitalize', flexShrink: 0 }}>
        {keyName.replace(/_/g, ' ')}
      </span>
      <span style={{ fontSize: 11.5, fontWeight: 600, color: pc(colorIdx), textAlign: 'right', maxWidth: '60%', wordBreak: 'break-word' }}>
        {value}
      </span>
    </div>
  )
}

// ── Styles ────────────────────────────────────────────────────────────────────
const subLabel: React.CSSProperties = {
  fontSize: 10.5, fontWeight: 700, color: '#94a3b8',
  textTransform: 'uppercase', letterSpacing: '.5px', marginBottom: 7,
}

// ── Main component ────────────────────────────────────────────────────────────
interface StudyIntelligencePanelProps {
  data: Record<string, unknown>
}

export default function StudyIntelligencePanel({ data }: StudyIntelligencePanelProps) {
  if (!data || !Object.keys(data).length) return null

  const rendered = new Set<string>()
  const sections: React.ReactNode[] = []

  GROUPS.forEach((group, gi) => {
    for (const key of group.keys) {
      const val = data[key]
      if (val === undefined || val === null) continue
      rendered.add(key)

      const color = group.color ?? pc(gi)

      if (group.render === 'chips') {
        const items = toStringArray(val)
        if (items.length) sections.push(<ChipsSection key={key} label={group.label} items={items} color={color} />)
      } else if (group.render === 'bullets') {
        const items = toStringArray(val)
        if (items.length) sections.push(<BulletsSection key={key} label={group.label} items={items} color={color} />)
      } else if (group.render === 'badge') {
        const str = toString(val)
        if (str) sections.push(<BadgeSection key={key} label={group.label} value={str} color={color} />)
      } else if (group.render === 'number') {
        const str = toString(val)
        if (str) sections.push(<NumberSection key={key} label={group.label} value={str} color={color} />)
      } else if (group.render === 'quote') {
        const str = toString(val)
        if (str) sections.push(<QuoteSection key={key} label={group.label} value={str} />)
      }
      break // only render first matching key per group
    }
  })

  // Remaining unknown keys
  let kvIdx = 0
  for (const [k, v] of Object.entries(data)) {
    if (rendered.has(k)) continue
    const str = toString(v)
    if (!str || str === '{}' || str === '[]') continue
    sections.push(<KVSection key={k} keyName={k} value={str} colorIdx={kvIdx} />)
    kvIdx++
  }

  if (!sections.length) return null

  return <div style={{ paddingTop: 2 }}>{sections}</div>
}

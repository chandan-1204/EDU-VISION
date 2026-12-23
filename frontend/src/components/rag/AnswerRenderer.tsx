/**
 * src/components/rag/AnswerRenderer.tsx — Phase 28.2 (revised)
 * --------------------------------------------------------------
 * Block-level Markdown renderer for backend RAG answers.
 *
 * Typography targets (Phase 28.2):
 *   h1: 22px / 700 weight
 *   h2: 18px / 700 weight
 *   h3: 15.5px / 700 weight
 *   body: 15px / 1.8 line-height
 *   lists: 14.5px / comfortable vertical spacing
 *   tables: 13.5px / scrollable wrapper
 *   equations: monospace block, left-accent border
 *
 * Equation handling:
 *   - Unicode normalisation: ˆ→^, −→-, ·→×, U+2212→-, U+00B7→×
 *   - looksLikeEquation() heuristic: detects math-heavy lines
 *   - Rendered in .rag-equation-wrap/.rag-equation CSS classes
 *   - Falls back to plain paragraph text if uncertain
 *   - Never alters the factual content of equations
 */

import React from 'react'

// ---------------------------------------------------------------------------
// Safe inline formatting (pure React nodes — no raw HTML injection)
// ---------------------------------------------------------------------------
const SAFE_LINK_RE = /^(?:https?:\/\/|mailto:|\/(?!\/)|#)/i

const INLINE_TOKEN_RE =
  /(\$([^$\n]+)\$|\*\*([^*\n]+?)\*\*|__([^_\n]+?)__|`([^`\n]+)`|\[([^\]\n]+)\]\(([^)\s]+)\)|(?<!\w)\*([^*\n]+?)\*(?!\w)|(?<!\w)_([^_\n]+?)_(?!\w))/g

function renderInline(text: string, keyPrefix = 'in'): React.ReactNode[] {
  const nodes: React.ReactNode[] = []
  let lastIndex = 0
  let match: RegExpExecArray | null
  let tokenIdx = 0

  INLINE_TOKEN_RE.lastIndex = 0
  while ((match = INLINE_TOKEN_RE.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index))
    }

    const k = `${keyPrefix}-${tokenIdx++}`
    if (match[2] !== undefined) {
      // Inline math: $E = mc^2$
      nodes.push(
        <code
          key={k}
          style={{
            fontFamily: "'JetBrains Mono',monospace",
            fontSize: '12.5px',
            background: 'rgba(99,102,241,.08)',
            padding: '1.5px 5px',
            borderRadius: '4px',
            color: '#4f46e5',
            fontWeight: 600,
          }}
        >
          {match[2]}
        </code>
      )
    } else if (match[3] !== undefined || match[4] !== undefined) {
      // Bold: **text** or __text__
      const inner = match[3] ?? match[4]
      nodes.push(
        <strong key={k} style={{ fontWeight: 700, color: '#0f172a' }}>
          {renderInline(inner, k)}
        </strong>
      )
    } else if (match[5] !== undefined) {
      // Inline code: `code`
      nodes.push(
        <code
          key={k}
          style={{
            fontFamily: "'JetBrains Mono','Fira Code',monospace",
            fontSize: '12.5px',
            background: '#f1f5f9',
            padding: '2px 6px',
            borderRadius: '4px',
            color: '#0f172a',
            border: '1px solid #e2e8f0',
            fontWeight: 500,
          }}
        >
          {match[5]}
        </code>
      )
    } else if (match[6] !== undefined && match[7] !== undefined) {
      // Link: [label](href) — strictly allow-list safe URL schemes only
      const label = match[6]
      const href = match[7].trim()
      if (SAFE_LINK_RE.test(href)) {
        const isExternal = /^https?:\/\//i.test(href)
        nodes.push(
          <a
            key={k}
            href={href}
            target={isExternal ? '_blank' : undefined}
            rel={isExternal ? 'noopener noreferrer' : undefined}
            style={{ color: '#4f46e5', textDecoration: 'underline', fontWeight: 500 }}
          >
            {label}
          </a>
        )
      } else {
        // Unsafe scheme (javascript:, data:, vbscript:, etc.) rendered inertly as plain text
        nodes.push(label)
      }
    } else if (match[8] !== undefined || match[9] !== undefined) {
      // Italic: *text* or word-bounded _text_ (does not mangle snake_case identifiers)
      const inner = match[8] ?? match[9]
      nodes.push(
        <em key={k} style={{ color: '#475569' }}>
          {renderInline(inner, k)}
        </em>
      )
    }

    lastIndex = INLINE_TOKEN_RE.lastIndex
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex))
  }
  return nodes
}

// ---------------------------------------------------------------------------
// Equation normalisation
// ---------------------------------------------------------------------------
export function cleanEquation(raw: string): string {
  let s = raw.replace(/^\$\$|\$\$$/g, '').trim()
  s = s.replace(/\\text\{([^}]+)\}/g, '$1')
  s = s.replace(/\\sum/g, '∑')
  s = s.replace(/\\times/g, '×')
  s = s.replace(/\\cdot/g, '·')
  s = s.replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, '($1) / ($2)')
  s = s.replace(/\\left|\\right/g, '')
  return s
    .replace(/ˆ/g, '^')
    .replace(/−/g, '-')
    .replace(/·/g, '×')
    .replace(/\u2212/g, '-')   // Unicode MINUS SIGN
    .replace(/\u00b7/g, '×')   // MIDDLE DOT
    .replace(/\u02c6/g, '^')   // MODIFIER LETTER CIRCUMFLEX
    .replace(/\u2019/g, "'")   // RIGHT SINGLE QUOTATION MARK
    .trim()
}

function looksLikeEquation(line: string): boolean {
  const s = line.trim()
  if (!s || s.length > 300) return false
  if (s.startsWith('$$') || s.endsWith('$$') || s.startsWith('\\[') || s.startsWith('\\begin{equation}')) return true

  const mathChars = /[=\^∑∫√≤≥≠±→←↔∝∀∃∈∉∩∪⊂⊃⊕⊖αβγδεζηθικλμνξοπρστυφχψωΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ]/
  const hasEqNum  = /\(\d+[-–]\d+\)/.test(s)  // (9-8) style
  const hasGreek  = /[αβγδεζηθλμπρσφψω]/i.test(s)
  const hasLatexMath = /\\(?:frac|sum|sqrt|times|cdot|alpha|beta|sigma|mu|pi)/.test(s)

  // Short symbolic lines with few regular words
  const words = (s.match(/[a-zA-Z]{4,}/g) ?? []).length
  const isShortSymbolic = s.length < 120 && words <= 3 && mathChars.test(s)

  return hasEqNum || hasGreek || hasLatexMath || isShortSymbolic
}

// ---------------------------------------------------------------------------
// Block type union
// ---------------------------------------------------------------------------
type Block =
  | { type: 'heading';    level: 1|2|3; text: string }
  | { type: 'paragraph';  text: string }
  | { type: 'bullet';     items: string[] }
  | { type: 'ordered';    items: string[] }
  | { type: 'table';      headers: string[]; rows: string[][] }
  | { type: 'code';       lang: string; text: string }
  | { type: 'blockquote'; text: string }
  | { type: 'equation';   text: string }
  | { type: 'divider' }

// ---------------------------------------------------------------------------
// Parser
// ---------------------------------------------------------------------------
function parseBlocks(raw: string): Block[] {
  const lines  = raw.split('\n')
  const blocks: Block[] = []
  let i = 0

  while (i < lines.length) {
    const line    = lines[i]
    const trimmed = line.trim()

    if (!trimmed) { i++; continue }

    // ── Fenced code block ──
    if (trimmed.startsWith('```')) {
      const lang: string = trimmed.slice(3).trim()
      const code: string[] = []
      i++
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        code.push(lines[i]); i++
      }
      i++ // closing ```
      blocks.push({ type: 'code', lang, text: code.join('\n') })
      continue
    }

    // ── Heading ──
    const hm = trimmed.match(/^(#{1,4})\s+(.+)$/)
    if (hm) {
      const lvl = Math.min(hm[1].length, 3) as 1|2|3
      blocks.push({ type: 'heading', level: lvl, text: hm[2] })
      i++; continue
    }

    // ── Blockquote ──
    if (trimmed.startsWith('> ')) {
      const ql: string[] = []
      while (i < lines.length && lines[i].trim().startsWith('> ')) {
        ql.push(lines[i].trim().slice(2)); i++
      }
      blocks.push({ type: 'blockquote', text: ql.join(' ') })
      continue
    }

    // ── Table (header line | separator with dashes | rows) ──
    const isTableSep = (s: string) =>
      /^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$/.test(s) && s.includes('-')
    if (trimmed.includes('|') && isTableSep(lines[i+1]?.trim() ?? '')) {
      const tl: string[] = []
      while (i < lines.length && lines[i].trim().includes('|')) {
        tl.push(lines[i].trim()); i++
      }
      if (tl.length >= 2) {
        const parseRow = (r: string) => r.replace(/^\||\|$/g, '').split('|').map(c => c.trim())
        blocks.push({ type: 'table', headers: parseRow(tl[0]), rows: tl.slice(2).map(parseRow) })
        continue
      }
    }

    // ── Unordered list ──
    if (/^[-*•]\s/.test(trimmed)) {
      const items: string[] = []
      while (i < lines.length && /^[-*•]\s/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*•]\s+/, '')); i++
      }
      blocks.push({ type: 'bullet', items })
      continue
    }

    // ── Ordered list ──
    if (/^\d+[.)]\s/.test(trimmed)) {
      const items: string[] = []
      while (i < lines.length && /^\d+[.)]\s/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+[.)]\s+/, '')); i++
      }
      blocks.push({ type: 'ordered', items })
      continue
    }

    // ── Horizontal rule ──
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      blocks.push({ type: 'divider' }); i++; continue
    }

    // ── Equation ──
    if (looksLikeEquation(trimmed)) {
      blocks.push({ type: 'equation', text: cleanEquation(trimmed) })
      i++; continue
    }

    // ── Paragraph (accumulate non-special consecutive lines) ──
    const pl: string[] = []
    while (
      i < lines.length && lines[i].trim() &&
      !/^#{1,4}\s/.test(lines[i].trim()) &&
      !/^[-*•]\s/.test(lines[i].trim()) &&
      !/^\d+[.)]\s/.test(lines[i].trim()) &&
      !lines[i].trim().startsWith('> ') &&
      !lines[i].trim().startsWith('```') &&
      !(lines[i].trim().includes('|') && /^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$/.test(lines[i+1]?.trim() ?? '')) &&
      !/^(-{3,}|\*{3,}|_{3,})$/.test(lines[i].trim()) &&
      !looksLikeEquation(lines[i].trim())
    ) { pl.push(lines[i]); i++ }
    if (pl.length) blocks.push({ type: 'paragraph', text: pl.join(' ') })
  }

  return blocks
}

// ---------------------------------------------------------------------------
// Block renderers
// ---------------------------------------------------------------------------
function RenderHeading({ level, text }: { level: 1|2|3; text: string }) {
  const sizes:   Record<number,string> = { 1: '19px',    2: '16.5px',   3: '15px' }
  const margins: Record<number,string> = { 1: '18px 0 8px', 2: '14px 0 6px', 3: '12px 0 4px' }
  const padLeft: Record<number,string> = { 1: '10px',    2: '8px',   3: '8px' }
  const borders: Record<number,string> = {
    1: '3.5px solid #6366f1',
    2: '3px solid #06b6d4',
    3: '3px solid #8b5cf6',
  }
  const colors: Record<number,string> = {
    1: '#0f172a',
    2: '#1e293b',
    3: '#312e81',
  }
  return (
    <div
      style={{
        fontSize: sizes[level], fontWeight: 700, color: colors[level],
        margin: margins[level], lineHeight: 1.45, letterSpacing: '-0.2px',
        paddingLeft: padLeft[level],
        borderLeft: borders[level],
      }}
    >
      {renderInline(text, `h${level}`)}
    </div>
  )
}

function RenderParagraph({ text }: { text: string }) {
  return (
    <p
      style={{ fontSize: 14, color: '#334151', lineHeight: 1.75, margin: '0 0 10px 0' }}
    >
      {renderInline(text, 'p')}
    </p>
  )
}

function RenderBullet({ items }: { items: string[] }) {
  return (
    <ul style={{ margin: '6px 0 12px 0', paddingLeft: 0, listStyle: 'none' }}>
      {items.map((item, i) => (
        <li key={i} style={{ display: 'flex', gap: 9, alignItems: 'flex-start', marginBottom: 5 }}>
          <span style={{
            color: '#6366f1', fontSize: 16, fontWeight: 800, flexShrink: 0, lineHeight: 1.3,
          }}>•</span>
          <span style={{ fontSize: 14, color: '#334151', lineHeight: 1.7 }}>
            {renderInline(item, `ul-${i}`)}
          </span>
        </li>
      ))}
    </ul>
  )
}

function RenderOrdered({ items }: { items: string[] }) {
  return (
    <ol style={{ margin: '6px 0 12px 0', paddingLeft: 0, listStyle: 'none' }}>
      {items.map((item, i) => (
        <li key={i} style={{ display: 'flex', gap: 10, alignItems: 'flex-start', marginBottom: 6 }}>
          <span style={{
            minWidth: 22, height: 22, borderRadius: 6, flexShrink: 0,
            background: 'linear-gradient(135deg,rgba(6,182,212,.15),rgba(99,102,241,.15))',
            color: '#4f46e5', fontSize: 11, fontWeight: 700,
            display: 'flex', alignItems: 'center', justifyContent: 'center', marginTop: 2,
          }}>
            {i + 1}
          </span>
          <span style={{ fontSize: 14, color: '#334151', lineHeight: 1.7 }}>
            {renderInline(item, `ol-${i}`)}
          </span>
        </li>
      ))}
    </ol>
  )
}

function RenderTable({ headers, rows }: { headers: string[]; rows: string[][] }) {
  return (
    <div className="rag-table-wrap" style={{ margin: '12px 0 16px', borderRadius: 10, overflow: 'hidden' }}>
      <table className="rag-table">
        <thead>
          <tr>
            {headers.map((h, i) => (
              <th key={i}>{renderInline(h, `th-${i}`)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, ri) => (
            <tr key={ri}>
              {row.map((cell, ci) => (
                <td key={ci}>{renderInline(cell, `td-${ri}-${ci}`)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function RenderCode({ lang, text }: { lang: string; text: string }) {
  const [copied, setCopied] = React.useState(false)

  const handleCopy = () => {
    navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div style={{ margin: '12px 0 16px', borderRadius: 10, overflow: 'hidden', border: '1px solid rgba(226,232,240,.9)', boxShadow: '0 2px 10px rgba(0,0,0,.04)' }}>
      <div style={{ background: '#1e293b', padding: '7px 14px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: 11.5, color: '#94a3b8', fontFamily: 'monospace', fontWeight: 600, letterSpacing: '.2px' }}>
          {lang || 'code'}
        </span>
        <button
          type="button"
          onClick={handleCopy}
          style={{ background: 'none', border: 'none', color: copied ? '#34d399' : '#94a3b8', cursor: 'pointer', fontSize: 11, fontWeight: 600 }}
        >
          {copied ? '✓ Copied' : '📋 Copy'}
        </button>
      </div>
      <pre style={{ background: '#0f172a', padding: '14px 16px', margin: 0, overflowX: 'auto', fontSize: 13, color: '#e2e8f0', lineHeight: 1.65, fontFamily: "'JetBrains Mono','Fira Code',monospace" }}>
        {text}
      </pre>
    </div>
  )
}

function RenderBlockquote({ text }: { text: string }) {
  return (
    <div style={{
      margin: '10px 0 14px', padding: '10px 15px',
      borderLeft: '4px solid #06b6d4',
      background: 'rgba(6,182,212,.06)', borderRadius: '0 8px 8px 0',
    }}>
      <p
        style={{ fontSize: 13.5, color: '#334151', lineHeight: 1.7, fontStyle: 'italic', margin: 0 }}
      >
        {renderInline(text, 'bq')}
      </p>
    </div>
  )
}

function RenderEquation({ text }: { text: string }) {
  return (
    <div className="rag-equation-wrap" style={{
      margin: '10px 0 14px',
      padding: '10px 16px',
      background: 'linear-gradient(135deg,rgba(99,102,241,.05),rgba(6,182,212,.05))',
      border: '1px solid rgba(99,102,241,.15)',
      borderLeft: '4px solid #6366f1',
      borderRadius: '0 10px 10px 0',
      overflowX: 'auto',
    }}>
      <code className="rag-equation" style={{
        fontFamily: "'JetBrains Mono','Fira Code',monospace",
        fontSize: 13.5,
        color: '#1e293b',
        fontWeight: 600,
        display: 'block',
      }}>{text}</code>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Main export
// ---------------------------------------------------------------------------
export default function AnswerRenderer({ text }: { text: string }) {
  const blocks = parseBlocks(text)
  return (
    <div className="rag-answer">
      {blocks.map((block, i) => {
        switch (block.type) {
          case 'heading':    return <RenderHeading    key={i} level={block.level} text={block.text} />
          case 'paragraph':  return <RenderParagraph  key={i} text={block.text} />
          case 'bullet':     return <RenderBullet     key={i} items={block.items} />
          case 'ordered':    return <RenderOrdered    key={i} items={block.items} />
          case 'table':      return <RenderTable      key={i} headers={block.headers} rows={block.rows} />
          case 'code':       return <RenderCode       key={i} lang={block.lang} text={block.text} />
          case 'blockquote': return <RenderBlockquote key={i} text={block.text} />
          case 'equation':   return <RenderEquation   key={i} text={block.text} />
          case 'divider':
            return <hr key={i} style={{ border: 'none', borderTop: '1px solid rgba(226,232,240,.8)', margin: '18px 0' }} />
          default: return null
        }
      })}
    </div>
  )
}

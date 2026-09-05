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
// Inline formatting (returns HTML string for dangerouslySetInnerHTML)
// ---------------------------------------------------------------------------
function inlineHtml(text: string): string {
  return text
    .replace(/\*\*(.*?)\*\*/g, '<strong style="font-weight:700;color:#0f172a">$1</strong>')
    .replace(/__(.*?)__/g, '<strong style="font-weight:700;color:#0f172a">$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/_(.*?)_/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g,
      '<code style="font-family:\'JetBrains Mono\',\'Fira Code\',monospace;font-size:12.5px;background:#f1f5f9;padding:1px 6px;border-radius:4px;color:#0f172a;border:1px solid #e2e8f0">$1</code>'
    )
}

// ---------------------------------------------------------------------------
// Equation normalisation
// ---------------------------------------------------------------------------
export function cleanEquation(raw: string): string {
  return raw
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
  if (!s || s.length > 200) return false

  const mathChars = /[=\^∑∫√≤≥≠±→←↔∝∀∃∈∉∩∪⊂⊃⊕⊖αβγδεζηθικλμνξοπρστυφχψωΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ]/
  const hasEqNum  = /\(\d+[-–]\d+\)/.test(s)  // (9-8) style
  const hasGreek  = /[αβγδεζηθλμπρσφψω]/i.test(s)

  // Short symbolic lines with few regular words
  const words = (s.match(/[a-zA-Z]{4,}/g) ?? []).length
  const isShortSymbolic = s.length < 80 && words <= 2 && mathChars.test(s)

  return hasEqNum || hasGreek || isShortSymbolic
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
    const hm = trimmed.match(/^(#{1,3})\s+(.+)$/)
    if (hm) {
      blocks.push({ type: 'heading', level: hm[1].length as 1|2|3, text: hm[2] })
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

    // ── Table (header line | separator | rows) ──
    if (trimmed.includes('|') && /^\|?[-| :]+\|?$/.test(lines[i+1]?.trim() ?? '')) {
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
      !/^#{1,3}\s/.test(lines[i].trim()) &&
      !/^[-*•]\s/.test(lines[i].trim()) &&
      !/^\d+[.)]\s/.test(lines[i].trim()) &&
      !lines[i].trim().startsWith('> ') &&
      !lines[i].trim().startsWith('```') &&
      !lines[i].trim().includes('|') &&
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
  const sizes:   Record<number,string> = { 1: '22px',    2: '18px',   3: '15.5px' }
  const margins: Record<number,string> = { 1: '28px 0 12px', 2: '22px 0 10px', 3: '16px 0 7px' }
  const padLeft: Record<number,string> = { 1: '12px',    2: '10px',   3: '0' }
  const borders: Record<number,string> = {
    1: '4px solid #6366f1',
    2: '3px solid #06b6d4',
    3: 'none',
  }
  return (
    <div
      style={{
        fontSize: sizes[level], fontWeight: 700, color: '#0f172a',
        margin: margins[level], lineHeight: 1.35, letterSpacing: '-0.3px',
        paddingLeft: padLeft[level],
        borderLeft: borders[level],
      }}
      dangerouslySetInnerHTML={{ __html: inlineHtml(text) }}
    />
  )
}

function RenderParagraph({ text }: { text: string }) {
  return (
    <p
      style={{ fontSize: 15, color: '#374151', lineHeight: 1.8, margin: '0 0 14px 0' }}
      dangerouslySetInnerHTML={{ __html: inlineHtml(text) }}
    />
  )
}

function RenderBullet({ items }: { items: string[] }) {
  return (
    <ul style={{ margin: '8px 0 16px 0', paddingLeft: 0, listStyle: 'none' }}>
      {items.map((item, i) => (
        <li key={i} style={{ display: 'flex', gap: 10, alignItems: 'flex-start', marginBottom: 7 }}>
          <span style={{
            color: '#6366f1', fontSize: 14, fontWeight: 700, flexShrink: 0, marginTop: 4, lineHeight: 1,
          }}>•</span>
          <span
            style={{ fontSize: 14.5, color: '#374151', lineHeight: 1.75 }}
            dangerouslySetInnerHTML={{ __html: inlineHtml(item) }}
          />
        </li>
      ))}
    </ul>
  )
}

function RenderOrdered({ items }: { items: string[] }) {
  return (
    <ol style={{ margin: '8px 0 16px 0', paddingLeft: 0, listStyle: 'none' }}>
      {items.map((item, i) => (
        <li key={i} style={{ display: 'flex', gap: 11, alignItems: 'flex-start', marginBottom: 8 }}>
          <span style={{
            minWidth: 24, height: 24, borderRadius: 7, flexShrink: 0,
            background: 'linear-gradient(135deg,rgba(6,182,212,.15),rgba(99,102,241,.15))',
            color: '#6366f1', fontSize: 11.5, fontWeight: 700,
            display: 'flex', alignItems: 'center', justifyContent: 'center', marginTop: 2,
          }}>
            {i + 1}
          </span>
          <span
            style={{ fontSize: 14.5, color: '#374151', lineHeight: 1.75 }}
            dangerouslySetInnerHTML={{ __html: inlineHtml(item) }}
          />
        </li>
      ))}
    </ol>
  )
}

function RenderTable({ headers, rows }: { headers: string[]; rows: string[][] }) {
  return (
    <div className="rag-table-wrap">
      <table className="rag-table">
        <thead>
          <tr>
            {headers.map((h, i) => (
              <th key={i} dangerouslySetInnerHTML={{ __html: inlineHtml(h) }} />
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, ri) => (
            <tr key={ri}>
              {row.map((cell, ci) => (
                <td key={ci} dangerouslySetInnerHTML={{ __html: inlineHtml(cell) }} />
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function RenderCode({ lang, text }: { lang: string; text: string }) {
  return (
    <div style={{ margin: '12px 0 18px', borderRadius: 10, overflow: 'hidden', border: '1px solid rgba(226,232,240,.9)' }}>
      {lang && (
        <div style={{ background: '#1e293b', padding: '7px 16px', fontSize: 11.5, color: '#94a3b8', fontFamily: 'monospace', fontWeight: 600, letterSpacing: '.2px' }}>
          {lang}
        </div>
      )}
      <pre style={{ background: '#0f172a', padding: '16px 18px', margin: 0, overflowX: 'auto', fontSize: 13, color: '#e2e8f0', lineHeight: 1.7, fontFamily: "'JetBrains Mono','Fira Code',monospace" }}>
        {text}
      </pre>
    </div>
  )
}

function RenderBlockquote({ text }: { text: string }) {
  return (
    <div style={{
      margin: '10px 0 16px', padding: '12px 16px',
      borderLeft: '4px solid #06b6d4',
      background: 'rgba(6,182,212,.05)', borderRadius: '0 10px 10px 0',
    }}>
      <p
        style={{ fontSize: 14, color: '#374151', lineHeight: 1.8, fontStyle: 'italic', margin: 0 }}
        dangerouslySetInnerHTML={{ __html: inlineHtml(text) }}
      />
    </div>
  )
}

function RenderEquation({ text }: { text: string }) {
  return (
    <div className="rag-equation-wrap">
      <code className="rag-equation">{text}</code>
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

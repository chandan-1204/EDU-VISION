/**
 * src/components/learning/MorphologyVisualizer.tsx — Phase 28.2
 * --------------------------------------------------------------
 * Interactive Binary Mathematical Morphology Learning Tool.
 *
 * Backed by deterministic mathematical morphology algorithms in morphology.ts:
 *  - EROSION: output(y, x) = 1 iff ALL active SE points hit ON input pixels.
 *  - DILATION: output(y, x) = 1 iff AT LEAST ONE active SE point hits an ON input pixel.
 *  - Deterministic boundary convention: probes outside the image domain are 0 (OFF).
 *  - Supports 4 Shapes: Cross, Square, Ring, L-Shape.
 *  - Supports 2 Sizes: 3×3 and 5×5.
 *  - Educational "Inspect Operation / Cell Mapping" mode for step-by-step reasoning.
 *  - Clearly labeled as "Interactive Visualizer · Not a textbook figure".
 */

import { useState, useCallback, useMemo } from 'react'
import {
  applyErosion,
  applyDilation,
  getSEOffsets,
  getSEMatrix,
  countOnes,
  cloneGrid,
  inspectCell,
  type Grid,
  type Operation,
  type SEShape,
  type SESize,
} from './morphology'

// ── Preset binary images (9×9) ────────────────────────────────────────────────
function makeGrid(pattern: number[][]): Grid {
  return pattern.map(row => row.map(v => v === 1))
}

const PRESETS: Record<string, Grid> = {
  Cross: makeGrid([
    [0,0,0,0,1,0,0,0,0],
    [0,0,0,0,1,0,0,0,0],
    [0,0,0,0,1,0,0,0,0],
    [0,0,0,0,1,0,0,0,0],
    [1,1,1,1,1,1,1,1,1],
    [0,0,0,0,1,0,0,0,0],
    [0,0,0,0,1,0,0,0,0],
    [0,0,0,0,1,0,0,0,0],
    [0,0,0,0,1,0,0,0,0],
  ]),
  Square: makeGrid([
    [0,0,0,0,0,0,0,0,0],
    [0,1,1,1,1,1,1,1,0],
    [0,1,1,1,1,1,1,1,0],
    [0,1,1,1,1,1,1,1,0],
    [0,1,1,1,1,1,1,1,0],
    [0,1,1,1,1,1,1,1,0],
    [0,1,1,1,1,1,1,1,0],
    [0,1,1,1,1,1,1,1,0],
    [0,0,0,0,0,0,0,0,0],
  ]),
  Ring: makeGrid([
    [0,0,0,0,0,0,0,0,0],
    [0,0,1,1,1,1,1,0,0],
    [0,1,1,0,0,0,1,1,0],
    [0,1,0,0,0,0,0,1,0],
    [0,1,0,0,0,0,0,1,0],
    [0,1,0,0,0,0,0,1,0],
    [0,1,1,0,0,0,1,1,0],
    [0,0,1,1,1,1,1,0,0],
    [0,0,0,0,0,0,0,0,0],
  ]),
  'L-Shape': makeGrid([
    [0,0,0,0,0,0,0,0,0],
    [0,1,0,0,0,0,0,0,0],
    [0,1,0,0,0,0,0,0,0],
    [0,1,0,0,0,0,0,0,0],
    [0,1,0,0,0,0,0,0,0],
    [0,1,0,0,0,0,0,0,0],
    [0,1,0,0,0,0,0,0,0],
    [0,1,1,1,1,1,1,0,0],
    [0,0,0,0,0,0,0,0,0],
  ]),
}

const DEFAULT_PRESET = 'Cross'

// ── Structuring Element Preview Component ─────────────────────────────────────
function SEPreview({ shape, size }: { shape: SEShape; size: SESize }) {
  const matrix = useMemo(() => getSEMatrix(shape, size), [shape, size])
  const half = Math.floor(size / 2)

  return (
    <div style={{
      display: 'inline-grid',
      gridTemplateColumns: `repeat(${size}, 14px)`,
      gap: 2,
      background: 'rgba(255,255,255,.7)',
      padding: 3,
      borderRadius: 6,
      border: '1px solid rgba(203,213,225,.6)',
    }}>
      {matrix.map((row, r) =>
        row.map((active, c) => {
          const isAnchor = r === half && c === half
          return (
            <div
              key={`${r}-${c}`}
              title={isAnchor ? 'Anchor / Origin (Center)' : active ? 'Active SE Point' : 'Inactive'}
              style={{
                width: 14,
                height: 14,
                borderRadius: 2,
                background: active
                  ? isAnchor ? '#4f46e5' : 'rgba(99,102,241,.6)'
                  : 'rgba(241,245,249,.8)',
                border: isAnchor
                  ? '1.5px solid #312e81'
                  : active
                  ? '1px solid rgba(99,102,241,.4)'
                  : '1px solid rgba(226,232,240,.6)',
              }}
            />
          )
        })
      )}
    </div>
  )
}

// ── Binary Grid Display Component ─────────────────────────────────────────────
type CellState = 'off' | 'on' | 'added' | 'removed'

interface BinaryGridProps {
  grid: Grid
  refGrid?: Grid
  editable?: boolean
  onToggle?: (y: number, x: number) => void
  onSelectCell?: (y: number, x: number) => void
  selectedCell?: { y: number; x: number } | null
  inspectedFootprint?: Set<string> | null
  label: string
  labelColor?: string
}

function BinaryGrid({
  grid,
  refGrid,
  editable,
  onToggle,
  onSelectCell,
  selectedCell,
  inspectedFootprint,
  label,
  labelColor = '#374151',
}: BinaryGridProps) {
  const W = grid[0]?.length ?? 0

  return (
    <div style={{ textAlign: 'center' }}>
      <div style={{ fontSize: 13, fontWeight: 700, color: labelColor, marginBottom: 10, letterSpacing: '.2px' }}>
        {label}
      </div>

      <div style={{ display: 'inline-grid', gridTemplateColumns: `repeat(${W}, 28px)`, gap: 3 }}>
        {grid.map((row, y) =>
          row.map((cell, x) => {
            let state: CellState = cell ? 'on' : 'off'
            if (refGrid) {
              const ref = refGrid[y]?.[x]
              if (!ref && cell)  state = 'added'
              if (ref  && !cell) state = 'removed'
            }

            const isSelected = selectedCell?.y === y && selectedCell?.x === x
            const isFootprint = inspectedFootprint?.has(`${y},${x}`)

            let bg =
              state === 'on'      ? '#1e293b' :
              state === 'added'   ? '#10b981' :
              state === 'removed' ? '#ef4444' :
              'rgba(241,245,249,.9)'

            let border =
              isSelected          ? '2px solid #6366f1' :
              isFootprint         ? '2px dashed #f59e0b' :
              state === 'added'   ? '1.5px solid #10b981' :
              state === 'removed' ? '1.5px solid #ef4444' :
              '1px solid rgba(203,213,225,.5)'

            if (isFootprint && !cell) {
              bg = 'rgba(254,243,199,.7)'
            }

            return (
              <div
                key={`${y}-${x}`}
                onClick={() => {
                  if (editable && onToggle) onToggle(y, x)
                  if (onSelectCell) onSelectCell(y, x)
                }}
                title={
                  editable
                    ? (cell ? `Pixel (${y},${x}): ON (Click to set OFF)` : `Pixel (${y},${x}): OFF (Click to set ON)`)
                    : `Cell (${y},${x}) ${cell ? 'ON' : 'OFF'} — Click to inspect probe`
                }
                style={{
                  width: 28,
                  height: 28,
                  borderRadius: 5,
                  background: bg,
                  border,
                  cursor: editable || onSelectCell ? 'pointer' : 'default',
                  transition: 'background .1s, transform .1s',
                  transform: isSelected ? 'scale(1.15)' : 'none',
                  boxShadow: isSelected ? '0 0 0 2px rgba(99,102,241,.4)' : 'none',
                  zIndex: isSelected ? 2 : 1,
                  position: 'relative',
                }}
                onMouseEnter={e => {
                  if (editable || onSelectCell) {
                    e.currentTarget.style.transform = 'scale(1.15)'
                  }
                }}
                onMouseLeave={e => {
                  if (!isSelected) {
                    e.currentTarget.style.transform = 'none'
                  }
                }}
              />
            )
          })
        )}
      </div>

      {refGrid && (
        <div style={{ display: 'flex', gap: 12, justifyContent: 'center', marginTop: 10, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 11, color: '#10b981', fontWeight: 700 }}>■ Added by Dilation</span>
          <span style={{ fontSize: 11, color: '#ef4444', fontWeight: 700 }}>■ Removed by Erosion</span>
          <span style={{ fontSize: 11, color: '#1e293b', fontWeight: 700 }}>■ Kept ON</span>
        </div>
      )}
    </div>
  )
}

// ── Main Morphology Visualizer Component ──────────────────────────────────────
export default function MorphologyVisualizer() {
  const [inputGrid, setInputGrid] = useState<Grid>(() => cloneGrid(PRESETS[DEFAULT_PRESET]))
  const [shape, setShape]         = useState<SEShape>('cross')
  const [size, setSize]           = useState<SESize>(3)
  const [operation, setOperation] = useState<Operation>('erosion')
  const [preset, setPreset]       = useState<string>(DEFAULT_PRESET)

  // Interactive cell inspection state
  const [inspectTarget, setInspectTarget] = useState<{ y: number; x: number } | null>({ y: 4, x: 4 })
  const [showInspector, setShowInspector] = useState(true)

  // Deterministic calculation
  const seOffsets = useMemo(() => getSEOffsets(shape, size), [shape, size])

  const resultGrid = useMemo(() => {
    return operation === 'erosion'
      ? applyErosion(inputGrid, seOffsets)
      : applyDilation(inputGrid, seOffsets)
  }, [inputGrid, seOffsets, operation])

  const inputCount  = useMemo(() => countOnes(inputGrid), [inputGrid])
  const resultCount = useMemo(() => countOnes(resultGrid), [resultGrid])
  const delta       = resultCount - inputCount

  // Inspection computation
  const inspection = useMemo(() => {
    if (!inspectTarget) return null
    return inspectCell(inputGrid, inspectTarget.y, inspectTarget.x, operation, shape, size)
  }, [inputGrid, inspectTarget, operation, shape, size])

  // Probed footprint coordinates on input image
  const footprintSet = useMemo(() => {
    if (!inspectTarget || !showInspector) return null
    const set = new Set<string>()
    seOffsets.forEach(({ dy, dx }) => {
      const ny = inspectTarget.y + dy
      const nx = inspectTarget.x + dx
      set.add(`${ny},${nx}`)
    })
    return set
  }, [inspectTarget, seOffsets, showInspector])

  const toggleCell = useCallback((y: number, x: number) => {
    setInputGrid(prev => {
      const g = cloneGrid(prev)
      g[y][x] = !g[y][x]
      return g
    })
    setPreset('Custom')
  }, [])

  const loadPreset = (name: string) => {
    setPreset(name)
    setInputGrid(cloneGrid(PRESETS[name]))
  }

  const opColor = operation === 'erosion' ? '#ef4444' : '#10b981'

  const SHAPES: { id: SEShape; label: string }[] = [
    { id: 'cross',   label: 'Cross' },
    { id: 'square',  label: 'Square' },
    { id: 'ring',    label: 'Ring' },
    { id: 'l-shape', label: 'L-Shape' },
  ]

  const SIZES: SESize[] = [3, 5]

  return (
    <div style={{
      borderRadius: 18,
      border: '1.5px solid rgba(99,102,241,.2)',
      background: 'linear-gradient(135deg,rgba(99,102,241,.03),rgba(6,182,212,.03))',
      overflow: 'hidden',
    }}>
      {/* ── Control Header ── */}
      <div style={{ padding: '24px 28px', borderBottom: '1px solid rgba(99,102,241,.12)' }}>

        {/* Row 1: Operation Selection */}
        <div style={{ marginBottom: 20 }}>
          <div style={ctrlLabel}>Operation (Binary Transformation)</div>
          <div style={{ display: 'flex', gap: 10 }}>
            {(['erosion', 'dilation'] as Operation[]).map(op => (
              <button
                key={op}
                onClick={() => setOperation(op)}
                style={{
                  padding: '11px 26px',
                  borderRadius: 10,
                  border: 'none',
                  cursor: 'pointer',
                  fontFamily: 'Inter,sans-serif',
                  fontSize: 14.5,
                  fontWeight: 700,
                  background: operation === op
                    ? (op === 'erosion' ? 'linear-gradient(135deg,#ef4444,#dc2626)' : 'linear-gradient(135deg,#10b981,#059669)')
                    : 'rgba(255,255,255,.9)',
                  color: operation === op ? 'white' : '#475569',
                  boxShadow: operation === op ? '0 4px 14px rgba(0,0,0,.15)' : '0 1px 4px rgba(0,0,0,.05)',
                  borderWidth: 1,
                  borderColor: operation === op ? 'transparent' : 'rgba(226,232,240,.9)',
                  transition: 'all .15s',
                }}
              >
                {op === 'erosion' ? '⊖ Erosion (Shrink / Filter Noise)' : '⊕ Dilation (Expand / Fill Gaps)'}
              </button>
            ))}
          </div>
        </div>

        {/* Row 2: Structuring Element (Shape + Size) */}
        <div style={{ display: 'flex', gap: 24, flexWrap: 'wrap', marginBottom: 20 }}>
          {/* Shape */}
          <div style={{ flex: 2, minWidth: 260 }}>
            <div style={ctrlLabel}>Structuring Element Shape</div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {SHAPES.map(s => (
                <button
                  key={s.id}
                  onClick={() => setShape(s.id)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 8,
                    padding: '8px 14px',
                    borderRadius: 10,
                    border: `2px solid ${shape === s.id ? '#6366f1' : 'rgba(226,232,240,.8)'}`,
                    background: shape === s.id ? 'rgba(99,102,241,.12)' : 'rgba(255,255,255,.9)',
                    cursor: 'pointer',
                    fontFamily: 'Inter,sans-serif',
                    fontSize: 13,
                    fontWeight: 600,
                    color: shape === s.id ? '#4f46e5' : '#475569',
                    transition: 'all .15s',
                  }}
                >
                  <SEPreview shape={s.id} size={size} />
                  <span>{s.label}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Size */}
          <div style={{ flex: 1, minWidth: 140 }}>
            <div style={ctrlLabel}>SE Dimensions</div>
            <div style={{ display: 'flex', gap: 8 }}>
              {SIZES.map(sz => (
                <button
                  key={sz}
                  onClick={() => setSize(sz)}
                  style={{
                    padding: '9px 18px',
                    borderRadius: 10,
                    border: `2px solid ${size === sz ? '#6366f1' : 'rgba(226,232,240,.8)'}`,
                    background: size === sz ? 'rgba(99,102,241,.12)' : 'rgba(255,255,255,.9)',
                    cursor: 'pointer',
                    fontFamily: 'Inter,sans-serif',
                    fontSize: 13,
                    fontWeight: 700,
                    color: size === sz ? '#4f46e5' : '#475569',
                    transition: 'all .15s',
                  }}
                >
                  {sz} × {sz}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Row 3: Preset Shapes & Controls */}
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
            <span style={ctrlLabel}>Preset Input Image</span>
            <span style={{ fontSize: 11.5, color: '#94a3b8' }}>• or click any cell in the Input grid to draw</span>
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
            {Object.keys(PRESETS).map(name => (
              <button
                key={name}
                onClick={() => loadPreset(name)}
                style={{
                  padding: '7px 16px',
                  borderRadius: 9,
                  fontFamily: 'Inter,sans-serif',
                  border: `2px solid ${preset === name ? '#0f172a' : 'rgba(226,232,240,.8)'}`,
                  background: preset === name ? '#0f172a' : 'rgba(255,255,255,.9)',
                  color: preset === name ? 'white' : '#475569',
                  fontSize: 13,
                  fontWeight: 600,
                  cursor: 'pointer',
                  transition: 'all .15s',
                }}
              >
                {name}
              </button>
            ))}
            <button
              onClick={() => loadPreset(DEFAULT_PRESET)}
              style={{
                padding: '7px 16px',
                borderRadius: 9,
                border: '1.5px solid rgba(239,68,68,.35)',
                background: 'rgba(239,68,68,.05)',
                cursor: 'pointer',
                fontFamily: 'Inter,sans-serif',
                fontSize: 13,
                fontWeight: 600,
                color: '#ef4444',
              }}
            >
              ↺ Reset
            </button>

            <div style={{ flex: 1 }} />

            <button
              onClick={() => setShowInspector(v => !v)}
              style={{
                padding: '7px 14px',
                borderRadius: 9,
                border: '1px solid rgba(99,102,241,.3)',
                background: showInspector ? 'rgba(99,102,241,.1)' : 'rgba(255,255,255,.8)',
                color: '#4f46e5',
                fontSize: 12.5,
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: 6,
              }}
            >
              🔍 {showInspector ? 'Hide Step-by-Step Inspector' : 'Show Step-by-Step Inspector'}
            </button>
          </div>
        </div>
      </div>

      {/* ── Main Grids Display Area ── */}
      <div style={{ padding: '28px 28px 20px' }}>
        <div style={{
          display: 'flex',
          gap: 24,
          alignItems: 'flex-start',
          justifyContent: 'center',
          flexWrap: 'wrap',
          marginBottom: 24,
        }}>
          {/* 1. Input Image */}
          <div style={gridCard}>
            <BinaryGrid
              grid={inputGrid}
              editable
              onToggle={toggleCell}
              onSelectCell={(y, x) => setInspectTarget({ y, x })}
              selectedCell={inspectTarget}
              inspectedFootprint={footprintSet}
              label={`Input Image A (${inputCount} ON)`}
              labelColor="#334151"
            />
          </div>

          {/* 2. Structuring Element Operator Indicator */}
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 12,
            padding: '24px 10px',
            minWidth: 100,
          }}>
            <div style={{ fontSize: 24, color: opColor, fontWeight: 800 }}>
              {operation === 'erosion' ? '⊖' : '⊕'}
            </div>
            <div style={{ textAlign: 'center' }}>
              <SEPreview shape={shape} size={size} />
              <div style={{ fontSize: 11, color: '#64748b', fontWeight: 700, marginTop: 4 }}>
                SE B ({size}×{size})
              </div>
              <div style={{ fontSize: 10, color: '#94a3b8' }}>
                Anchor: (0,0) center
              </div>
            </div>
            <div style={{ fontSize: 24, color: '#94a3b8' }}>→</div>
          </div>

          {/* 3. Output Result */}
          <div style={gridCard}>
            <BinaryGrid
              grid={resultGrid}
              refGrid={inputGrid}
              onSelectCell={(y, x) => setInspectTarget({ y, x })}
              selectedCell={inspectTarget}
              label={`Result (${resultCount} ON)`}
              labelColor={opColor}
            />
          </div>
        </div>

        {/* ── Educational Step-by-Step Inspector Card ── */}
        {showInspector && inspection && (
          <div style={{
            marginBottom: 20,
            padding: '16px 20px',
            borderRadius: 14,
            background: 'rgba(255,255,255,.9)',
            border: '1.5px solid rgba(99,102,241,.2)',
            boxShadow: '0 2px 10px rgba(99,102,241,.06)',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={{ fontSize: 16 }}>🔬</span>
                <span style={{ fontSize: 13.5, fontWeight: 700, color: '#0f172a' }}>
                  Cell Inspector at Output ({inspection.y}, {inspection.x})
                </span>
                <span style={{
                  fontSize: 11,
                  fontWeight: 700,
                  color: inspection.outputValue ? '#059669' : '#dc2626',
                  background: inspection.outputValue ? 'rgba(16,185,129,.12)' : 'rgba(239,68,68,.12)',
                  padding: '2px 8px',
                  borderRadius: 20,
                }}>
                  Output: {inspection.outputValue ? '1 (ON)' : '0 (OFF)'}
                </span>
              </div>
              <span style={{ fontSize: 11.5, color: '#64748b' }}>
                Click any cell in either grid above to inspect
              </span>
            </div>

            <p style={{ fontSize: 13, color: '#334151', margin: '0 0 10px 0', lineHeight: 1.6 }}>
              {inspection.explanation}
            </p>

            <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', fontSize: 12, color: '#475569' }}>
              <span style={{ background: 'rgba(241,245,249,.9)', padding: '3px 8px', borderRadius: 6 }}>
                SE Active Points: <strong>{inspection.totalSEPoints}</strong>
              </span>
              <span style={{ background: 'rgba(241,245,249,.9)', padding: '3px 8px', borderRadius: 6 }}>
                Matched Input ON Pixels: <strong>{inspection.matchedPoints}</strong>
              </span>
              <span style={{ background: 'rgba(241,245,249,.9)', padding: '3px 8px', borderRadius: 6 }}>
                Boundary Condition: <strong>Outside domain = 0 (OFF)</strong>
              </span>
            </div>
          </div>
        )}

        {/* ── Summary & Mathematical Properties ── */}
        <div style={{
          padding: '16px 20px',
          borderRadius: 14,
          background: operation === 'erosion' ? 'rgba(239,68,68,.05)' : 'rgba(16,185,129,.05)',
          border: `1.5px solid ${operation === 'erosion' ? 'rgba(239,68,68,.15)' : 'rgba(16,185,129,.15)'}`,
        }}>
          <div style={{ display: 'flex', gap: 14, alignItems: 'flex-start' }}>
            <span style={{ fontSize: 24, flexShrink: 0, marginTop: 2 }}>
              {operation === 'erosion' ? '⊖' : '⊕'}
            </span>
            <div>
              <div style={{ fontSize: 14.5, fontWeight: 700, color: opColor, marginBottom: 6 }}>
                {operation === 'erosion' ? 'Erosion Transformation (A ⊖ B)' : 'Dilation Transformation (A ⊕ B)'}
              </div>
              <p style={{ fontSize: 13.5, color: '#374151', lineHeight: 1.7, margin: '0 0 10px' }}>
                {operation === 'erosion'
                  ? 'Binary erosion shrinks bright foreground objects by peeling away boundary pixels. An output pixel is ON (1) if and only if the structuring element centered at that pixel completely fits inside the input foreground.'
                  : 'Binary dilation expands bright foreground objects by growing boundary pixels. An output pixel is ON (1) if the structuring element centered at that pixel overlaps with at least one input foreground pixel.'}
              </p>
              <div style={{ display: 'flex', gap: 18, flexWrap: 'wrap' }}>
                <span style={{ fontSize: 13, color: '#475569' }}>
                  Input Foreground: <strong>{inputCount}</strong> ON pixels
                </span>
                <span style={{ fontSize: 13, fontWeight: 600, color: opColor }}>
                  Result Foreground: <strong>{resultCount}</strong> ON pixels
                  <span style={{ marginLeft: 6, fontSize: 12, opacity: .85 }}>
                    ({delta >= 0 ? `+${delta}` : delta} pixels)
                  </span>
                </span>
              </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  )
}

// ── Styles ────────────────────────────────────────────────────────────────────
const ctrlLabel: React.CSSProperties = {
  fontSize: 11.5,
  fontWeight: 800,
  color: '#334151',
  textTransform: 'uppercase',
  letterSpacing: '.5px',
  marginBottom: 8,
}

const gridCard: React.CSSProperties = {
  padding: '18px 20px',
  borderRadius: 14,
  background: '#ffffff',
  border: '1.5px solid rgba(226,232,240,.9)',
  boxShadow: '0 4px 16px rgba(0,0,0,.05)',
}

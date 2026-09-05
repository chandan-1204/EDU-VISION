/**
 * src/components/rag/VisualLearningSection.tsx — Phase 28.2
 * ----------------------------------------------------------
 * Visualizer registry and container.
 *
 * Architecture:
 *   visualizationType → component
 *
 *   "morphology"     → MorphologyVisualizer (implemented)
 *   "algorithm"      → future placeholder
 *   "data_structure" → future placeholder
 *   "process"        → future placeholder
 *   "equation"       → future placeholder
 *   "comparison"     → future placeholder
 *   "none" / null    → no visualizer
 *
 * DETECTION:
 *   Frontend keyword matching against the question text and answer.
 *   No LLM call. No backend changes.
 *   Conservative — only shows visualizer when high confidence.
 *
 * LABELING:
 *   Clearly labeled "Interactive Visualizer" — never presented as a
 *   textbook figure or backend-retrieved content.
 *
 * EXTENSIBILITY:
 *   To add a new visualizer type:
 *   1. Add its type to VisualizerType union.
 *   2. Add its keyword set to KEYWORD_MAP.
 *   3. Add its component to VISUALIZER_REGISTRY.
 *   4. Optionally add a placeholder in FUTURE_TYPES.
 */

import MorphologyVisualizer from '../learning/MorphologyVisualizer'

// ── Visualizer type registry ──────────────────────────────────────────────────
export type VisualizerType =
  | 'morphology'
  | 'algorithm'
  | 'data_structure'
  | 'process'
  | 'equation'
  | 'comparison'
  | 'none'

// Keyword sets per type (match against question + answer + topic, lowercased)
const KEYWORD_MAP: Record<Exclude<VisualizerType, 'none'>, string[]> = {
  morphology: [
    'erosion', 'dilation', 'morpholog', 'structuring element',
    'binary image', 'morphological opening', 'morphological closing',
    'hit-or-miss', 'hit or miss', 'erode', 'dilate',
    'image erosion', 'image dilation',
  ],
  algorithm:      ['sorting algorithm', 'binary search', 'breadth-first', 'depth-first', 'dijkstra'],
  data_structure: ['binary tree', 'linked list', 'hash table', 'stack operations', 'queue operations'],
  process:        ['pipeline stages', 'cpu pipeline', 'compilation stages'],
  equation:       [],   // reserved — keyword detection not reliable enough yet
  comparison:     [],   // reserved
}

// Detects which visualizer type to show, or 'none'
export function detectVisualizerType(
  query: string,
  answerText: string,
  topic?: string | null,
): VisualizerType {
  const haystack = [query, answerText, topic ?? ''].join(' ').toLowerCase()

  // Priority order: check morphology first (most mature implementation)
  for (const [vizType, keywords] of Object.entries(KEYWORD_MAP)) {
    if (keywords.length === 0) continue
    if (keywords.some(kw => haystack.includes(kw))) {
      return vizType as VisualizerType
    }
  }
  return 'none'
}

// ── Individual visualizer metadata ────────────────────────────────────────────
interface VisualizerMeta {
  label: string
  description: string
  component: React.ComponentType
  implemented: boolean
}

const VISUALIZER_REGISTRY: Record<Exclude<VisualizerType, 'none'>, VisualizerMeta> = {
  morphology: {
    label: 'Morphological Operations',
    description: 'Explore how the structuring element transforms a binary image through erosion and dilation.',
    component: MorphologyVisualizer,
    implemented: true,
  },
  algorithm: {
    label: 'Algorithm Visualizer',
    description: 'Step-through algorithm execution visualizer.',
    component: () => null,
    implemented: false,
  },
  data_structure: {
    label: 'Data Structure Visualizer',
    description: 'Interactive data structure explorer.',
    component: () => null,
    implemented: false,
  },
  process: {
    label: 'Process Flow Visualizer',
    description: 'Step-by-step process diagram.',
    component: () => null,
    implemented: false,
  },
  equation: {
    label: 'Equation Explorer',
    description: 'Interactive equation solver.',
    component: () => null,
    implemented: false,
  },
  comparison: {
    label: 'Comparison Visualizer',
    description: 'Side-by-side comparison visualizer.',
    component: () => null,
    implemented: false,
  },
}

// ── Section wrapper ───────────────────────────────────────────────────────────
interface VisualLearningSectionProps {
  type: VisualizerType
}

export default function VisualLearningSection({ type }: VisualLearningSectionProps) {
  if (type === 'none') return null

  const meta = VISUALIZER_REGISTRY[type]

  // Not yet implemented — don't show a placeholder to avoid confusion
  if (!meta.implemented) return null

  const Component = meta.component

  return (
    <div style={{ marginTop: 32 }}>
      {/* Section header */}
      <div style={{ marginBottom: 16, display: 'flex', alignItems: 'flex-start', gap: 12 }}>
        <div style={{
          width: 38, height: 38, borderRadius: 10, flexShrink: 0,
          background: 'linear-gradient(135deg,#6366f1,#06b6d4)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 18,
        }}>
          🧪
        </div>
        <div>
          <div style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', marginBottom: 4 }}>
            Understand Visually
          </div>
          <p style={{ fontSize: 13, color: '#64748b', lineHeight: 1.65, margin: 0 }}>
            {meta.description}
          </p>
          <div style={{
            display: 'inline-flex', alignItems: 'center', gap: 5, marginTop: 6,
            fontSize: 10.5, fontWeight: 700, color: '#6366f1',
            background: 'rgba(99,102,241,.08)', padding: '2px 9px', borderRadius: 20,
          }}>
            <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#6366f1', display: 'inline-block' }} />
            Interactive Visualizer · Not a textbook figure
          </div>
        </div>
      </div>

      {/* Visualizer */}
      <Component />
    </div>
  )
}

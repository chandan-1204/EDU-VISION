/**
 * src/components/learning/morphology.ts — Phase 28.2
 * ---------------------------------------------------
 * Deterministic Binary Mathematical Morphology Engine.
 *
 * MATHEMATICAL DEFINITIONS:
 *
 * Let A be a binary image of dimensions H × W.
 * Let B be a structuring element with origin/anchor at its center (r_c, c_c).
 * The set of relative coordinate offsets of active (ON) cells in B is denoted as Ω_B = { (dy, dx) | B(dy, dx) = 1 }.
 *
 * 1. EROSION (A ⊖ B):
 *    For every coordinate (y, x):
 *      (A ⊖ B)(y, x) = 1  iff  ∀ (dy, dx) ∈ Ω_B : (y + dy, x + dx) is within image bounds AND A(y + dy, x + dx) = 1
 *    Boundary Convention: Any probe outside the image domain [0, H-1] × [0, W-1] is considered 0 (OFF).
 *    Therefore, if any structuring element cell extends outside the boundary, the erosion condition fails (evaluates to 0).
 *
 * 2. DILATION (A ⊕ B):
 *    For every coordinate (y, x):
 *      (A ⊕ B)(y, x) = 1  iff  ∃ (dy, dx) ∈ Ω_B : (y + dy, x + dx) is within image bounds AND A(y + dy, x + dx) = 1
 *    Boundary Convention: Only in-bounds image pixels can contribute an ON value.
 */

export type Grid = boolean[][]
export type Operation = 'erosion' | 'dilation'
export type SEShape = 'cross' | 'square' | 'ring' | 'l-shape'
export type SESize = 3 | 5

export interface Offset {
  dy: number
  dx: number
}

export interface CellProbeDetail {
  dy: number
  dx: number
  targetY: number
  targetX: number
  inBounds: boolean
  inputValue: boolean
}

export interface CellInspection {
  y: number
  x: number
  operation: Operation
  shape: SEShape
  size: SESize
  outputValue: boolean
  totalSEPoints: number
  matchedPoints: number
  probes: CellProbeDetail[]
  explanation: string
}

// ── Structuring Element Offsets Generator ──────────────────────────────────────

/**
 * Returns the exact relative (dy, dx) coordinate offsets for active cells in the SE.
 * Anchor is always at the geometric center: (floor(size/2), floor(size/2))
 */
export function getSEOffsets(shape: SEShape, size: SESize): Offset[] {
  const half = Math.floor(size / 2)
  const offsets: Offset[] = []

  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      const dy = r - half
      const dx = c - half
      let active = false

      switch (shape) {
        case 'square':
          // All cells active
          active = true
          break

        case 'cross':
          // Horizontal and vertical axes through the center
          active = dy === 0 || dx === 0
          break

        case 'ring':
          // Outer perimeter of the bounding square
          active = Math.abs(dy) === half || Math.abs(dx) === half
          break

        case 'l-shape':
          // Leftmost column (c === 0) OR Bottommost row (r === size - 1)
          active = c === 0 || r === size - 1
          break
      }

      if (active) {
        offsets.push({ dy, dx })
      }
    }
  }

  return offsets
}

/**
 * Returns a 2D boolean matrix representation of the Structuring Element for rendering.
 */
export function getSEMatrix(shape: SEShape, size: SESize): Grid {
  const half = Math.floor(size / 2)
  const offsets = new Set(getSEOffsets(shape, size).map(o => `${o.dy},${o.dx}`))
  const matrix: Grid = []

  for (let r = 0; r < size; r++) {
    const row: boolean[] = []
    for (let c = 0; c < size; c++) {
      const dy = r - half
      const dx = c - half
      row.push(offsets.has(`${dy},${dx}`))
    }
    matrix.push(row)
  }

  return matrix
}

// ── Morphological Operations ──────────────────────────────────────────────────

/**
 * Applies binary erosion: (A ⊖ B)(y, x) = 1 iff ALL active SE points hit ON input pixels.
 */
export function applyErosion(img: Grid, seOffsets: Offset[]): Grid {
  const H = img.length
  if (H === 0) return []
  const W = img[0].length

  return img.map((row, y) =>
    row.map((_, x) =>
      seOffsets.every(({ dy, dx }) => {
        const ny = y + dy
        const nx = x + dx
        // Boundary check: outside cells are 0 (OFF), so erosion fails if probe is out-of-bounds
        return ny >= 0 && ny < H && nx >= 0 && nx < W && img[ny][nx]
      })
    )
  )
}

/**
 * Applies binary dilation: (A ⊕ B)(y, x) = 1 iff AT LEAST ONE active SE point hits an ON input pixel.
 */
export function applyDilation(img: Grid, seOffsets: Offset[]): Grid {
  const H = img.length
  if (H === 0) return []
  const W = img[0].length

  return img.map((row, y) =>
    row.map((_, x) =>
      seOffsets.some(({ dy, dx }) => {
        const ny = y + dy
        const nx = x + dx
        // Boundary check: out-of-bounds cells cannot provide an ON input value
        return ny >= 0 && ny < H && nx >= 0 && nx < W && img[ny][nx]
      })
    )
  )
}

/**
 * Counts the total number of ON (true) pixels in a binary grid.
 */
export function countOnes(g: Grid): number {
  return g.reduce((sum, row) => sum + row.filter(Boolean).length, 0)
}

/**
 * Deep clones a 2D boolean grid.
 */
export function cloneGrid(g: Grid): Grid {
  return g.map(row => [...row])
}

/**
 * Creates a blank H × W binary grid with all cells set to false.
 */
export function createEmptyGrid(height: number, width: number): Grid {
  return Array.from({ length: height }, () => Array(width).fill(false))
}

// ── Educational Cell Inspection Engine ────────────────────────────────────────

/**
 * Generates an exact breakdown for an individual output cell at (y, x).
 * Explains which SE points matched, which failed, and why the output is ON or OFF.
 */
export function inspectCell(
  img: Grid,
  y: number,
  x: number,
  operation: Operation,
  shape: SEShape,
  size: SESize
): CellInspection {
  const H = img.length
  const W = H > 0 ? img[0].length : 0
  const seOffsets = getSEOffsets(shape, size)

  const probes: CellProbeDetail[] = seOffsets.map(({ dy, dx }) => {
    const targetY = y + dy
    const targetX = x + dx
    const inBounds = targetY >= 0 && targetY < H && targetX >= 0 && targetX < W
    const inputValue = inBounds ? img[targetY][targetX] : false
    return { dy, dx, targetY, targetX, inBounds, inputValue }
  })

  const totalSEPoints = probes.length
  const matchedPoints = probes.filter(p => p.inputValue).length

  let outputValue = false
  let explanation = ''

  if (operation === 'erosion') {
    outputValue = matchedPoints === totalSEPoints
    if (outputValue) {
      explanation = `Erosion is ON: All ${totalSEPoints}/${totalSEPoints} structuring element points matched ON pixels in the input image.`
    } else {
      const failedCount = totalSEPoints - matchedPoints
      explanation = `Erosion is OFF: ${matchedPoints}/${totalSEPoints} points matched. ${failedCount} point${failedCount > 1 ? 's' : ''} hit OFF cells or extended outside image boundaries.`
    }
  } else {
    outputValue = matchedPoints > 0
    if (outputValue) {
      explanation = `Dilation is ON: ${matchedPoints}/${totalSEPoints} structuring element point${matchedPoints > 1 ? 's' : ''} overlapped with ON pixel(s) in the input image.`
    } else {
      explanation = `Dilation is OFF: 0/${totalSEPoints} structuring element points overlapped with any ON pixels in the input image.`
    }
  }

  return {
    y,
    x,
    operation,
    shape,
    size,
    outputValue,
    totalSEPoints,
    matchedPoints,
    probes,
    explanation,
  }
}

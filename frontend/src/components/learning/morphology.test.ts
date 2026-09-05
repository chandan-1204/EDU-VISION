/**
 * src/components/learning/morphology.test.ts
 * ------------------------------------------
 * Deterministic Unit Tests for Binary Mathematical Morphology Engine.
 * Tests exact mathematical properties of Erosion & Dilation across all SE shapes, sizes, and boundary conditions.
 */

import { describe, it } from 'node:test'
import assert from 'node:assert'
import {
  getSEOffsets,
  getSEMatrix,
  applyErosion,
  applyDilation,
  countOnes,
  createEmptyGrid,
  inspectCell,
  type Grid,
} from './morphology.ts'

function gridFromAscii(lines: string[]): Grid {
  return lines.map(line =>
    line.trim().split('').map(ch => ch === 'X' || ch === '1' || ch === '#')
  )
}

function gridToAscii(g: Grid): string[] {
  return g.map(row => row.map(v => (v ? 'X' : '.')).join(''))
}

describe('Mathematical Morphology Engine Verification', () => {

  describe('1. Structuring Element Definitions & Offsets', () => {
    it('generates correct 3x3 Cross offsets (5 points)', () => {
      const offsets = getSEOffsets('cross', 3)
      assert.strictEqual(offsets.length, 5)
      const set = new Set(offsets.map(o => `${o.dy},${o.dx}`))
      assert.deepStrictEqual(set, new Set(['-1,0', '0,-1', '0,0', '0,1', '1,0']))
    })

    it('generates correct 3x3 Square offsets (9 points)', () => {
      const offsets = getSEOffsets('square', 3)
      assert.strictEqual(offsets.length, 9)
    })

    it('generates correct 3x3 Ring offsets (8 points, center is 0)', () => {
      const offsets = getSEOffsets('ring', 3)
      assert.strictEqual(offsets.length, 8)
      const set = new Set(offsets.map(o => `${o.dy},${o.dx}`))
      assert.strictEqual(set.has('0,0'), false)
      assert.strictEqual(set.has('-1,-1'), true)
      assert.strictEqual(set.has('1,1'), true)
    })

    it('generates correct 3x3 L-Shape offsets (5 points)', () => {
      const offsets = getSEOffsets('l-shape', 3)
      assert.strictEqual(offsets.length, 5)
      const set = new Set(offsets.map(o => `${o.dy},${o.dx}`))
      // Column 0 (dy=-1..1, dx=-1) and Row 2 (dy=1, dx=-1..1)
      assert.deepStrictEqual(set, new Set(['-1,-1', '0,-1', '1,-1', '1,0', '1,1']))
    })

    it('generates correct 5x5 Cross offsets (9 points)', () => {
      const offsets = getSEOffsets('cross', 5)
      assert.strictEqual(offsets.length, 9)
    })

    it('generates correct 5x5 Square offsets (25 points)', () => {
      const offsets = getSEOffsets('square', 5)
      assert.strictEqual(offsets.length, 25)
    })

    it('generates correct 5x5 Ring offsets (16 perimeter points)', () => {
      const offsets = getSEOffsets('ring', 5)
      assert.strictEqual(offsets.length, 16)
    })

    it('generates correct 5x5 L-Shape offsets (9 points)', () => {
      const offsets = getSEOffsets('l-shape', 5)
      assert.strictEqual(offsets.length, 9)
    })
  })

  describe('2. Dilation Verification', () => {
    it('Single ON pixel + 3x3 square dilation produces a 3x3 block (9 ON cells)', () => {
      const input = createEmptyGrid(5, 5)
      input[2][2] = true // Center pixel
      assert.strictEqual(countOnes(input), 1)

      const se = getSEOffsets('square', 3)
      const result = applyDilation(input, se)

      assert.strictEqual(countOnes(result), 9)
      for (let r = 1; r <= 3; r++) {
        for (let c = 1; c <= 3; c++) {
          assert.strictEqual(result[r][c], true)
        }
      }
      assert.strictEqual(result[0][0], false)
      assert.strictEqual(result[4][4], false)
    })

    it('Single ON pixel + 3x3 cross dilation produces a 3x3 cross (5 ON cells)', () => {
      const input = createEmptyGrid(5, 5)
      input[2][2] = true

      const se = getSEOffsets('cross', 3)
      const result = applyDilation(input, se)

      assert.strictEqual(countOnes(result), 5)
      assert.strictEqual(result[2][2], true) // center
      assert.strictEqual(result[1][2], true) // top
      assert.strictEqual(result[3][2], true) // bottom
      assert.strictEqual(result[2][1], true) // left
      assert.strictEqual(result[2][3], true) // right
      assert.strictEqual(result[1][1], false) // diagonal corners remain OFF
    })

    it('Single ON pixel at top-left corner (0,0) with 3x3 square dilation respects bounds', () => {
      const input = createEmptyGrid(5, 5)
      input[0][0] = true

      const se = getSEOffsets('square', 3)
      const result = applyDilation(input, se)

      // Inbounds 2x2 corner will be ON: (0,0), (0,1), (1,0), (1,1)
      assert.strictEqual(countOnes(result), 4)
      assert.strictEqual(result[0][0], true)
      assert.strictEqual(result[0][1], true)
      assert.strictEqual(result[1][0], true)
      assert.strictEqual(result[1][1], true)
      assert.strictEqual(result[0][2], false)
      assert.strictEqual(result[2][0], false)
    })

    it('Single ON pixel + 3x3 Ring dilation leaves the center ON if center overlaps perimeter offset', () => {
      const input = createEmptyGrid(5, 5)
      input[2][2] = true

      const se = getSEOffsets('ring', 3)
      const result = applyDilation(input, se)

      // Ring dilation of single point activates 8 surrounding neighbors, but center at (2,2) with ring probe does not overlap unless probed from neighbor!
      // When SE centered at neighbor (1,1), SE offset (1,1) hits (2,2), so (1,1) is ON.
      // When SE centered at (2,2), SE offsets are (dy!=0 or dx!=0), none hits (2,2), so (2,2) remains OFF!
      assert.strictEqual(countOnes(result), 8)
      assert.strictEqual(result[2][2], false)
      assert.strictEqual(result[1][1], true)
      assert.strictEqual(result[1][2], true)
      assert.strictEqual(result[3][3], true)
    })

    it('Single ON pixel + 3x3 L-Shape dilation activates correct asymmetric footprint', () => {
      const input = createEmptyGrid(5, 5)
      input[2][2] = true

      const se = getSEOffsets('l-shape', 3)
      const result = applyDilation(input, se)

      assert.strictEqual(countOnes(result), 5)
      // When SE centered at (y,x), check if any (dy,dx) hits (2,2) => y+dy=2, x+dx=2 => y=2-dy, x=2-dx
      assert.strictEqual(result[3][3], true) // dy=-1, dx=-1 => 3+(-1)=2, 3+(-1)=2 -> hit!
      assert.strictEqual(result[2][3], true) // dy=0, dx=-1 => 2+0=2, 3+(-1)=2 -> hit!
      assert.strictEqual(result[1][3], true) // dy=1, dx=-1 => 1+1=2, 3+(-1)=2 -> hit!
      assert.strictEqual(result[1][2], true) // dy=1, dx=0  => 1+1=2, 2+0=2 -> hit!
      assert.strictEqual(result[1][1], true) // dy=1, dx=1  => 1+1=2, 1+1=2 -> hit!
    })
  })

  describe('3. Erosion Verification', () => {
    it('Single ON pixel + 3x3 square erosion produces empty image (0 ON cells)', () => {
      const input = createEmptyGrid(5, 5)
      input[2][2] = true

      const se = getSEOffsets('square', 3)
      const result = applyErosion(input, se)

      assert.strictEqual(countOnes(result), 0)
    })

    it('Full 5x5 ON image + 3x3 square erosion produces central 3x3 block (9 ON cells)', () => {
      const input: Grid = Array.from({ length: 5 }, () => Array(5).fill(true))
      assert.strictEqual(countOnes(input), 25)

      const se = getSEOffsets('square', 3)
      const result = applyErosion(input, se)

      assert.strictEqual(countOnes(result), 9)
      // Perimeter (rows 0, 4 and cols 0, 4) fails erosion due to out-of-bounds boundary = 0
      for (let r = 0; r < 5; r++) {
        for (let c = 0; c < 5; c++) {
          const expected = r >= 1 && r <= 3 && c >= 1 && c <= 3
          assert.strictEqual(result[r][c], expected, `Failed at (${r},${c})`)
        }
      }
    })

    it('Full 5x5 ON image + 5x5 square erosion produces single center pixel (1 ON cell)', () => {
      const input: Grid = Array.from({ length: 5 }, () => Array(5).fill(true))

      const se = getSEOffsets('square', 5)
      const result = applyErosion(input, se)

      assert.strictEqual(countOnes(result), 1)
      assert.strictEqual(result[2][2], true)
    })

    it('3x3 Cross erosion on a 5x5 cross image preserves only the center intersection', () => {
      // 5x5 Cross image
      const input = createEmptyGrid(5, 5)
      for (let i = 0; i < 5; i++) {
        input[2][i] = true
        input[i][2] = true
      }
      assert.strictEqual(countOnes(input), 9)

      const se = getSEOffsets('cross', 3)
      const result = applyErosion(input, se)

      // Only the center (2,2) has all 4 arms plus center present
      assert.strictEqual(countOnes(result), 1)
      assert.strictEqual(result[2][2], true)
    })
  })

  describe('4. Cell Inspection / Educational Diagnosis', () => {
    it('accurately diagnoses why a cell passed erosion', () => {
      const input: Grid = Array.from({ length: 5 }, () => Array(5).fill(true))
      const inspection = inspectCell(input, 2, 2, 'erosion', 'cross', 3)

      assert.strictEqual(inspection.outputValue, true)
      assert.strictEqual(inspection.matchedPoints, 5)
      assert.strictEqual(inspection.totalSEPoints, 5)
      assert.strictEqual(inspection.explanation.includes('Erosion is ON'), true)
    })

    it('accurately diagnoses why a cell failed erosion at boundary', () => {
      const input: Grid = Array.from({ length: 5 }, () => Array(5).fill(true))
      const inspection = inspectCell(input, 0, 0, 'erosion', 'square', 3)

      assert.strictEqual(inspection.outputValue, false)
      assert.strictEqual(inspection.matchedPoints < 9, true)
      assert.strictEqual(inspection.explanation.includes('Erosion is OFF'), true)
    })

    it('accurately diagnoses why a cell triggered dilation', () => {
      const input = createEmptyGrid(5, 5)
      input[2][2] = true
      const inspection = inspectCell(input, 2, 1, 'dilation', 'cross', 3)

      assert.strictEqual(inspection.outputValue, true)
      assert.strictEqual(inspection.matchedPoints, 1)
      assert.strictEqual(inspection.explanation.includes('Dilation is ON'), true)
    })
  })

  describe('5. Matrix ASCII Match Exactness', () => {
    it('verifies erosion on known textbook shape', () => {
      const input = gridFromAscii([
        '.....',
        '.XXX.',
        '.XXX.',
        '.XXX.',
        '.....',
      ])
      const se = getSEOffsets('square', 3)
      const result = applyErosion(input, se)
      const expected = [
        '.....',
        '.....',
        '..X..',
        '.....',
        '.....',
      ]
      assert.deepStrictEqual(gridToAscii(result), expected)
    })
  })
})

// Stages of the A-GWi paper (Figure 2: six method stages) plus the Section 4.2
// protocol (7). `ops`: engine operations whose results the stage view needs
// (docs/03_API_CONTRACT.md). `frames`: animation sub-steps; `formulas` are highlighted
// while the frame is shown, `dur` scales the frame duration, `sweep` animates theta over
// the N orientations. `pending`: stage not built yet (Langkah 3-5 of
// docs/00_RENCANA_KERJA.md); it shows its formulas and a notice, and requests nothing.
export const STAGES = [
  { n: 1, key: 's1', op: 'preprocess', ops: ['preprocess'], formulas: ['F2.1', 'F2.2'], algo: [1],
    frames: [
      { key: 'rgb', formulas: [] },
      { key: 'gray', formulas: ['F2.1'] },
      { key: 'histogram', formulas: ['F2.2'], dur: 1.5 },
      { key: 'he', formulas: ['F2.2'] },
      { key: 'norm', formulas: ['F2.2'] },
    ] },
  { n: 2, key: 's2', op: 'activity', ops: ['activity'], formulas: ['F2.3', 'F2.4', 'F2.5', 'F2.6'], algo: [2],
    frames: [
      { key: 'gx', formulas: ['F2.3'] },
      { key: 'gy', formulas: ['F2.4'] },
      { key: 'energy', formulas: ['F2.5'] },
      { key: 'minmax', formulas: ['F2.6'] },
      { key: 'rho', formulas: ['F2.6'], dur: 1.5 },
    ] },
  { n: 3, key: 's3', op: 'adaptive', ops: ['adaptive', 'activity'], formulas: ['D2.1', 'F2.7', 'F2.8', 'F2.9'], algo: [3, 4, 5, 6],
    frames: [
      { key: 'sigmoid', formulas: ['D2.1', 'F2.7'], dur: 1.5 },
      { key: 'f0', formulas: ['F2.7'] },
      { key: 'sigma', formulas: ['F2.8'] },
      { key: 'envelope', formulas: ['F2.9'], dur: 1.5 },
    ] },
  { n: 4, key: 's4', op: 'kernel', ops: ['kernel'], formulas: ['D2.2', 'D2.3', 'F2.10'], algo: [7, 8, 9],
    frames: [
      { key: 'rotate', formulas: ['D2.2', 'D2.3'] },
      { key: 'kernel_pixel', formulas: ['F2.10'], dur: 1.5 },
      { key: 'bank', formulas: ['F2.10'] },
      { key: 'field', formulas: ['F2.10'], dur: 1.5 },
    ] },
  { n: 5, key: 's5', op: 'response', ops: ['response'], formulas: ['F2.11'], algo: [10],
    frames: [
      { key: 'window', formulas: ['F2.11'], dur: 2.5 },
      { key: 'theta_sweep', formulas: ['F2.11'], sweep: true, dur: 2 },
    ] },
  { n: 6, key: 's6', op: 'max_pooling', ops: ['max_pooling', 'response'], formulas: ['F2.12', 'F2.13', 'F2.14'], algo: [11, 12, 13, 14, 15, 16],
    frames: [
      { key: 'abs', formulas: ['F2.12'] },
      { key: 'max', formulas: ['F2.13'] },
      { key: 'argmax', formulas: ['F2.13'] },
      { key: 'normalize', formulas: ['F2.14'] },
    ] },
  { n: 7, key: 's7', op: 'final', ops: ['max_pooling', 'final'], formulas: ['P2.1', 'P2.2', 'P2.3', 'F2.15', 'F2.16', 'F2.17', 'F2.18', 'F2.19'],
    algo: [], protocol: true,
    frames: [
      { key: 'quantize', formulas: ['P2.1'] },
      { key: 'threshold', formulas: ['P2.2'] },
      { key: 'thin', formulas: ['P2.2'] },
      { key: 'match', formulas: ['P2.3', 'F2.15', 'F2.16', 'F2.17'], dur: 1.5 },
      { key: 'curve', formulas: ['F2.18', 'F2.19'] },
    ] },
]

export const stageByN = Object.fromEntries(STAGES.map((s) => [s.n, s]))

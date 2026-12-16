import { useCallback, useEffect, useMemo, useRef, useState } from 'react'

// Step-based timeline over all frames of all stages: play/pause, step back/forward,
// reset, scrub, speed 0.5x/1x/2x. `progress` (0..1, in 1/STEPS steps) is the
// position inside the current frame, used by sweeping frames (theta rotation,
// sliding window). While paused progress is 1 (frame fully shown).
const STEPS = 48

export function useTimeline(stages, { baseMs = 1600 } = {}) {
  const frames = useMemo(
    () => stages.flatMap((s) => s.frames.map((f, i) => ({ ...f, stage: s.n, frame: f.key, index: i }))),
    [stages],
  )
  const [pos, setPos] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [progress, setProgress] = useState(1)
  const start = useRef(0)

  useEffect(() => {
    if (!playing) { setProgress(1); return undefined }
    let raf
    start.current = null
    setProgress(0)
    const dur = (baseMs * (frames[pos].dur ?? 1)) / speed
    const tick = (t) => {
      // The rAF timestamp is the frame's start time and can precede a
      // performance.now() taken in this effect, so the clock starts at the first
      // tick and q is clamped to [0, 1] (a negative q gave theta = -1).
      start.current ??= t
      const q = Math.min(1, Math.max(0, (t - start.current) / dur))
      setProgress((old) => { const v = Math.floor(q * STEPS) / STEPS; return v === old ? old : v })
      if (q >= 1) {
        if (pos + 1 >= frames.length) setPlaying(false)
        else setPos(pos + 1)
        return
      }
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [playing, pos, speed, baseMs, frames])

  const clamp = useCallback((p) => Math.max(0, Math.min(frames.length - 1, p)), [frames.length])
  const goStage = useCallback((n) => setPos(frames.findIndex((f) => f.stage === n)), [frames])

  return {
    frames, pos, current: frames[pos], playing, speed, progress,
    play: () => { if (pos >= frames.length - 1) setPos(0); setPlaying(true) },
    pause: () => setPlaying(false),
    forward: () => setPos((p) => clamp(p + 1)),
    back: () => setPos((p) => clamp(p - 1)),
    reset: () => { setPlaying(false); setPos(0) },
    seek: (p) => setPos(clamp(p)),
    goStage,
    setSpeed,
  }
}

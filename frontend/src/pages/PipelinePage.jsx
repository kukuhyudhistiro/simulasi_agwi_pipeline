import { useEffect, useMemo, useState } from 'react'
import { useI18n } from '../i18n/I18nContext.jsx'
import { STAGES, stageByN } from '../content/stages.js'
import { useTimeline } from '../hooks/useTimeline.js'
import { useStageData, useTrace } from '../hooks/usePipeline.js'
import PipelineDiagram from '../components/PipelineDiagram.jsx'
import Timeline from '../components/Timeline.jsx'
import ParamBar from '../components/ParamBar.jsx'
import ImageSource from '../components/ImageSource.jsx'
import VisualPanel from '../components/panels/VisualPanel.jsx'
import TracePanel from '../components/panels/TracePanel.jsx'
import InfoPanel from '../components/panels/InfoPanel.jsx'
import ErrorBoundary from '../components/ErrorBoundary.jsx'

function StatusBar({ status, error, busy }) {
  const { t } = useI18n()
  if (status.phase === 'error') return <div className="status bad">{t('status.error')}: {status.message}</div>
  if (status.phase !== 'ready') return <div className="status">{t(`status.${status.phase}`)}…</div>
  if (error) return <div className="status bad">{error}</div>
  return busy ? <div className="status quiet">{t('visual.computing')}</div> : null
}

export default function PipelinePage({ pl }) {
  const { t } = useI18n()
  const tl = useTimeline(STAGES)
  const [mode, setMode] = useState('explain')
  const [thetaSel, setThetaSel] = useState(null)
  const stage = stageByN[tl.current.stage]
  // Also the next stage's ops, so stepping or playing into it shows it at once.
  const extra = useMemo(() => [...new Set([...(stage.n < 6 && !stageByN[6].pending ? ['max_pooling'] : []), ...(stageByN[stage.n + 1]?.ops ?? [])])], [stage.n])
  useStageData(pl, stage, extra)
  const trace = useTrace(pl, stage.n)
  const res = pl.get(stage.op)
  const resolved = res?.params_resolved
  const N = resolved?.n_orientations ?? pl.params.n_orientations ?? 8

  // Default theta: the winning orientation at the selected pixel (F2.13 step, or the
  // window tracer of Stages 4-5).
  const ka = pl.pixel ? pl.get('kernel_at', { pixel: pl.pixel }) : undefined
  const winner = useMemo(() => {
    const s = trace?.steps?.find((x) => x.formula === 'F2.13')
    if (Number.isInteger(s?.output?.index)) return s.output.index
    return Number.isInteger(ka?.stats?.winner) ? ka.stats.winner : 0
  }, [trace, ka])
  useEffect(() => setThetaSel(null), [pl.pixel, N])
  // Stage 7 needs scipy + scikit-image + pandas: load them in the background once the user
  // is close to it (Stage 5+) or plays the timeline, so Stage 7 draws without waiting.
  const nearEval = stage.n >= 5 || tl.playing
  useEffect(() => { if (nearEval && pl.status.phase === 'ready') pl.engine.prefetch?.('eval') }, [nearEval, pl.status.phase, pl.engine])
  const sweeping = tl.playing && tl.current.sweep
  const thetaRaw = sweeping ? Math.floor(tl.progress * N) : (thetaSel ?? winner)
  const theta = Number.isFinite(thetaRaw) ? Math.max(0, Math.min(N - 1, thetaRaw)) : 0

  // Error boundaries reset on another frame, parameter set, image or pixel.
  const resetKey = `${tl.pos}|${JSON.stringify(pl.params)}|${pl.image?.image_key}|${pl.pixel}`

  return (
    <div className="pipeline">
      <aside className="sidebar">
        {STAGES.map((s) => (
          <button key={s.n} className={s.n === stage.n ? 'active' : ''} onClick={() => tl.goStage(s.n)}>
            <span className="num">{s.n}</span> {t(`stage.${s.key}`)}
            {s.protocol && <span className="badge">{t('stage.protocol_badge')}</span>}
            {s.pending && <span className="badge muted">{t('stage.pending_badge')}</span>}
          </button>
        ))}
        <div className="side-note muted small">{t('side.note')}</div>
      </aside>
      <div className="content">
        <StatusBar status={pl.status} error={pl.error} busy={pl.busy} />
        <div className="controls">
          <ImageSource spec={pl.imageSpec} setSpec={pl.setImageSpec} image={pl.image} samples={pl.meta?.samples} />
          <ParamBar params={pl.params} setParams={pl.setParams} resolved={resolved ?? pl.get('preprocess')?.params_resolved} presets={pl.meta?.presets} />
        </div>
        <PipelineDiagram stages={STAGES} active={stage.n} onSelect={tl.goStage} />
        <Timeline tl={tl} mode={mode} setMode={setMode} />
        {/* Explain: visualization (left) with the trace terminal under it, and one
            tabbed panel (Formula | Code | Info) on the right. Fast: visualization only. */}
        <div className={`panels ${mode}`}>
          <div className="area-visual">
            <ErrorBoundary name="visual" resetKey={resetKey}>
              <VisualPanel pl={pl} stage={stage} frame={tl.current} progress={tl.progress} playing={tl.playing}
                theta={theta} setTheta={setThetaSel} N={N} trace={trace} fast={mode === 'fast'} />
            </ErrorBoundary>
          </div>
          {mode === 'explain' && (
            <div className="area-trace">
              <ErrorBoundary name="trace" resetKey={resetKey}>
                <TracePanel trace={trace} stage={stage} frame={tl.current} pixel={pl.pixel} busy={pl.busy} />
              </ErrorBoundary>
            </div>
          )}
          {mode === 'explain' && (
            <div className="area-info">
              <ErrorBoundary name="info" resetKey={resetKey}>
                <InfoPanel stage={stage} frame={tl.current} res={res} image={pl.image} />
              </ErrorBoundary>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

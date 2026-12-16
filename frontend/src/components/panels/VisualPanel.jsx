import { useI18n } from '../../i18n/I18nContext.jsx'
import { FRAME_TEXT } from '../../content/frames.js'
import StageView from '../StageViews.jsx'
import MapCanvas from '../canvas/MapCanvas.jsx'

// Stage visualization for the current frame, with the frame caption, the theta
// selector (Stages 4-5 and |R_θ| of Stage 6), fidelity badges,
// and the final result E_norm side by side.
export default function VisualPanel({ pl, stage, frame, progress, playing, theta, setTheta, N, trace, fast }) {
  const { t, pick } = useI18n()
  const res = pl.get(stage.op)
  const checks = res?.fidelity ?? []
  const failed = checks.filter((c) => !c.pass)
  const fin = pl.get('max_pooling')
  const showTheta = [4, 5].includes(stage.n) || (stage.n === 6 && frame.key === 'abs')
  return (
    <section className={`panel visual ${fast ? 'wide' : ''} ${pl.isStale(stage.op) ? 'stale' : ''}`}>
      <div className="panel-head">
        <h3>{t('panel.visual')}</h3>
        <span className="frame-name">{t(`frame.${frame.key}`)}</span>
        {checks.length > 0 && (
          <span className={`badge-fid ${failed.length ? 'bad' : 'ok'}`}
            title={checks.map((c) => `${c.pass ? '✓' : '✗'} ${c.check} (max |Δ| = ${c.max_abs_diff})`).join('\n')}>
            {failed.length ? `✗ ${failed.length}/${checks.length}` : `✓ ${checks.length}`} {t(stage.n === 7 ? 'visual.fidelity_eval' : 'visual.fidelity')}
          </span>
        )}
      </div>
      <p className="caption">{pick(FRAME_TEXT[frame.key])}</p>
      {showTheta && (
        <label className="slider">θ = {((theta * 180) / N).toFixed(1)}°
          <input type="range" min={0} max={N - 1} value={theta} onChange={(e) => setTheta(Number(e.target.value))} aria-label="theta" />
        </label>
      )}
      <StageView pl={pl} stage={stage} frame={frame.key} progress={progress} playing={playing} theta={theta} N={N} trace={trace} />
      {stage.n < 6 && fin?.arrays?.E_norm && (
        <div className="final-mini">
          <MapCanvas arr={fin.arrays.E_norm} cmap="viridis" range="robust" pixel={pl.pixel} height={120}
            onPick={(x, y) => pl.setPixel([x, y])} title={t('visual.final_result')} />
        </div>
      )}
    </section>
  )
}

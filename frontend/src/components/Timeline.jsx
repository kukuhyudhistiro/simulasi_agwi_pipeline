import { useI18n } from '../i18n/I18nContext.jsx'

export default function Timeline({ tl, mode, setMode }) {
  const { t } = useI18n()
  return (
    <div className="timeline">
      <button onClick={tl.reset} title={t('timeline.reset')}>⏮</button>
      <button onClick={tl.back} title={t('timeline.back')}>◀</button>
      {tl.playing
        ? <button onClick={tl.pause} title={t('timeline.pause')}>⏸</button>
        : <button onClick={tl.play} title={t('timeline.play')}>▶</button>}
      <button onClick={tl.forward} title={t('timeline.forward')}>▶▶</button>
      <input type="range" min={0} max={tl.frames.length - 1} value={tl.pos}
             onChange={(e) => tl.seek(Number(e.target.value))} aria-label="scrubber" />
      <span className="muted">{tl.pos + 1}/{tl.frames.length}</span>
      <label>{t('timeline.speed')}{' '}
        <select value={tl.speed} onChange={(e) => tl.setSpeed(Number(e.target.value))}>
          {[0.5, 1, 2].map((s) => <option key={s} value={s}>{s}×</option>)}
        </select>
      </label>
      <div className="seg">
        {['explain', 'fast'].map((m) => (
          <button key={m} className={mode === m ? 'active' : ''} onClick={() => setMode(m)}>{t(`timeline.${m}`)}</button>
        ))}
      </div>
    </div>
  )
}

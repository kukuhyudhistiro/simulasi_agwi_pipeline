import { useState } from 'react'
import { useI18n } from '../i18n/I18nContext.jsx'

// Input image: bundled sample, synthetic image (with GT) or an uploaded file
// (decoded by OpenCV in Python, as cv2.imread in methods_v2.preprocess), optionally with a GT PNG.
const readB64 = (file) => new Promise((res, rej) => {
  const r = new FileReader()
  r.onload = () => res(String(r.result))
  r.onerror = rej
  r.readAsDataURL(file)
})

export default function ImageSource({ spec, setSpec, image, samples }) {
  const { t, pick } = useI18n()
  const src = spec.sample ? 'sample' : spec.synthetic ? 'synthetic' : 'upload'
  const [mode, setMode] = useState(src)
  // Form starts from the active synthetic image, if any (the form remounts when the page changes).
  const [syn, setSyn] = useState(() => ({ kind: 'grain', angle_deg: 22.5, size: 128, width: 3, radius: 32, sigma_r: 1, noise: 0,
    n: 110, seed: 1, shadow: 0.35, gt: 'all', ...(spec.synthetic ?? {}) }))
  const [gtFile, setGtFile] = useState(null)
  const meta = image?.image
  return (
    <div className="imagesrc">
      <div className="seg">
        {['sample', 'synthetic', 'upload'].map((m) => (
          <button key={m} className={mode === m ? 'active' : ''} onClick={() => {
            setMode(m)
            if (m === 'sample') setSpec({ sample: 'jagung3' })
          }}>{t(`img.${m}`)}</button>
        ))}
      </div>
      {mode === 'sample' && samples && (
        <div className="synrow">
          <select aria-label={t('img.sample')} value={spec.sample ?? 'jagung3'} onChange={(e) => setSpec({ sample: e.target.value })}>
            {['demo', 'bsds500', 'uded', 'corn'].map((g) => {
              const items = Object.entries(samples).filter(([, s]) => (s.group ?? 'demo') === g)
              return items.length > 0 && (
                <optgroup key={g} label={t(`img.group_${g}`)}>
                  {items.map(([k, s]) => <option key={k} value={k}>{s.label ?? k}</option>)}
                </optgroup>
              )
            })}
          </select>
        </div>
      )}
      {mode === 'synthetic' && (
        <div className="synrow">
          <select value={syn.kind} onChange={(e) => setSyn({ ...syn, kind: e.target.value })}>
            {['grain', 'texture', 'step', 'bar', 'ridge', 'disc'].map((k) => <option key={k} value={k}>{t(`img.kind_${k}`)}</option>)}
          </select>
          {!['disc', 'grain', 'texture'].includes(syn.kind) && (
            <label>{t('img.angle')} <select value={syn.angle_deg} onChange={(e) => setSyn({ ...syn, angle_deg: Number(e.target.value) })}>
              {[0, 22.5, 45, 67.5, 90, 30].map((a) => <option key={a} value={a}>{a}°</option>)}</select></label>
          )}
          {syn.kind === 'bar' && <label>{t('img.width')} <input type="number" min={1} max={12} step={1} value={syn.width} onChange={(e) => setSyn({ ...syn, width: Number(e.target.value) })} /></label>}
          {syn.kind === 'ridge' && <label>σ_r <input type="number" min={0.5} max={4} step={0.5} value={syn.sigma_r} onChange={(e) => setSyn({ ...syn, sigma_r: Number(e.target.value) })} /></label>}
          {syn.kind === 'disc' && <label>{t('img.radius')} <input type="number" min={4} max={60} value={syn.radius} onChange={(e) => setSyn({ ...syn, radius: Number(e.target.value) })} /></label>}
          {syn.kind === 'grain' ? (
            <>
              <label>{t('img.grain_n')} <input type="number" min={10} max={200} step={10} value={syn.n} onChange={(e) => setSyn({ ...syn, n: Number(e.target.value) })} /></label>
              <label>Seed <input type="number" min={0} step={1} value={syn.seed} onChange={(e) => setSyn({ ...syn, seed: Number(e.target.value) })} /></label>
              <label>{t('img.shadow')} <input type="number" min={0} max={0.9} step={0.05} value={syn.shadow} onChange={(e) => setSyn({ ...syn, shadow: Number(e.target.value) })} /></label>
              <label>GT <select value={syn.gt} onChange={(e) => setSyn({ ...syn, gt: e.target.value })}>
                <option value="all">{t('img.gt_all')}</option><option value="contact">{t('img.gt_contact')}</option></select></label>
            </>
          ) : (
            <>
              {syn.kind === 'texture'
                ? <label>Seed <input type="number" min={0} step={1} value={syn.seed} onChange={(e) => setSyn({ ...syn, seed: Number(e.target.value) })} /></label>
                : <label>{t('img.noise')} <input type="number" min={0} max={0.3} step={0.01} value={syn.noise} onChange={(e) => setSyn({ ...syn, noise: Number(e.target.value) })} /></label>}
              <label>{t('img.size')} <select value={syn.size} onChange={(e) => setSyn({ ...syn, size: Number(e.target.value) })}>
                {[64, 96, 128, 192, 256].map((s) => <option key={s}>{s}</option>)}</select></label>
            </>
          )}
          {syn.kind === 'grain' && <span className="muted small">{t('img.grain_note')}</span>}
          <button className="primary" onClick={() => {
            if (syn.kind === 'grain') {
              setSpec({ synthetic: { kind: 'grain', n: syn.n, seed: syn.seed, shadow: syn.shadow, gt: syn.gt } })
              return
            }
            if (syn.kind === 'texture') {
              setSpec({ synthetic: { kind: 'texture', size: Math.max(64, syn.size), seed: syn.seed } })
              return
            }
            const s = { kind: syn.kind, size: syn.size, noise: syn.noise, angle_deg: syn.angle_deg }
            if (syn.kind === 'bar') s.width = syn.width
            if (syn.kind === 'ridge') s.sigma_r = syn.sigma_r
            if (syn.kind === 'disc') s.radius = syn.radius
            setSpec({ synthetic: s })
          }}>{t('img.make')}</button>
        </div>
      )}
      {mode === 'upload' && (
        <div className="synrow">
          <label>{t('img.file')} <input type="file" accept="image/png,image/jpeg" onChange={async (e) => {
            const f = e.target.files?.[0]
            if (!f) return
            const spec2 = { file_b64: await readB64(f), name: f.name }
            if (gtFile) spec2.gt_files = [await readB64(gtFile)]
            setSpec(spec2)
          }} /></label>
          <label>{t('img.gt_file')} <input type="file" accept="image/png" onChange={(e) => setGtFile(e.target.files?.[0] ?? null)} /></label>
        </div>
      )}
      {meta && (
        <span className="muted small">
          {meta.width}×{meta.height}{meta.n_gt ? ` · GT ✓${meta.n_gt > 1 ? ` (${meta.n_gt} ${t('img.annotators')})` : ''}` : ''}{meta.note ? ` · ${pick(meta.note)}` : ''}
          {meta.synthetic?.kind === 'grain' && ` · ${meta.synthetic.n} ${t('img.grains')}, ${meta.synthetic.contact_px} ${t('img.contact_px')} · GT: ${t(meta.synthetic.gt === 'contact' ? 'img.gt_contact' : 'img.gt_all')}`}
          {meta.downscaled && <span className="badge-sens wide"> {t('img.downscaled')}</span>}
          {meta.jpeg && meta.jpeg_decoder !== 'libjpeg-turbo' && <span className="badge-sens wide" title={t('img.jpeg_note')}> {t('img.jpeg_badge')}</span>}
        </span>
      )}
    </div>
  )
}

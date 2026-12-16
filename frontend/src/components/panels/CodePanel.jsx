import { useEffect, useMemo, useRef, useState } from 'react'
import { Highlight, themes } from 'prism-react-renderer'
import { useTheme } from '../../theme/ThemeContext.jsx'
import { useI18n } from '../../i18n/I18nContext.jsx'
import { ALGORITHM1 } from '../../content/algorithm1.js'

// Two views: Algorithm 1 of the manuscript (lines of the stage highlighted) and the
// Python that actually runs: the same files Pyodide executes (public/py/**), with
// the line ranges reported by the engine (codemap.py) highlighted.
const SRC = new Map()
const loadSrc = (file) => {
  if (!SRC.has(file)) SRC.set(file, fetch(`${import.meta.env.BASE_URL}py/${file}`).then((r) => r.text()))
  return SRC.get(file)
}

function PySource({ refs }) {
  const dark = useTheme().theme === 'dark'
  const { t } = useI18n()
  const files = useMemo(() => [...new Set(refs.map((r) => r.file))], [refs])
  const [file, setFile] = useState(files[0])
  const [text, setText] = useState('')
  const box = useRef(null)
  useEffect(() => { if (!files.includes(file)) setFile(files[0]) }, [files, file])
  useEffect(() => { if (file) loadSrc(file).then(setText) }, [file])
  const ranges = refs.filter((r) => r.file === file).map((r) => r.lines)
  const inRange = (n) => ranges.some(([a, b]) => n >= a && n <= b)
  useEffect(() => {
    const el = box.current?.querySelector('.hl')
    if (el) box.current.scrollTop = el.offsetTop - 40
  }, [text, file])
  const fileRefs = refs.filter((r) => r.file === file)
  return (
    <div>
      <div className="subtabs files">
        {files.map((f) => (
          <button key={f} className={f === file ? 'active' : ''} onClick={() => setFile(f)}>{f}</button>
        ))}
      </div>
      <p className="muted small">
        {fileRefs.map((r) => `${r.function ?? `[${r.marker}]`} (${r.lines[0]}–${r.lines[1]}, ${r.formulas.join(', ')})`).join(' · ')}
        {' · '}{fileRefs[0]?.verbatim ? t('code.verbatim') : t('code.viz_layer')}
      </p>
      <div className="code" ref={box}>
        <Highlight code={text} language="python" theme={dark ? themes.vsDark : themes.github}>
          {({ tokens, getLineProps, getTokenProps }) => (
            <pre>
              {tokens.map((line, i) => (
                <div key={i} {...getLineProps({ line })} className={inRange(i + 1) ? 'hl' : ''}>
                  <span className="ln">{i + 1}</span>
                  {line.map((tok, j) => <span key={j} {...getTokenProps({ token: tok })} />)}
                </div>
              ))}
            </pre>
          )}
        </Highlight>
      </div>
    </div>
  )
}

export default function CodePanel({ stage, refs }) {
  const { t } = useI18n()
  const [tab, setTab] = useState('py')
  const active = new Set(stage.algo)
  return (
    <div className="code-tab">
      <div className="subtabs code-subtabs">
          <button className={tab === 'py' ? 'active' : ''} onClick={() => setTab('py')}>{t('panel.python')}</button>
          <button className={tab === 'algo' ? 'active' : ''} onClick={() => setTab('algo')}>{t('panel.algorithm')}</button>
      </div>
      {tab === 'algo' ? (
        <>
        <pre className="algo">
          {ALGORITHM1.header.map((h) => <div key={h} className="muted">{h}</div>)}
          {ALGORITHM1.lines.map((l, i) => (
            <div key={i} className={l.n && active.has(l.n) ? 'hl' : ''}>
              <span className="ln">{l.n ?? ''}</span>{l.text}
            </div>
          ))}
          {stage.protocol && <div className="muted">{t('code.protocol_note')}</div>}
        </pre>
        <p className="muted small">{t('code.algo_eq_note')}</p>
        </>
      ) : refs?.length ? <PySource refs={refs} /> : <p className="pending">{t('visual.computing')}</p>}
    </div>
  )
}

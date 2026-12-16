import { useI18n } from '../i18n/I18nContext.jsx'

// SVG pipeline diagram; the active stage is highlighted, Stage 7 (protocol) is dashed.
export default function PipelineDiagram({ stages, active, onSelect }) {
  const { t } = useI18n()
  const w = 132, h = 52, gap = 22
  return (
    <svg className="diagram" viewBox={`0 0 ${stages.length * (w + gap)} ${h + 8}`} role="img">
      {stages.map((s, i) => {
        const x = i * (w + gap)
        return (
          <g key={s.n} className={`node ${s.n === active ? 'active' : ''} ${s.protocol ? 'protocol' : ''}`}
             onClick={() => onSelect(s.n)} style={{ cursor: 'pointer' }}>
            <rect x={x + 1} y={4} width={w} height={h} rx={8} />
            <text x={x + w / 2 + 1} y={22} textAnchor="middle"><tspan className="num">{s.n}</tspan> {t(`stage_short.${s.key}`)}</text>
            <text x={x + w / 2 + 1} y={42} textAnchor="middle" className="eq">{t(`stage_eq.${s.key}`)}</text>
            {i < stages.length - 1 && (
              <path d={`M${x + w + 3},${h / 2 + 4} l${gap - 6},0`} className="arrow" markerEnd="url(#arr)" />
            )}
          </g>
        )
      })}
      <defs>
        <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M0,0 L10,5 L0,10 z" />
        </marker>
      </defs>
    </svg>
  )
}

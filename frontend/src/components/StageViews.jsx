import { useEffect, useState } from 'react'
import { useI18n } from '../i18n/I18nContext.jsx'
import MapCanvas from './canvas/MapCanvas.jsx'
import { Histogram } from './canvas/Charts.jsx'

// Visualization of one stage frame. Every array comes from the engine (Python);
// JS only maps values to colors.

function Loading() {
  const { t } = useI18n()
  return <p className="pending">{t('visual.computing')}</p>
}

// --------------------------------------------------------------------------- Stage 1
function Stage1({ pl, frame, pick }) {
  const { t } = useI18n()
  const r = pl.get('preprocess')
  const rgb = pl.image?.arrays?.rgb
  if (!r) return <Loading />
  const a = r.arrays
  const he = !!a.he_u8
  const px = pl.pixel
  switch (frame) {
    case 'rgb':
      return <MapCanvas arr={rgb} cmap="rgb" pixel={px} onPick={pick} title="I (RGB)" height={360} />
    case 'gray':
      return (
        <div className="row2">
          <MapCanvas arr={rgb} cmap="rgb" pixel={px} onPick={pick} title="I (RGB)" />
          <MapCanvas arr={a.gray_u8} range={[0, 255]} pixel={px} onPick={pick} title="I_gray (uint8)" />
        </div>
      )
    case 'histogram':
      return (
        <div className="row2">
          <MapCanvas arr={a.gray_u8} range={[0, 255]} pixel={px} onPick={pick} title="I_gray" />
          <Histogram hist={r.tables.hist_gray} cdf={r.tables.cdf_gray} labels={['hist(I_gray)']} />
        </div>
      )
    case 'he':
      if (!he) return <p className="notice">{t('visual.no_he')}</p>
      return (
        <div>
          <div className="row2">
            <MapCanvas arr={a.gray_u8} range={[0, 255]} pixel={px} onPick={pick} title="I_gray" />
            <MapCanvas arr={a.he_u8} range={[0, 255]} pixel={px} onPick={pick} title="HistEq(I_gray)" />
          </div>
          <Histogram hist={r.tables.hist_gray} hist2={r.tables.hist_out} labels={['I_gray', 'HistEq']} height={110} />
        </div>
      )
    default:
      return <MapCanvas arr={a.I_norm} range={[0, 1]} pixel={px} onPick={pick} title="I_norm ∈ [0, 1]" height={360} />
  }
}

// --------------------------------------------------------------------------- not built yet
function Pending({ stage }) {
  const { t } = useI18n()
  return <p className="notice">{t('visual.pending').replace('{n}', stage.pending)}</p>
}

const VIEWS = { 1: Stage1 }

export default function StageView(props) {
  const View = props.stage.pending ? Pending : VIEWS[props.stage.n]
  return <View {...props} pick={(x, y) => props.pl.setPixel([x, y])} />
}

import { useI18n } from '../i18n/I18nContext.jsx'
import AboutIdentity from '../components/AboutIdentity.jsx'

export default function AboutPage() {
  const { t } = useI18n()
  return (
    <div className="about">
      <h2>{t('about.title')}</h2>
      <AboutIdentity current="agwi" />
      <p>{t('about.body')}</p>
      <p>{t('about.compare')}</p>
      <p>{t('about.samples')}</p>
      <h3>{t('about.sources')}</h3>
      <ul>
        <li><a href="https://doi.org/10.18280/jesa.590906">JESA 59(9) 2495–2508 · doi:10.18280/jesa.590906</a></li>
        <li><a href="https://github.com/kukuhyudhistiro/localgradientactivity-/tree/ed5ce905ba0398dad9f81cbb61151b22e9d53c60/scripts">localgradientactivity- @ed5ce90 · scripts/</a></li>
        <li><a href="https://github.com/kukuhyudhistiro/simulasi_agwi_pipeline">simulasi_agwi_pipeline</a></li>
        <li><a href="https://pipelinegwiodps.vercel.app/">GWi + ODPS (Paper 1)</a></li>
      </ul>
    </div>
  )
}

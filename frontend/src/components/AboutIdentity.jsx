import { useI18n } from '../i18n/I18nContext.jsx'
import { AUTHOR, ROADMAP } from '../content/author.js'

// Purpose of the two simulation sites, the author, and the dissertation roadmap
// (About page). `current` is the ROADMAP key of this site.
export default function AboutIdentity({ current }) {
  const { t, pick } = useI18n()
  return (
    <>
      <p className="about-purpose">{t('about.purpose')}</p>
      <div className="about-cards">
        <section className="about-card">
          <h3>{t('about.developer')}</h3>
          <p className="about-name">{AUTHOR.name}</p>
          {AUTHOR.affiliations.map((a) => <p key={a.en} className="muted">{pick(a)}</p>)}
          <p><a href={AUTHOR.github}>github.com/kukuhyudhistiro</a></p>
        </section>
        <section className="about-card">
          <h3>{t('about.roadmap')}</h3>
          <ol className="roadmap">
            {ROADMAP.map((r) => (
              <li key={r.key} className={r.key === current ? 'current' : ''}>
                <strong>{r.paper} · {r.name}</strong>
                <span className="muted"> · {r.doi ? <a href={r.doi}>{pick(r.status)}</a> : pick(r.status)}</span>
                <br />
                {r.key === current
                  ? <span className="badge-here">{t('about.this_site')}</span>
                  : <a href={r.site}>{t('about.open_site')} ↗</a>}
              </li>
            ))}
          </ol>
        </section>
      </div>
    </>
  )
}

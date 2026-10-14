import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { isStaff, useAuth } from '../auth.jsx'
import { CaseGraph } from '../components/CaseGraph.jsx'
import { CohortPanels } from '../components/CohortPanels.jsx'
import { Icon } from '../components/Icon.jsx'
import { Shell } from '../components/Shell.jsx'

export default function Dashboard() {
  const { user } = useAuth()
  const [data, setData] = useState(null)
  const [profile, setProfile] = useState(null)
  const [recommendation, setRecommendation] = useState(null)

  useEffect(() => {
    api('/dashboard/').then(setData).catch(() => {})
    if (!isStaff(user)) {
      api('/intelligence/profile/').then(setProfile).catch(() => {})
      api('/intelligence/recommendations/').then(setRecommendation).catch(() => {})
    }
  }, [user])

  const evidenced = (profile?.competencies || []).filter((item) => item.score != null)
  const best = evidenced.reduce((max, item) => Math.max(max, item.score), 0)
  const focus = (profile?.weakest || []).filter((item) => item.score < best)
  const next = recommendation?.next_case?.case_slug ? recommendation.next_case : null

  if (isStaff(user)) {
    return (
      <Shell title="Tableau de bord" subtitle="Espace formateur">
        <PageHead title="Vue d’ensemble" desc="Les corrections et la promotion sont dans l’administration." />
        <div className="page-head__actions" style={{ marginBottom: 20 }}>
          <Link className="btn btn--primary" to="/reviews"><Icon name="clipboard-check" /> Corriger les copies</Link>
          <Link className="btn btn--outline" to="/cases"><Icon name="layers" /> Bibliothèque</Link>
        </div>
        <CohortPanels />
        <CaseGraph />
      </Shell>
    )
  }

  return (
    <Shell title={`Bonjour, ${user?.first_name || ''}`} subtitle={user?.year_label}>
      <div className="page-head">
        <div className="page-head__text">
          <div className="page-head__title">
            <h1>Tableau de bord</h1>
          </div>
          <p className="page-head__desc">Vos cas, vos scores et votre activité récente.</p>
        </div>
        <div className="page-head__actions">
          <Link className="btn btn--outline" to="/cases"><Icon name="layers" /> Voir tous les cas</Link>
          <Link className="btn btn--primary" to="/cases?etat=encours"><Icon name="play" /> Reprendre l’étude</Link>
        </div>
      </div>

      <section className="grid grid--kpi">
        <Kpi label="Cas traités" value={data ? `${data.done}` : '—'} extra={`/ ${data?.total || 0}`} icon="clipboard-check" />
        <Kpi label="Score moyen" value={data ? `${data.average}` : '—'} extra="%" icon="trophy" tone="warning" />
        <Kpi label="En cours" value={data ? `${data.ongoing}` : '—'} icon="clock" tone="info" />
        <Kpi label="Badges" value={data ? `${data.badges}` : '—'} extra={`/ ${data?.badge_total || 0}`} icon="award" tone="violet" />
      </section>

      <section className="card u-mt-5">
        <div className="card__head">
          <div className="card__titles">
            <span className="card__title">Compétences cliniques</span>
            <span className="card__sub">À partir des copies soumises, pas d’une moyenne unique</span>
          </div>
        </div>
        <div className="card__body u-col u-gap-3">
          {profile == null ? null : evidenced.length ? evidenced.map((item) => (
            <div key={item.code}>
              <div className="u-flex" style={{ justifyContent: 'space-between' }}>
                <span>{item.label}</span>
                <b>{item.score}</b>
              </div>
              <div className="wbar" aria-hidden="true"><span style={{ width: `${item.score}%`, background: 'var(--brand-500)' }} /></div>
            </div>
          )) : <p className="t-sm t-muted">Le profil se précise après une soumission.</p>}
          {focus.length ? (
            <p className="t-sm t-muted">À renforcer : {focus.map((item) => item.label).join(', ')}.</p>
          ) : null}
        </div>
      </section>

      <section className="card u-mt-5">
        <div className="card__head">
          <div className="card__titles">
            <span className="card__title">Prochaine étape</span>
            <span className="card__sub">Choix explicable, sans nouveau score</span>
          </div>
        </div>
        <div className="card__body u-col u-gap-3">
          {next ? (
            <>
              <p><b>{next.title}</b> · {next.difficulty} · {next.specialty}</p>
              <p>{next.explanation}</p>
              <Link className="btn btn--outline btn--sm" to={next.status === 'in_progress' ? `/cases/${next.case_slug}/workspace` : `/cases/${next.case_slug}`}>
                <Icon name="arrow-right" /> {next.status === 'in_progress' ? 'Reprendre ce cas' : 'Ouvrir ce cas'}
              </Link>
            </>
          ) : <p className="t-sm t-muted">{recommendation?.next_case?.explanation || 'La proposition se calcule après le chargement.'}</p>}
          {recommendation?.revision?.task ? <p><b>Micro-révision.</b> {recommendation.revision.task}</p> : null}
          {(recommendation?.difficulty || []).map((item) => (
            <p className="t-sm t-muted" key={item.slug}>
              {item.case} : niveau annoncé {item.trainer_level}, niveau observé {item.observed_level} ({item.reading}, {item.score} %).
            </p>
          ))}
        </div>
      </section>

      <section className="card u-mt-5">
        <div className="card__head">
          <div className="card__titles">
            <span className="card__title">Reprendre l’étude</span>
            <span className="card__sub">Cas encore ouverts</span>
          </div>
          <Link className="link" to="/cases?etat=encours">Tous les cas en cours <Icon name="arrow-right" className="ico--sm" /></Link>
        </div>
        <div className="caselist">
          {(data?.continue || []).map((attempt) => (
            <Link className="caserow" key={attempt.id} to={`/cases/${attempt.case.slug}/workspace`}>
              <span className="caserow__icon"><Icon name={attempt.case.icon || 'file-text'} /></span>
              <span className="caserow__body">
                <span className="caserow__title">{attempt.case.title}</span>
                <span className="caserow__sub">Niveau {attempt.case.level} · {attempt.case.specialty}</span>
              </span>
              <span className="caserow__aside">
                <span className="caserow__pct">{attempt.progress} %</span>
                <span className="caserow__bar"><span style={{ width: `${attempt.progress}%` }} /></span>
                <Icon name="chevron-right" className="ico--sm t-soft" />
              </span>
            </Link>
          ))}
          {data && !data.continue?.length ? <p className="t-sm t-muted" style={{ padding: 16 }}>Aucun cas en cours. Ouvrez la bibliothèque pour commencer.</p> : null}
        </div>
      </section>

      <CaseGraph />

      <section className="card u-mt-5">
        <div className="card__head">
          <span className="card__title">Activité récente</span>
          <Link className="link" to="/history">Historique complet</Link>
        </div>
        <div className="card__body">
          <div className="timeline">
            {(data?.activity || []).map((item) => (
              <div className="tl" key={item.id}>
                <span className="tl__rail"><span className={`tl__dot tl__dot--${item.kind === 'success' ? 'success' : 'brand'}`}><Icon name="check" className="ico--sm" /></span></span>
                <span className="tl__body">
                  <span className="tl__title">{item.title}</span>
                  <span className="tl__meta">{item.meta}</span>
                  {item.body ? <span className="tl__text">{item.body}</span> : null}
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>
    </Shell>
  )
}

function Kpi({ label, value, extra, icon, tone }) {
  const style = tone === 'warning'
    ? { background: 'var(--warning-soft)', color: 'var(--warning)' }
    : tone === 'info'
      ? { background: 'var(--info-soft)', color: 'var(--info)' }
      : tone === 'violet'
        ? { background: 'var(--violet-soft)', color: 'var(--violet)' }
        : undefined
  return (
    <article className="kpi">
      <div className="kpi__top">
        <div>
          <div className="kpi__label">{label}</div>
          <div className="kpi__value">{value} {extra ? <span className="t-sm t-soft">{extra}</span> : null}</div>
        </div>
        <span className="kpi__icon" style={style}><Icon name={icon} /></span>
      </div>
    </article>
  )
}

export function PageHead({ title, desc, children }) {
  return (
    <div className="page-head">
      <div className="page-head__text">
        <div className="page-head__title"><h1>{title}</h1></div>
        {desc ? <p className="page-head__desc">{desc}</p> : null}
      </div>
      {children ? <div className="page-head__actions">{children}</div> : null}
    </div>
  )
}

import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api.js'
import { isStaff, useAuth } from '../auth.jsx'
import { Icon } from '../components/Icon.jsx'
import { Shell } from '../components/Shell.jsx'
import { PageHead } from './Dashboard.jsx'

const FILTERS = [
  ['', 'Tous'],
  ['non-traites', 'Non traités'],
  ['encours', 'En cours'],
  ['traites', 'Traités'],
]

function badge(attempt) {
  if (!attempt) return <span className="badge badge--neutral badge--xs">Non traité</span>
  if (attempt.status === 'in_progress') return <span className="badge badge--warning badge--xs">En cours · {attempt.progress} %</span>
  if (attempt.status === 'submitted') return <span className="badge badge--info badge--xs">Soumis · {attempt.score} %</span>
  return <span className="badge badge--success badge--xs">Noté · {attempt.score} %</span>
}

export default function Cases() {
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const etat = params.get('etat') || ''
  const [q, setQ] = useState('')
  const [items, setItems] = useState([])

  useEffect(() => {
    const query = new URLSearchParams()
    if (etat) query.set('etat', etat)
    if (q.trim()) query.set('q', q.trim())
    api(`/cases/?${query.toString()}`).then(setItems).catch(() => setItems([]))
  }, [etat, q])

  return (
    <Shell title="Bibliothèque des cas" subtitle={isStaff(user) ? 'Création et publication' : 'Recherche et filtres'}>
      <PageHead title="Bibliothèque des cas" desc="Choisissez un cas, puis ouvrez l’atelier d’étude.">
        {isStaff(user) ? <Link className="btn btn--primary" to="/cases/new"><Icon name="plus" /> Nouveau cas</Link> : null}
      </PageHead>
      <section className="filterbar">
        <div className="searchbox filterbar__grow">
          <Icon name="search" />
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Rechercher un cas…" aria-label="Rechercher un cas" />
        </div>
        <div className="u-flex u-wrap u-gap-2">
          {FILTERS.map(([id, label]) => (
            <button key={id || 'all'} type="button" className={`pillfilter${etat === id ? ' is-active' : ''}`} onClick={() => setParams(id ? { etat: id } : {})}>
              {label}
            </button>
          ))}
        </div>
      </section>
      <div className="grid grid--cards u-mt-5">
        {items.map((item) => (
          <article className="casecard" key={item.id}>
            <div className="casecard__top">
              <span className={`casecard__icon${item.icon_tone ? ` caserow__icon--${item.icon_tone}` : ''}`}>
                <Icon name={item.icon || 'file-text'} className="ico--lg" />
              </span>
              <div>
                <Link className="casecard__title" to={`/cases/${item.slug}`}>{item.title}</Link>
                <div className="casecard__meta">Niveau {item.level} · {item.specialty}</div>
              </div>
            </div>
            <p className="t-sm t-muted">{item.summary}</p>
            <div className="casecard__foot">
              {item.status === 'draft' ? <span className="badge badge--neutral badge--xs">Brouillon</span> : badge(item.attempt)}
              <Link className="btn btn--sm btn--primary" to={item.attempt?.status === 'in_progress' || !isStaff(user) ? `/cases/${item.slug}/workspace` : `/cases/${item.slug}`}>
                {isStaff(user) ? 'Ouvrir' : item.attempt ? 'Continuer' : 'Commencer'}
              </Link>
            </div>
          </article>
        ))}
      </div>
      {!items.length ? <p className="t-muted u-mt-5">Aucun cas pour ce filtre.</p> : null}
    </Shell>
  )
}

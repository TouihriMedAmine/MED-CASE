import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { isStaff, useAuth } from '../auth.jsx'
import { Icon } from '../components/Icon.jsx'
import { Shell } from '../components/Shell.jsx'

const TABS = [
  ['resume', 'Résumé'],
  ['clinique', 'Données cliniques'],
  ['qa', 'Questions'],
]

export default function CaseDetail() {
  const { slug } = useParams()
  const { user } = useAuth()
  const [item, setItem] = useState(null)
  const [tab, setTab] = useState('resume')
  const [error, setError] = useState('')

  useEffect(() => {
    api(`/cases/${slug}/`).then(setItem).catch((err) => setError(err.message))
  }, [slug])

  if (error) return <Shell title="Cas"><p>{error}</p></Shell>
  if (!item) return <Shell title="Cas"><p className="t-muted">Chargement…</p></Shell>

  return (
    <Shell title={item.title} subtitle={`${item.specialty} · niveau ${item.level}`}>
      <div className="page-head">
        <div className="page-head__text">
          <div className="page-head__title"><h1>{item.title}</h1></div>
          <p className="page-head__desc">{item.patient_label} · {item.context} · {item.author_name}</p>
          {item.status === 'draft' ? <p className="t-sm">Brouillon. Il n’apparaît pas dans la bibliothèque des étudiants, et le modèle ne peut pas le publier.</p> : null}
        </div>
        <div className="page-head__actions">
          {isStaff(user) ? <Link className="btn btn--outline" to={`/cases/${item.slug}/scoring`}><Icon name="gauge" /> Barème</Link> : null}
          {!isStaff(user) ? <Link className="btn btn--primary" to={`/cases/${item.slug}/workspace`}><Icon name="play" /> Ouvrir l’atelier</Link> : null}
        </div>
      </div>
      <section className="card card--pad">
        <div className="tabs" role="tablist">
          {TABS.map(([id, label]) => (
            <button key={id} className={`tabs__item${tab === id ? ' is-active' : ''}`} type="button" onClick={() => setTab(id)}>{label}</button>
          ))}
        </div>
        {tab === 'resume' ? <p className="u-mt-4" style={{ whiteSpace: 'pre-wrap' }}>{item.narrative || item.summary}</p> : null}
        {tab === 'clinique' ? (
          <div className="u-mt-4">
            <p>{item.clinical_notes || 'Pas encore de notes cliniques.'}</p>
            <div className="u-flex u-wrap u-gap-2 u-mt-4">
              {(item.expected_keywords || []).map((word) => <span className="chip chip--plain" key={word}>{word}</span>)}
            </div>
          </div>
        ) : null}
        {tab === 'qa' ? (
          <div className="u-col u-gap-3 u-mt-4">
            {(item.questions || []).map((entry) => (
              <div key={entry.q}>
                <b>{entry.q}</b>
                <p className="t-sm t-muted">{entry.a}</p>
              </div>
            ))}
            {!item.questions?.length ? <p className="t-muted">Aucune question pour ce cas.</p> : null}
          </div>
        ) : null}
      </section>
    </Shell>
  )
}

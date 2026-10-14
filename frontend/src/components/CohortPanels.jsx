import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'

export function CohortPanels() {
  const [data, setData] = useState(null)

  useEffect(() => {
    api('/intelligence/cohort/').then(setData).catch(() => {})
  }, [])

  return (
    <>
      <section className="card u-mt-5">
        <div className="card__head">
          <div className="card__titles">
            <span className="card__title">Accompagnement</span>
            <span className="card__sub">Une difficulté précise sur une copie, pas une étiquette</span>
          </div>
        </div>
        <div className="card__body u-col u-gap-3">
          {data == null ? null : data.support.length ? data.support.map((student) => (
            <div key={student.id}>
              <p><b>{student.name}</b> {student.year_label ? <span className="t-sm t-muted">· {student.year_label}</span> : null}</p>
              {student.reasons.map((reason) => <p className="t-sm" key={reason}>{reason}</p>)}
              {student.latest_slug ? (
                <Link className="link" to={`/cases/${student.latest_slug}/report?student=${student.id}`}>Voir le rapport</Link>
              ) : null}
            </div>
          )) : <p className="t-sm t-muted">Aucune copie ne demande un accompagnement particulier.</p>}
          {data?.not_started?.length ? (
            <p className="t-sm t-muted">Pas encore de copie : {data.not_started.map((student) => student.name).join(', ')}.</p>
          ) : null}
        </div>
      </section>

      <section className="card u-mt-5">
        <div className="card__head">
          <div className="card__titles">
            <span className="card__title">Lecture des cas</span>
            <span className="card__sub">Même règle que pour l’étudiant : 85 % abaisse d’un cran, moins de 60 % en monte un</span>
          </div>
        </div>
        <div className="card__body u-col u-gap-3">
          {(data?.cases || []).map((item) => (
            <div key={item.slug}>
              <div className="u-flex" style={{ justifyContent: 'space-between', gap: 12 }}>
                <span><b>{item.title}</b> <span className="t-sm t-muted">· {item.specialty}</span></span>
                <span className="t-sm">{item.count ? `${item.average} %` : '—'}</span>
              </div>
              <p className="t-sm t-muted">
                {item.count
                  ? `Niveau annoncé ${item.trainer_level}, niveau observé ${item.observed_level} (${item.reading}, ${item.count} copie${item.count > 1 ? 's' : ''}).`
                  : item.reading}
                {item.frequent_error ? ` Erreur la plus rencontrée : ${item.frequent_error.toLowerCase()}.` : ''}
              </p>
            </div>
          ))}
        </div>
      </section>
    </>
  )
}

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'

export function CaseGraph() {
  const [data, setData] = useState(null)

  useEffect(() => {
    api('/intelligence/graph/').then(setData).catch(() => {})
  }, [])

  if (!data) return null

  if (data.audience === 'trainer') {
    return (
      <section className="card u-mt-5">
        <div className="card__head">
          <div className="card__titles">
            <span className="card__title">Graphe des cas</span>
            <span className="card__sub">Cas publiés seulement. Un brouillon n’y entre pas.</span>
          </div>
        </div>
        <div className="card__body u-col u-gap-3">
          {data.groups.map((group) => (
            <div key={group.specialty}>
              <p><b>{group.specialty}</b> <span className="t-sm t-muted">· {group.cases.length} cas</span></p>
              {group.cases.map((item) => (
                <p className="t-sm" key={item.slug}>
                  <Link className="link" to={`/cases/${item.slug}`}>{item.title}</Link>
                  {' '}· niveau {item.level}
                  {item.signs?.length ? ` · ${item.signs.join(', ')}` : ''}
                </p>
              ))}
            </div>
          ))}
          {data.shared_signs?.length ? data.shared_signs.map((item) => (
            <p className="t-sm" key={item.label}>Notion commune « {item.label} » : {item.cases.join(', ')}.</p>
          )) : <p className="t-sm t-muted">Aucune notion n’est encore commune à deux cas. Le lien est la spécialité.</p>}
        </div>
      </section>
    )
  }

  return (
    <section className="card u-mt-5">
      <div className="card__head">
        <div className="card__titles">
          <span className="card__title">Vos nœuds</span>
          <span className="card__sub">Ce que vous avez posé sur la carte, sans le corrigé</span>
        </div>
      </div>
      <div className="card__body u-col u-gap-3">
        {data.cases?.length ? data.cases.map((item) => (
          <div key={item.slug}>
            <p><Link className="link" to={`/cases/${item.slug}`}>{item.title}</Link> <span className="t-sm t-muted">· {item.specialty}</span></p>
            {item.nodes.length ? (
              <div className="u-flex u-wrap u-gap-2">
                {item.nodes.map((node) => <span className="chip chip--plain" key={node}>{node}</span>)}
              </div>
            ) : <p className="t-sm t-muted">Carte encore vide.</p>}
          </div>
        )) : <p className="t-sm t-muted">Aucun nœud pour le moment.</p>}
      </div>
    </section>
  )
}

import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Icon } from '../components/Icon.jsx'
import { Shell } from '../components/Shell.jsx'

export default function History() {
  const [items, setItems] = useState([])
  useEffect(() => { api('/activity/').then(setItems).catch(() => {}) }, [])
  return (
    <Shell title="Historique" subtitle="Sessions et résultats">
      <h1>Historique</h1>
      <div className="timeline u-mt-4">
        {items.map((item) => (
          <div className="tl" key={item.id}>
            <span className="tl__rail"><span className="tl__dot tl__dot--brand"><Icon name="clock" className="ico--sm" /></span></span>
            <span className="tl__body">
              <span className="tl__title">{item.title}</span>
              <span className="tl__meta">{item.meta || new Date(item.created_at).toLocaleString('fr-FR')}</span>
              {item.body ? <span className="tl__text">{item.body}</span> : null}
            </span>
          </div>
        ))}
        {!items.length ? <p className="t-muted">Aucune activité pour le moment.</p> : null}
      </div>
    </Shell>
  )
}

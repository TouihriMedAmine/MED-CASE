import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Icon } from '../components/Icon.jsx'
import { Shell } from '../components/Shell.jsx'

export default function Badges() {
  const [items, setItems] = useState([])
  useEffect(() => { api('/badges/').then(setItems).catch(() => {}) }, [])
  return (
    <Shell title="Badges" subtitle="Paliers de progression">
      <h1>Badges</h1>
      <div className="grid grid--cards u-mt-4">
        {items.map((item) => (
          <article className="card card--pad" key={item.id} style={{ opacity: item.earned ? 1 : 0.55 }}>
            <Icon name={item.icon || 'award'} className="ico--lg" />
            <h2 className="u-mt-3">{item.title}</h2>
            <p className="t-sm t-muted">{item.description}</p>
            <span className={`badge badge--xs u-mt-3 ${item.earned ? 'badge--success' : 'badge--neutral'}`}>{item.earned ? 'Obtenu' : 'À débloquer'}</span>
          </article>
        ))}
      </div>
    </Shell>
  )
}

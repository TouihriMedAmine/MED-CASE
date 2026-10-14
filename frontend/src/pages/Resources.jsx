import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Icon } from '../components/Icon.jsx'
import { Shell } from '../components/Shell.jsx'

export default function Resources() {
  const [items, setItems] = useState([])
  useEffect(() => { api('/resources/').then(setItems).catch(() => {}) }, [])
  return (
    <Shell title="Ressources" subtitle="Guides et fiches">
      <h1>Bibliothèque de ressources</h1>
      <div className="grid grid--cards u-mt-4">
        {items.map((item) => (
          <article className="card card--pad" key={item.id}>
            <Icon name="book-open" />
            <h2 className="u-mt-3">{item.title}</h2>
            <p className="t-xs t-muted">{item.kind} · {item.specialty}</p>
            <p className="t-sm u-mt-2">{item.summary}</p>
          </article>
        ))}
      </div>
    </Shell>
  )
}

import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Shell } from '../components/Shell.jsx'

export default function Notifications() {
  const [items, setItems] = useState([])
  useEffect(() => {
    api('/notifications/').then(setItems).catch(() => {})
  }, [])

  async function markAll() {
    await api('/notifications/', { method: 'POST' })
    setItems((rows) => rows.map((row) => ({ ...row, read: true })))
  }

  return (
    <Shell title="Notifications" subtitle="Centre de notifications">
      <div className="page-head">
        <h1>Notifications</h1>
        <button className="btn btn--outline" type="button" onClick={markAll}>Tout marquer comme lu</button>
      </div>
      <div className="u-col u-gap-3">
        {items.map((item) => (
          <article className="card card--pad" key={item.id} style={{ opacity: item.read ? 0.7 : 1 }}>
            <b>{item.title}</b>
            <p className="t-sm u-mt-2">{item.body}</p>
          </article>
        ))}
        {!items.length ? <p className="t-muted">Aucune notification.</p> : null}
      </div>
    </Shell>
  )
}

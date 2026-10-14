import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Shell } from '../components/Shell.jsx'
import { useUi } from '../ui.jsx'

export default function Messages() {
  const { toast } = useUi()
  const [items, setItems] = useState([])
  const [people, setPeople] = useState([])
  const [form, setForm] = useState({ recipient: '', subject: '', body: '' })

  function load() {
    api('/messages/').then(setItems).catch(() => {})
    api('/users/').then(setPeople).catch(() => setPeople([]))
  }
  useEffect(load, [])

  async function send(event) {
    event.preventDefault()
    try {
      await api('/messages/', { method: 'POST', body: { ...form, recipient: Number(form.recipient) } })
      toast('Message envoyé', 'success')
      setForm({ recipient: '', subject: '', body: '' })
      load()
    } catch (error) {
      toast('Envoi impossible', 'danger', error.message)
    }
  }

  return (
    <Shell title="Messages" subtitle="Échanges avec l’équipe">
      <h1>Messages</h1>
      <div className="u-col u-gap-3 u-mt-4">
        {items.map((item) => (
          <article className="card card--pad" key={item.id}>
            <b>{item.subject}</b>
            <p className="t-xs t-muted">{item.sender_name} → {item.recipient_name}</p>
            <p className="u-mt-2">{item.body}</p>
          </article>
        ))}
      </div>
      {people.length ? (
        <form className="card card--pad u-col u-gap-3 u-mt-5" onSubmit={send}>
          <h2>Nouveau message</h2>
          <select className="select" value={form.recipient} onChange={(e) => setForm({ ...form, recipient: e.target.value })} required>
            <option value="">Destinataire</option>
            {people.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
          </select>
          <input className="input" placeholder="Sujet" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} required />
          <textarea className="textarea" value={form.body} onChange={(e) => setForm({ ...form, body: e.target.value })} required />
          <button className="btn btn--primary" type="submit">Envoyer</button>
        </form>
      ) : <p className="t-sm t-muted u-mt-4">L’envoi d’un nouveau message est ouvert aux formateurs, qui voient l’annuaire.</p>}
    </Shell>
  )
}

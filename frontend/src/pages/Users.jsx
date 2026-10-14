import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { isStaff, useAuth } from '../auth.jsx'
import { CaseGraph } from '../components/CaseGraph.jsx'
import { CohortPanels } from '../components/CohortPanels.jsx'
import { Icon } from '../components/Icon.jsx'
import { Shell } from '../components/Shell.jsx'
import { useUi } from '../ui.jsx'

export default function Users() {
  const { user } = useAuth()
  const { toast } = useUi()
  const [rows, setRows] = useState([])
  const [dash, setDash] = useState(null)
  const [q, setQ] = useState('')
  const [form, setForm] = useState({ first_name: '', last_name: '', email: '', role: 'student', year_label: '1ère année' })

  function load() {
    api('/users/').then(setRows).catch(() => setRows([]))
    api('/dashboard/').then(setDash).catch(() => {})
  }
  useEffect(load, [])

  async function create(event) {
    event.preventDefault()
    try {
      await api('/users/', { method: 'POST', body: form })
      toast('Compte créé', 'success', 'Mot de passe initial : medcase')
      setForm({ first_name: '', last_name: '', email: '', role: 'student', year_label: '1ère année' })
      load()
    } catch (error) {
      toast('Création refusée', 'danger', error.message)
    }
  }

  if (!isStaff(user)) return <Shell title="Administration"><p>Réservé aux formateurs et administrateurs.</p></Shell>

  const visible = rows.filter((row) => `${row.name} ${row.email}`.toLowerCase().includes(q.toLowerCase()))

  return (
    <Shell title="Administration" subtitle="Utilisateurs · cas cliniques">
      <div className="page-head">
        <div className="page-head__text">
          <h1>Administration</h1>
          <p className="page-head__desc">Suivez la promotion et ajoutez des comptes.</p>
        </div>
      </div>
      <section className="grid grid--kpi">
        <article className="kpi"><div className="kpi__label">Étudiants</div><div className="kpi__value">{dash?.students ?? '—'}</div></article>
        <article className="kpi"><div className="kpi__label">Score moyen</div><div className="kpi__value">{dash?.average ?? '—'}<span className="t-sm t-soft"> %</span></div></article>
        <article className="kpi"><div className="kpi__label">Cas publiés</div><div className="kpi__value">{dash?.published ?? '—'}</div></article>
        <article className="kpi"><div className="kpi__label">À corriger</div><div className="kpi__value">{dash?.pending_reviews ?? '—'}</div></article>
      </section>
      <CohortPanels />
      <CaseGraph />
      <form className="card card--pad u-mt-5" onSubmit={create}>
        <div className="card__title u-mb-3">Ajouter un compte</div>
        <div className="grid" style={{ gridTemplateColumns: 'repeat(4, minmax(0,1fr))', gap: 12 }}>
          <input className="input" placeholder="Prénom" value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} required />
          <input className="input" placeholder="Nom" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} required />
          <input className="input" type="email" placeholder="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
          <select className="select" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
            <option value="student">Étudiant</option>
            <option value="trainer">Formateur</option>
          </select>
        </div>
        <button className="btn btn--primary u-mt-3" type="submit"><Icon name="plus" /> Ajouter</button>
      </form>
      <div className="searchbox u-mt-5">
        <Icon name="search" />
        <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Rechercher un utilisateur…" />
      </div>
      <section className="table-wrap u-mt-4">
        <table className="table">
          <thead><tr><th>Nom</th><th>Rôle</th><th>Niveau</th><th>Progression</th><th>Score</th></tr></thead>
          <tbody>
            {visible.map((row) => (
              <tr key={row.id}>
                <td>
                  <span className="celluser">
                    <span className="avatar avatar--sm">{row.initials}</span>
                    <span className="celluser__body">
                      <span className="celluser__name">{row.name}</span>
                      <span className="celluser__mail">{row.email}</span>
                    </span>
                  </span>
                </td>
                <td>{row.role_label}</td>
                <td>{row.year_label || '—'}</td>
                <td>{row.role === 'student' ? `${row.progress} %` : '—'}</td>
                <td>{row.average ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </Shell>
  )
}

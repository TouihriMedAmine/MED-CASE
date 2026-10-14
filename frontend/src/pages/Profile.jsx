import { useState } from 'react'
import { useAuth } from '../auth.jsx'
import { Shell } from '../components/Shell.jsx'
import { useUi } from '../ui.jsx'

export default function Profile() {
  const { user, updateProfile } = useAuth()
  const { toast } = useUi()
  const [form, setForm] = useState({
    first_name: user.first_name,
    last_name: user.last_name,
    year_label: user.year_label || '',
    specialty: user.specialty || '',
    institution: user.institution || '',
  })

  async function submit(event) {
    event.preventDefault()
    try {
      await updateProfile(form)
      toast('Profil enregistré', 'success')
    } catch (error) {
      toast('Mise à jour refusée', 'danger', error.message)
    }
  }

  return (
    <Shell title="Profil" subtitle={user.email}>
      <form className="card card--pad u-col u-gap-4" onSubmit={submit} style={{ maxWidth: 640 }}>
        <h1>Mon profil</h1>
        <div className="u-flex u-gap-3 u-center">
          <span className="avatar avatar--lg">{user.initials}</span>
          <div><b>{user.name}</b><div className="t-sm t-muted">{user.role_label}</div></div>
        </div>
        <label className="field"><span className="label">Prénom</span><input className="input" value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} /></label>
        <label className="field"><span className="label">Nom</span><input className="input" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} /></label>
        <label className="field"><span className="label">Année / fonction</span><input className="input" value={form.year_label} onChange={(e) => setForm({ ...form, year_label: e.target.value })} /></label>
        <label className="field"><span className="label">Spécialité</span><input className="input" value={form.specialty} onChange={(e) => setForm({ ...form, specialty: e.target.value })} /></label>
        <label className="field"><span className="label">Établissement</span><input className="input" value={form.institution} onChange={(e) => setForm({ ...form, institution: e.target.value })} /></label>
        <button className="btn btn--primary" type="submit">Enregistrer</button>
      </form>
    </Shell>
  )
}

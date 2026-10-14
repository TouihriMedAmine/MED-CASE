import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import { BrandMark, Icon } from '../components/Icon.jsx'
import { useUi } from '../ui.jsx'

export default function Register() {
  const { register } = useAuth()
  const { toast } = useUi()
  const navigate = useNavigate()
  const [form, setForm] = useState({ first_name: '', last_name: '', email: '', password: '', year_label: '2ème année' })
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    document.body.classList.add('is-auth')
    return () => document.body.classList.remove('is-auth')
  }, [])

  function set(field, value) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    try {
      await register(form)
      toast('Compte créé', 'success')
      navigate('/dashboard')
    } catch (error) {
      toast('Inscription impossible', 'danger', error.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth">
      <aside className="auth__aside">
        <Link className="auth__brand" to="/login">
          <BrandMark />
          <span>
            <span className="brandname"><b>MED</b> CASE</span>
            <span className="brandsub">Étude de cas patients</span>
          </span>
        </Link>
        <div className="auth__hero">
          <h1 className="display">Rejoignez la<br /><em>promotion.</em></h1>
          <p className="lead">Le compte créé ici est un compte étudiant. Les formateurs sont ajoutés depuis l’administration.</p>
        </div>
      </aside>
      <main className="auth__main">
        <div className="auth__card">
          <form onSubmit={submit} style={{ padding: '40px 44px' }}>
            <h1 className="auth__title">Créer un compte</h1>
            <div className="u-col u-gap-4 u-mt-5">
              <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div className="field">
                  <label className="label">Prénom</label>
                  <input className="input" value={form.first_name} onChange={(e) => set('first_name', e.target.value)} required />
                </div>
                <div className="field">
                  <label className="label">Nom</label>
                  <input className="input" value={form.last_name} onChange={(e) => set('last_name', e.target.value)} required />
                </div>
              </div>
              <div className="field">
                <label className="label">Email</label>
                <input className="input" type="email" value={form.email} onChange={(e) => set('email', e.target.value)} required />
              </div>
              <div className="field">
                <label className="label">Année</label>
                <select className="select" value={form.year_label} onChange={(e) => set('year_label', e.target.value)}>
                  <option>1ère année</option>
                  <option>2ème année</option>
                  <option>3ème année</option>
                  <option>Internat</option>
                </select>
              </div>
              <div className="field">
                <label className="label">Mot de passe</label>
                <input className="input" type="password" value={form.password} onChange={(e) => set('password', e.target.value)} required minLength={4} />
              </div>
              <button className="btn btn--primary btn--lg btn--block" disabled={busy} type="submit">
                <Icon name="check" /> Créer mon compte
              </button>
              <Link to="/login" className="t-sm t-brand">Déjà inscrit ? Se connecter</Link>
            </div>
          </form>
        </div>
      </main>
    </div>
  )
}

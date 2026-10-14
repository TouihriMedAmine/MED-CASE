import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { homeFor, useAuth } from '../auth.jsx'
import { BrandMark, Icon } from '../components/Icon.jsx'
import { useUi } from '../ui.jsx'

const DEMOS = [
  { role: 'admin', login: 'admin', password: 'admin', label: 'Administrateur', hint: 'admin / admin', icon: 'shield' },
  { role: 'trainer', login: 'formateur@medcase.ma', password: 'medcase', label: 'Formateur', hint: 'formateur@medcase.ma / medcase', icon: 'user-check' },
  { role: 'student', login: 'etudiant@medcase.ma', password: 'medcase', label: 'Étudiant', hint: 'etudiant@medcase.ma / medcase', icon: 'graduation' },
]

export default function Login() {
  const { login } = useAuth()
  const { toast } = useUi()
  const navigate = useNavigate()
  const [role, setRole] = useState('student')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [show, setShow] = useState(false)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    document.body.classList.add('is-auth')
    return () => document.body.classList.remove('is-auth')
  }, [])

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    try {
      const user = await login(email, password)
      toast('Connexion réussie', 'success', user.name)
      navigate(homeFor(user))
    } catch (error) {
      toast('Identifiants incorrects', 'danger', error.message)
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
          <h1 className="display">Apprenez. Analysez.<br /><em>Développez votre<br />raisonnement clinique.</em></h1>
          <p className="lead">Une plateforme interactive pour étudier des cas patients, renforcer vos compétences et progresser chaque jour.</p>
        </div>
        <div className="auth__features">
          <div className="u-flex u-gap-3">
            <span className="tile__icon" style={{ background: 'var(--brand-tint)', color: 'var(--brand-600)' }}><Icon name="file-text" className="ico--lg" /></span>
            <span><strong style={{ display: 'block' }}>Cas réels</strong><span className="t-xs t-muted">Des cas cliniques structurés</span></span>
          </div>
          <div className="u-flex u-gap-3">
            <span className="tile__icon" style={{ background: 'var(--violet-soft)', color: 'var(--violet)' }}><Icon name="brain" className="ico--lg" /></span>
            <span><strong style={{ display: 'block' }}>Raisonnement</strong><span className="t-xs t-muted">Mots-clés, résumé, diagnostic</span></span>
          </div>
        </div>
        <p className="auth__foot">© {new Date().getFullYear()} Med Case</p>
      </aside>

      <main className="auth__main">
        <div className="auth__card">
          <div style={{ padding: '48px 44px 4px' }}>
            <h1 className="auth__title">Bienvenue !</h1>
            <p className="auth__lead">Connectez-vous pour continuer</p>
          </div>
          <div style={{ padding: '24px 44px 36px' }}>
            <div className="grid" style={{ gridTemplateColumns: 'repeat(3,minmax(0,1fr))', gap: 12 }}>
              {[
                ['student', 'Étudiant', 'graduation', 'var(--brand-600)'],
                ['trainer', 'Formateur', 'user-check', 'var(--violet)'],
                ['admin', 'Admin', 'shield', 'var(--warning)'],
              ].map(([id, label, icon, color]) => (
                <button
                  key={id}
                  type="button"
                  className={`roleswitch__item${role === id ? ' is-active' : ''}`}
                  onClick={() => setRole(id)}
                >
                  <Icon name={icon} className="ico--xl" />
                  <span style={{ fontSize: 14, fontWeight: 600, color }}>{label}</span>
                </button>
              ))}
            </div>
            <form id="login-form" onSubmit={submit} style={{ marginTop: 20 }}>
              <div className="u-col u-gap-4">
                <div className="field">
                  <label className="label" htmlFor="email">Adresse email</label>
                  <div className="input-group">
                    <Icon name="mail" />
                    <input className="input" id="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="prenom.nom@medcase.ma" autoComplete="username" required />
                  </div>
                </div>
                <div className="field">
                  <label className="label" htmlFor="password">Mot de passe</label>
                  <div className="input-group input-group--right">
                    <Icon name="lock" />
                    <input className="input" id="password" type={show ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" autoComplete="current-password" required />
                    <button className="input-group__btn" type="button" aria-label="Afficher le mot de passe" onClick={() => setShow((v) => !v)}>
                      <Icon name={show ? 'eye-off' : 'eye'} />
                    </button>
                  </div>
                </div>
                <button className="btn btn--primary btn--lg btn--block" type="submit" disabled={busy}>
                  <Icon name="arrow-right" /> Se connecter
                </button>
              </div>
            </form>
            <div className="alert alert--brand u-mt-5" style={{ alignItems: 'flex-start', flexDirection: 'column', gap: 10 }}>
              <strong className="t-sm">Comptes de démonstration</strong>
              {DEMOS.filter((demo) => demo.role === role || role === 'student').slice(0, role === 'student' ? 3 : 1).map((demo) => (
                <button
                  key={demo.login}
                  type="button"
                  className="btn btn--outline btn--sm"
                  style={{ width: '100%', justifyContent: 'space-between' }}
                  onClick={() => { setEmail(demo.login); setPassword(demo.password); setRole(demo.role) }}
                >
                  <span className="u-center u-gap-2"><Icon name={demo.icon} className="ico--sm" /> {demo.label}</span>
                  <code className="mono t-xs">{demo.hint}</code>
                </button>
              ))}
            </div>
          </div>
          <div className="auth__foot-link">
            Pas encore de compte ? <Link to="/register" className="t-brand t-strong">Créer un compte</Link>
          </div>
        </div>
      </main>
    </div>
  )
}

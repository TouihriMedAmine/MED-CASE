import { useState } from 'react'
import { useAuth } from '../auth.jsx'
import { Shell } from '../components/Shell.jsx'
import { useUi } from '../ui.jsx'

export default function Settings() {
  const { updateProfile } = useAuth()
  const { toast } = useUi()
  const [password, setPassword] = useState('')

  async function submit(event) {
    event.preventDefault()
    try {
      await updateProfile({ password })
      setPassword('')
      toast('Mot de passe mis à jour', 'success')
    } catch (error) {
      toast('Modification refusée', 'danger', error.message)
    }
  }

  return (
    <Shell title="Paramètres" subtitle="Sécurité du compte">
      <form className="card card--pad u-col u-gap-4" onSubmit={submit} style={{ maxWidth: 480 }}>
        <h1>Paramètres</h1>
        <label className="field">
          <span className="label">Nouveau mot de passe</span>
          <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={4} required />
        </label>
        <button className="btn btn--primary" type="submit">Mettre à jour</button>
      </form>
    </Shell>
  )
}

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { isStaff, useAuth } from '../auth.jsx'
import { Shell } from '../components/Shell.jsx'
import { useUi } from '../ui.jsx'

const EMPTY = {
  title: '', specialty: 'Pneumologie', level: 2, patient_label: '',
  summary: '', narrative: '', expected_diagnosis: '', status: 'draft',
}

export default function CaseNew() {
  const { user } = useAuth()
  const { toast } = useUi()
  const navigate = useNavigate()
  const [form, setForm] = useState(EMPTY)
  const [brief, setBrief] = useState({ specialty: 'Pneumologie', level: 2, text: '' })
  const [generating, setGenerating] = useState(false)

  function set(field, value) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  async function submit(event) {
    event.preventDefault()
    try {
      const keywords = form.keywords
      const created = await api('/cases/', {
        method: 'POST',
        body: {
          ...form,
          level: Number(form.level),
          expected_keywords: keywords ? keywords.split(',').map((item) => item.trim()).filter(Boolean) : [],
        },
      })
      toast('Cas créé', 'success', created.title)
      navigate(`/cases/${created.slug}/scoring`)
    } catch (error) {
      toast('Création refusée', 'danger', error.message)
    }
  }

  async function generate(event) {
    event.preventDefault()
    setGenerating(true)
    try {
      const result = await api('/intelligence/cases/generate/', {
        method: 'POST',
        body: { specialty: brief.specialty, level: Number(brief.level), brief: brief.text },
      })
      if (!result.available || !result.case) {
        toast('Brouillon non créé', 'danger', result.detail || 'Aucun cas n’a été enregistré.')
        return
      }
      toast('Brouillon enregistré', 'success', 'Il n’est pas publié.')
      navigate(`/cases/${result.case.slug}`)
    } catch (error) {
      toast('Brouillon non créé', 'danger', error.message)
    } finally {
      setGenerating(false)
    }
  }

  if (!isStaff(user)) return <Shell title="Nouveau cas"><p>Réservé aux formateurs.</p></Shell>

  return (
    <Shell title="Nouveau cas clinique" subtitle="Brouillon formateur">
      <form className="card card--pad u-col u-gap-4 u-mb-5" onSubmit={generate}>
        <h1>Brouillon proposé</h1>
        <p className="t-sm t-muted">Le modèle rédige un cas fictif. Il reste en brouillon : seul un formateur peut le publier.</p>
        <div className="grid" style={{ gridTemplateColumns: '1fr 160px', gap: 12 }}>
          <label className="field"><span className="label">Spécialité</span>
            <input className="input" value={brief.specialty} onChange={(e) => setBrief({ ...brief, specialty: e.target.value })} required />
          </label>
          <label className="field"><span className="label">Niveau</span>
            <select className="select" value={brief.level} onChange={(e) => setBrief({ ...brief, level: e.target.value })}>
              <option value={1}>1</option><option value={2}>2</option><option value={3}>3</option>
            </select>
          </label>
        </div>
        <label className="field"><span className="label">Consigne</span>
          <textarea className="textarea" value={brief.text} onChange={(e) => setBrief({ ...brief, text: e.target.value })} placeholder="Adulte, dyspnée aiguë, sans nommer le diagnostic" />
        </label>
        <button className="btn btn--outline" type="submit" disabled={generating}>{generating ? 'Rédaction…' : 'Générer un brouillon'}</button>
      </form>
      <form className="card card--pad u-col u-gap-4" onSubmit={submit}>
        <h1>Nouveau cas clinique</h1>
        <label className="field"><span className="label">Titre</span><input className="input" value={form.title} onChange={(e) => set('title', e.target.value)} required /></label>
        <div className="grid" style={{ gridTemplateColumns: '1fr 160px', gap: 12 }}>
          <label className="field"><span className="label">Spécialité</span><input className="input" value={form.specialty} onChange={(e) => set('specialty', e.target.value)} /></label>
          <label className="field"><span className="label">Niveau</span>
            <select className="select" value={form.level} onChange={(e) => set('level', e.target.value)}>
              <option value={1}>1</option><option value={2}>2</option><option value={3}>3</option>
            </select>
          </label>
        </div>
        <label className="field"><span className="label">Patient</span><input className="input" value={form.patient_label} onChange={(e) => set('patient_label', e.target.value)} placeholder="Homme, 28 ans" /></label>
        <label className="field"><span className="label">Résumé</span><textarea className="textarea" value={form.summary} onChange={(e) => set('summary', e.target.value)} /></label>
        <label className="field"><span className="label">Récit</span><textarea className="textarea" value={form.narrative} onChange={(e) => set('narrative', e.target.value)} /></label>
        <label className="field"><span className="label">Diagnostic attendu</span><input className="input" value={form.expected_diagnosis} onChange={(e) => set('expected_diagnosis', e.target.value)} /></label>
        <label className="field"><span className="label">Mots-clés attendus, séparés par des virgules</span><input className="input" value={form.keywords || ''} onChange={(e) => set('keywords', e.target.value)} /></label>
        <label className="field"><span className="label">Statut</span>
          <select className="select" value={form.status} onChange={(e) => set('status', e.target.value)}>
            <option value="draft">Brouillon</option>
            <option value="published">Publié</option>
          </select>
        </label>
        <button className="btn btn--primary" type="submit">Enregistrer le cas</button>
      </form>
    </Shell>
  )
}

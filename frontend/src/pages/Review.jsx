import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { isStaff, useAuth } from '../auth.jsx'
import { Shell } from '../components/Shell.jsx'
import { useUi } from '../ui.jsx'

export default function Review() {
  const { user } = useAuth()
  const { toast } = useUi()
  const [rows, setRows] = useState([])
  const [active, setActive] = useState(null)
  const [score, setScore] = useState('')
  const [comment, setComment] = useState('')

  function load() {
    api('/reviews/').then(setRows).catch(() => setRows([]))
  }
  useEffect(load, [])

  async function publish() {
    try {
      await api(`/reviews/${active.id}/`, {
        method: 'PATCH',
        body: { final_score: Number(score), trainer_comment: comment, publish: true },
      })
      toast('Note finale publiée', 'success')
      setActive(null)
      load()
    } catch (error) {
      toast('Correction refusée', 'danger', error.message)
    }
  }

  if (!isStaff(user)) return <Shell title="Corrections"><p>Réservé aux formateurs.</p></Shell>

  return (
    <Shell title="Console de correction" subtitle="Note provisoire vers note finale">
      <h1>Corrections</h1>
      <section className="table-wrap u-mt-4">
        <table className="table">
          <thead>
            <tr><th>Étudiant</th><th>Cas</th><th>Auto</th><th>Finale</th><th>Statut</th><th></th></tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td>{row.student.name}</td>
                <td>{row.case.title}</td>
                <td>{row.auto_score ?? '—'} %</td>
                <td>{row.final_score ?? '—'}</td>
                <td>{row.status === 'graded' ? 'Finale' : 'Provisoire'}</td>
                <td>
                  <button className="btn btn--sm btn--outline" type="button" onClick={() => { setActive(row); setScore(row.final_score ?? row.auto_score ?? ''); setComment(row.trainer_comment || '') }}>Corriger</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length ? <p className="t-muted" style={{ padding: 16 }}>Aucune copie soumise.</p> : null}
      </section>
      {active ? (
        <section className="card card--pad u-col u-gap-3 u-mt-5">
          <h2>{active.student.name} — {active.case.title}</h2>
          <p className="t-sm">{active.summary}</p>
          <p className="t-sm"><b>Diagnostic :</b> {active.diagnosis || '—'}</p>
          <div className="u-flex u-wrap u-gap-2">
            {(active.keywords || []).map((word) => <span className="chip chip--plain" key={word}>{word}</span>)}
          </div>
          <label className="field"><span className="label">Note finale (%)</span>
            <input className="input" type="number" min="0" max="100" value={score} onChange={(e) => setScore(e.target.value)} />
          </label>
          <label className="field"><span className="label">Commentaire</span>
            <textarea className="textarea" value={comment} onChange={(e) => setComment(e.target.value)} />
          </label>
          <div className="u-flex u-gap-2">
            <button className="btn btn--primary" type="button" onClick={publish}>Publier la note finale</button>
            <Link className="btn btn--outline" to={`/cases/${active.case.slug}/report?student=${active.student.id}`}>Rapport</Link>
          </div>
        </section>
      ) : null}
    </Shell>
  )
}

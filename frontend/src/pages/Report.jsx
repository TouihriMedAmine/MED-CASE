import { useEffect, useState } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api.js'
import { Shell } from '../components/Shell.jsx'

const UNAVAILABLE = "L'analyse IA est temporairement indisponible. Votre évaluation habituelle reste disponible."

export default function Report() {
  const { slug } = useParams()
  const [params] = useSearchParams()
  const student = params.get('student')
  const [attempt, setAttempt] = useState(null)
  const [analysis, setAnalysis] = useState(null)
  const [replay, setReplay] = useState(null)
  const [concept, setConcept] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [reading, setReading] = useState(false)

  useEffect(() => {
    const query = student ? `?student=${student}` : ''
    api(`/cases/${slug}/attempt/${query}`).then((data) => {
      setAttempt(data)
      if (data?.id && data.status !== 'in_progress') {
        api(`/intelligence/debrief/${data.id}/`).then(setAnalysis).catch(() => {})
        api(`/intelligence/replay/${data.id}/`).then(setReplay).catch(() => {})
        api(`/intelligence/concept-map/${data.id}/`).then(setConcept).catch(() => {})
      }
    }).catch((err) => setError(err.message))
  }, [slug, student])

  useEffect(() => {
    if (!attempt?.id || analysis?.status !== 'running') return undefined
    const timer = setTimeout(() => {
      api(`/intelligence/debrief/${attempt.id}/`).then(setAnalysis).catch(() => {})
    }, 3000)
    return () => clearTimeout(timer)
  }, [attempt, analysis])

  async function readMap() {
    setReading(true)
    try {
      setConcept(await api(`/intelligence/concept-map/${attempt.id}/`, { method: 'POST' }))
    } catch (err) {
      setConcept({
        available: false,
        status: 'unavailable',
        detail: err.message || UNAVAILABLE,
        deterministic_score: attempt.auto_score,
      })
    } finally {
      setReading(false)
    }
  }

  async function analyse() {
    setBusy(true)
    try {
      setAnalysis(await api(`/intelligence/evaluate/${attempt.id}/`, { method: 'POST' }))
    } catch (err) {
      setAnalysis({
        available: false,
        status: 'unavailable',
        detail: err.message || UNAVAILABLE,
        deterministic_score: attempt.auto_score,
        ai_reasoning_score: null,
        trainer_score: attempt.final_score,
        debrief: {},
      })
    } finally {
      setBusy(false)
    }
  }

  const debrief = analysis?.debrief || {}
  const ready = analysis?.status === 'ready'
  const running = analysis?.status === 'running' || busy

  return (
    <Shell title="Rapport" subtitle="Document imprimable">
      <div className="page-head">
        <div className="page-head__text"><h1>Rapport d’évaluation</h1></div>
        <button className="btn btn--primary" type="button" onClick={() => window.print()}>Exporter en PDF</button>
      </div>
      {error ? <p>{error}</p> : null}
      {attempt ? (
        <article className="doc card card--pad">
          <h2>{attempt.case.title}</h2>
          <p>{attempt.student.name} · {attempt.case.specialty}</p>
          <p><b>Score automatique : {attempt.auto_score ?? '—'} %</b></p>
          <p><b>Raisonnement : {ready ? `${analysis.ai_reasoning_score} %` : '—'}</b></p>
          <p><b>Note finale : {attempt.final_score ?? '—'} %</b></p>
          <p className="t-sm t-muted">Le raisonnement ne remplace ni le score automatique ni la note du formateur.</p>
          <p>{attempt.summary}</p>
          <p><b>Diagnostic :</b> {attempt.diagnosis || '—'}</p>
          {attempt.trainer_comment ? <p><b>Commentaire :</b> {attempt.trainer_comment}</p> : null}
          <div className="u-flex u-wrap u-gap-2 u-mt-3">
            {(attempt.keywords || []).map((word) => <span className="chip chip--plain" key={word}>{word}</span>)}
          </div>
        </article>
      ) : null}

      {attempt && attempt.status !== 'in_progress' ? (
        <section className="card u-mt-5">
          <div className="card__head">
            <div className="card__titles">
              <span className="card__title">Débrief de raisonnement</span>
              <span className="card__sub">Simulation pédagogique, pas un avis clinique</span>
            </div>
            {!ready ? (
              <button className="btn btn--outline btn--sm" type="button" onClick={analyse} disabled={running}>
                {running ? 'Analyse en cours…' : 'Analyser le raisonnement'}
              </button>
            ) : null}
          </div>
          <div className="card__body u-col u-gap-3">
            {analysis?.detail ? <p>{analysis.detail}</p> : null}
            {ready && !debrief.why_wrong ? <p className="t-sm t-muted">Le score de raisonnement est enregistré. Le texte du débrief n’a pas pu être rédigé.</p> : null}
            {debrief.why_wrong ? <p><b>Pourquoi cette réponse reste limitée.</b> {debrief.why_wrong}</p> : null}
            {debrief.did_well?.length ? <p><b>Ce qui tient :</b> {debrief.did_well.join(' · ')}</p> : null}
            {debrief.missed?.length ? <p><b>Ce qui manque :</b> {debrief.missed.join(' · ')}</p> : null}
            {debrief.recommended_revision ? <p><b>Révision :</b> {debrief.recommended_revision}</p> : null}
            {(analysis?.errors || []).map((item) => (
              <p className="t-sm" key={`${item.type}-${item.explanation}`}>{item.label} — {item.explanation}</p>
            ))}
          </div>
        </section>
      ) : null}

      {attempt && attempt.status !== 'in_progress' ? (
        <section className="card u-mt-5">
          <div className="card__head">
            <div className="card__titles">
              <span className="card__title">Lecture de la carte</span>
              <span className="card__sub">Le sens des nœuds. Le score automatique, qui compte les nœuds, ne change pas.</span>
            </div>
            {concept?.status !== 'ready' ? (
              <button className="btn btn--outline btn--sm" type="button" onClick={readMap} disabled={reading}>
                {reading ? 'Lecture…' : 'Lire la carte'}
              </button>
            ) : null}
          </div>
          <div className="card__body u-col u-gap-3">
            {concept?.detail ? <p>{concept.detail}</p> : null}
            {concept?.status === 'ready' ? (
              <>
                <p><b>Sens de la carte : {concept.score} %</b></p>
                <p className="t-sm t-muted">Score automatique de la copie : {concept.deterministic_score ?? '—'} %. Points de la carte : {concept.deterministic_map ?? '—'}.</p>
                {concept.missing_concepts?.length ? <p><b>Notions absentes :</b> {concept.missing_concepts.join(' · ')}</p> : null}
                {concept.incorrect_relationships?.length ? <p><b>Liens à revoir :</b> {concept.incorrect_relationships.join(' · ')}</p> : null}
                {concept.strengths?.length ? <p><b>Ce qui tient :</b> {concept.strengths.join(' · ')}</p> : null}
                {concept.feedback?.map((line) => <p className="t-sm" key={line}>{line}</p>)}
              </>
            ) : null}
          </div>
        </section>
      ) : null}

      {replay && attempt && attempt.status !== 'in_progress' ? (
        <section className="card u-mt-5">
          <div className="card__head"><span className="card__title">Rejeu du raisonnement</span></div>
          <div className="card__body">
            {replay.events.length ? (
              <div className="timeline">
                {replay.events.map((event) => (
                  <div className="tl" key={`${event.kind}-${event.created_at}`}>
                    <span className="tl__rail"><span className="tl__dot tl__dot--brand" /></span>
                    <span className="tl__body">
                      <span className="tl__title">{event.label}</span>
                      <span className="tl__meta">{event.detail}</span>
                    </span>
                  </div>
                ))}
              </div>
            ) : <p className="t-sm t-muted">Aucune étape n’a été enregistrée pour cette copie.</p>}
          </div>
        </section>
      ) : null}
    </Shell>
  )
}

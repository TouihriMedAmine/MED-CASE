import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { isStaff, useAuth } from '../auth.jsx'
import { Icon } from '../components/Icon.jsx'
import { Shell } from '../components/Shell.jsx'
import { useUi } from '../ui.jsx'

const STEPS = ['Analyser', 'Résumer', 'Modéliser', 'Évaluer']

export default function Workspace() {
  const { slug } = useParams()
  const { user } = useAuth()
  const { toast } = useUi()
  const [item, setItem] = useState(null)
  const [attempt, setAttempt] = useState(null)
  const [review, setReview] = useState(null)
  const [draft, setDraft] = useState('')
  const [node, setNode] = useState('')
  const [vital, setVital] = useState('stable')
  const [hints, setHints] = useState([])
  const [hintNote, setHintNote] = useState('')
  const [asking, setAsking] = useState(false)

  function track(kind) {
    api('/intelligence/events/', { method: 'POST', body: { kind, slug } }).catch(() => {})
  }

  useEffect(() => {
    if (isStaff(user)) return
    Promise.all([api(`/cases/${slug}/`), api(`/cases/${slug}/attempt/`)]).then(([caseData, attemptData]) => {
      setItem(caseData)
      setAttempt(attemptData)
      if (attemptData?.id) api(`/intelligence/hints/${attemptData.id}/`).then((data) => setHints(data.hints || [])).catch(() => {})
      track('CASE_OPENED')
    }).catch((error) => toast('Atelier indisponible', 'danger', error.message))
  }, [slug, user])

  const words = useMemo(() => (attempt?.summary || '').trim().split(/\s+/).filter(Boolean).length, [attempt?.summary])

  function patch(partial) {
    const next = { ...attempt, ...partial }
    setAttempt(next)
    api(`/cases/${slug}/attempt/`, { method: 'PATCH', body: partial }).catch((error) => toast('Enregistrement refusé', 'danger', error.message))
  }

  function addKeyword(value) {
    const word = (value || draft).trim()
    if (!word || attempt.keywords.includes(word)) return
    patch({ keywords: [...attempt.keywords, word], step: Math.max(attempt.step, 1) })
    setDraft('')
  }

  async function askHint() {
    setAsking(true)
    try {
      const data = await api(`/intelligence/tutor/${attempt.id}/`, { method: 'POST', body: {} })
      setHints(data.hints || [])
      setHintNote(data.available ? '' : (data.detail || "L'analyse IA est temporairement indisponible. Votre évaluation habituelle reste disponible."))
    } catch (error) {
      setHintNote(error.message || "L'analyse IA est temporairement indisponible. Votre évaluation habituelle reste disponible.")
    } finally {
      setAsking(false)
    }
  }

  async function submit() {
    try {
      const data = await api(`/cases/${slug}/attempt/`, {
        method: 'POST',
        body: {
          keywords: attempt.keywords,
          summary: attempt.summary,
          map_nodes: attempt.map_nodes,
          diagnosis: attempt.diagnosis,
        },
      })
      setAttempt(data)
      setReview(data.review)
      toast('Copie soumise', 'success', `Score automatique : ${data.auto_score} %`)
      api(`/intelligence/evaluate/${data.id}/`, { method: 'POST' }).then((analysis) => {
        if (analysis.available) toast('Raisonnement', 'info', 'Le débrief est dans le rapport. Il ne remplace pas le score automatique.')
        else if (analysis.detail) toast('Analyse IA', 'info', analysis.detail)
      }).catch(() => toast('Analyse IA', 'info', "L'analyse IA est temporairement indisponible. Votre évaluation habituelle reste disponible."))
    } catch (error) {
      toast('Soumission refusée', 'danger', error.message)
    }
  }

  if (isStaff(user)) {
    return (
      <Shell title="Atelier">
        <p>L’atelier est l’espace de l’étudiant. Ouvrez les <Link to="/reviews">corrections</Link> pour noter une copie.</p>
      </Shell>
    )
  }
  if (!item || !attempt) return <Shell title="Atelier"><p className="t-muted">Chargement…</p></Shell>

  const locked = attempt.status === 'graded' || attempt.status === 'submitted'

  return (
    <Shell title={item.title} subtitle={`Cas en cours · ${item.specialty}`}>
      <section className="patientframe">
        <div className="patientframe__top">
          <span className="patientframe__where">{item.location || item.context}</span>
          <span className="patientframe__role">{item.role_prompt}</span>
        </div>
        <p className="patientframe__story">{item.narrative}</p>
        <div className="vitals">
          {(item.vitals || []).map((row) => (
            <div className={`vitals__item${vital === 'warn' ? ' is-warn' : ''}${vital === 'alert' ? ' is-alert' : ''}`} key={row.label}>
              <b>{row[vital]}</b><span>{row.label}</span>
            </div>
          ))}
        </div>
        {item.vitals?.length ? (
          <div className="u-flex u-wrap u-gap-2 u-mt-4">
            <button className="btn btn--sm" type="button" onClick={() => { setVital('stable'); track('VITALS_VIEWED') }}>Patient stable</button>
            <button className="btn btn--sm" type="button" onClick={() => { setVital('warn'); track('VITALS_VIEWED') }}>Aggravation</button>
            <button className="btn btn--sm" type="button" onClick={() => { setVital('alert'); track('VITALS_VIEWED') }}>Décompensation</button>
          </div>
        ) : null}
      </section>

      <ol className="stepper" aria-label="Progression">
        {STEPS.map((label, index) => (
          <li className={`step${attempt.step === index + 1 ? ' is-active' : ''}${attempt.step > index + 1 ? ' is-done' : ''}`} key={label}>
            <span className="step__num">{index + 1}</span>
            <span className="step__title">{label}</span>
          </li>
        ))}
      </ol>

      <div className="grid grid--steps">
        <section className="card">
          <div className="card__head"><span className="card__title">1 · Mots-clés</span></div>
          <div className="card__body u-col u-gap-3">
            <div className="u-flex u-wrap u-gap-2">
              {attempt.keywords.map((word) => (
                <span className="chip" key={word}>
                  {word}
                  {!locked ? <button className="chip__x" type="button" aria-label="Retirer" onClick={() => patch({ keywords: attempt.keywords.filter((item) => item !== word) })}><Icon name="x" /></button> : null}
                </span>
              ))}
            </div>
            {!locked ? (
              <div className="u-flex u-gap-2">
                <input className="input" value={draft} onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addKeyword() } }} placeholder="Ajouter un mot-clé…" />
                <button className="btn btn--outline" type="button" onClick={() => addKeyword()}><Icon name="plus" /> Ajouter</button>
              </div>
            ) : null}
            <div className="u-flex u-wrap u-gap-2">
              {(item.suggestions || []).map((word) => (
                <button className="chip chip--plain" type="button" key={word} onClick={() => addKeyword(word)}>{word}</button>
              ))}
            </div>
          </div>
        </section>

        <section className="card">
          <div className="card__head"><span className="card__title">2 · Résumé</span><span className="t-xs t-muted">{words} mots</span></div>
          <div className="card__body">
            <textarea className="textarea" style={{ minHeight: 180 }} value={attempt.summary} disabled={locked} onChange={(e) => setAttempt({ ...attempt, summary: e.target.value })} onBlur={() => patch({ summary: attempt.summary, step: Math.max(attempt.step, 2) })} />
            <p className="t-xs t-soft u-mt-2">Entre 50 et 400 mots.</p>
          </div>
        </section>
      </div>

      <div className="grid grid--steps u-mt-5">
        <section className="card">
          <div className="card__head"><span className="card__title">3 · Carte conceptuelle</span></div>
          <div className="card__body u-col u-gap-3">
            <div className="u-flex u-wrap u-gap-2">
              {(attempt.map_nodes || []).map((entry) => <span className="chip" key={entry}>{entry}</span>)}
            </div>
            {!locked ? (
              <div className="u-flex u-gap-2">
                <input className="input" value={node} onChange={(e) => setNode(e.target.value)} placeholder="Ajouter un nœud…" />
                <button className="btn btn--outline" type="button" onClick={() => {
                  if (!node.trim()) return
                  patch({ map_nodes: [...(attempt.map_nodes || []), node.trim()], step: Math.max(attempt.step, 3) })
                  setNode('')
                }}>Ajouter</button>
              </div>
            ) : null}
          </div>
        </section>
        <section className="card">
          <div className="card__head"><span className="card__title">4 · Diagnostic</span></div>
          <div className="card__body u-col u-gap-3">
            <input className="input" value={attempt.diagnosis || ''} disabled={locked} placeholder="Votre diagnostic" onChange={(e) => setAttempt({ ...attempt, diagnosis: e.target.value })} onBlur={() => patch({ diagnosis: attempt.diagnosis, step: 4 })} />
            {attempt.score != null ? <p><b>Score {attempt.final_score != null ? 'final' : 'automatique'} : {attempt.score} %</b></p> : null}
            {attempt.trainer_comment ? <p className="t-sm">{attempt.trainer_comment}</p> : null}
            {review ? (
              <div className="u-flex u-wrap u-gap-2">
                {review.keyword_missed.map((word) => <span className="badge badge--danger badge--xs" key={word}>manque {word}</span>)}
                {review.keyword_extra.map((word) => <span className="badge badge--warning badge--xs" key={word}>en trop {word}</span>)}
              </div>
            ) : null}
            {!locked ? <button className="btn btn--primary" type="button" onClick={submit}><Icon name="send" /> Soumettre</button> : <Link className="btn btn--outline" to={`/cases/${slug}/report`}>Voir le rapport</Link>}
          </div>
        </section>
      </div>

      <section className="card u-mt-5">
        <div className="card__head">
          <div className="card__titles">
            <span className="card__title">Tuteur</span>
            <span className="card__sub">Un indice à la fois. Le diagnostic reste à trouver.</span>
          </div>
          {!locked ? (
            <button className="btn btn--outline btn--sm" type="button" onClick={askHint} disabled={asking || hints.length > 4}>
              <Icon name="sparkles" /> {asking ? 'Indice en cours…' : 'Demander un indice'}
            </button>
          ) : null}
        </div>
        <div className="card__body u-col u-gap-3">
          {hintNote ? <p>{hintNote}</p> : null}
          {hints.map((hint) => (
            <p key={hint.id}><b>Niveau {hint.level}.</b> {hint.message}</p>
          ))}
          {!hints.length && !hintNote ? <p className="t-sm t-muted">Aucun indice pour l’instant. Le score de la copie ne dépend pas de cette aide.</p> : null}
        </div>
      </section>
    </Shell>
  )
}

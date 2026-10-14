import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api.js'
import { isStaff, useAuth } from '../auth.jsx'
import { Shell } from '../components/Shell.jsx'
import { useUi } from '../ui.jsx'

const AXES = [
  ['weight_keywords', 'Mots-clés', 'keywords'],
  ['weight_summary', 'Résumé clinique', 'summary'],
  ['weight_map', 'Carte conceptuelle', 'map'],
  ['weight_diagnosis', 'Diagnostic final', 'diagnosis'],
]
const PRESETS = {
  'Équilibré': [40, 30, 20, 10],
  'Diagnostique': [15, 15, 15, 55],
  'Rédactionnel': [30, 45, 15, 10],
  'Mots-clés': [70, 10, 10, 10],
}
const COLORS = ['var(--brand-500)', 'var(--info)', 'var(--violet)', 'var(--warning)']

export default function Scoring() {
  const { slug } = useParams()
  const { user } = useAuth()
  const { toast } = useUi()
  const [weights, setWeights] = useState([40, 30, 20, 10])
  const [suggesting, setSuggesting] = useState(false)
  const [rationale, setRationale] = useState('')
  const total = weights.reduce((sum, value) => sum + value, 0)

  useEffect(() => {
    api(`/cases/${slug}/`).then((item) => {
      setWeights([item.weight_keywords, item.weight_summary, item.weight_map, item.weight_diagnosis])
    }).catch((error) => toast('Barème indisponible', 'danger', error.message))
  }, [slug])

  async function suggest() {
    setSuggesting(true)
    try {
      const result = await api(`/intelligence/cases/${slug}/rubric/`, { method: 'POST', body: {} })
      if (!result.available) {
        toast('Barème non proposé', 'danger', result.detail)
        return
      }
      setWeights([result.weight_keywords, result.weight_summary, result.weight_map, result.weight_diagnosis])
      setRationale(result.detail || '')
      toast('Barème proposé', 'success', 'Il n’est pas encore enregistré.')
    } catch (error) {
      toast('Barème non proposé', 'danger', error.message)
    } finally {
      setSuggesting(false)
    }
  }

  async function save() {
    if (total !== 100) {
      toast('Barème non applicable', 'danger', `La somme doit être exactement 100 % (actuellement ${total} %).`)
      return
    }
    try {
      await api(`/cases/${slug}/`, {
        method: 'PATCH',
        body: {
          weight_keywords: weights[0],
          weight_summary: weights[1],
          weight_map: weights[2],
          weight_diagnosis: weights[3],
        },
      })
      toast('Barème enregistré', 'success', 'Il s’appliquera aux prochaines soumissions.')
    } catch (error) {
      toast('Enregistrement refusé', 'danger', error.message)
    }
  }

  if (!isStaff(user)) {
    return <Shell title="Barème"><p>Seul un formateur peut modifier le barème.</p></Shell>
  }

  return (
    <Shell title="Barème" subtitle="Cohérence des pondérations">
      <div className="page-head">
        <div className="page-head__text"><h1>Éditeur de barème</h1></div>
      </div>
      <section className="card card--pad u-col u-gap-4">
        <div className="u-flex u-wrap u-gap-2">
          {Object.entries(PRESETS).map(([name, values]) => (
            <button key={name} className="btn btn--sm btn--outline" type="button" onClick={() => setWeights(values)}>{name}</button>
          ))}
          <button className="btn btn--sm btn--outline" type="button" onClick={suggest} disabled={suggesting}>
            {suggesting ? 'Proposition…' : 'Proposer un barème'}
          </button>
        </div>
        {rationale ? <p className="t-sm t-muted">{rationale} La suggestion n’est enregistrée que si vous cliquez sur Enregistrer le barème.</p> : null}
        {AXES.map(([key, label], index) => (
          <label className="wrow" key={key}>
            <span className="wrow__label">{label}</span>
            <input className="range" type="range" min="0" max="100" value={weights[index]} onChange={(e) => {
              const next = [...weights]
              next[index] = Number(e.target.value)
              setWeights(next)
            }} />
            <span className="wrow__val">{weights[index]} %</span>
          </label>
        ))}
        <div className="wbar" aria-hidden="true">
          {weights.map((value, index) => (
            <span key={AXES[index][0]} style={{ width: `${value}%`, background: COLORS[index] }} />
          ))}
        </div>
        <p className={total === 100 ? 't-success' : 't-danger'}><b>{total} %</b> {total === 100 ? 'Barème cohérent' : total > 100 ? 'Somme supérieure à 100 %' : 'Barème incomplet'}</p>
        <button className="btn btn--primary" type="button" onClick={save}>Enregistrer le barème</button>
      </section>
    </Shell>
  )
}

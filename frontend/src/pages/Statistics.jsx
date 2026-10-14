import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Shell } from '../components/Shell.jsx'

export default function Statistics() {
  const [data, setData] = useState({ series: [], attempts: [] })
  useEffect(() => { api('/stats/').then(setData).catch(() => {}) }, [])
  const max = Math.max(100, ...data.series.map((row) => row.average))
  return (
    <Shell title="Statistiques" subtitle="Scores par spécialité">
      <h1>Mes statistiques</h1>
      <section className="card card--pad u-mt-4 u-col u-gap-3">
        {data.series.map((row) => (
          <div key={row.specialty}>
            <div className="u-between"><span>{row.specialty}</span><b>{row.average} %</b></div>
            <span className="caserow__bar"><span style={{ width: `${(row.average / max) * 100}%` }} /></span>
          </div>
        ))}
        {!data.series.length ? <p className="t-muted">Les scores apparaîtront après vos premières soumissions.</p> : null}
      </section>
    </Shell>
  )
}

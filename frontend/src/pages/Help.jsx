import { useState } from 'react'
import { Shell } from '../components/Shell.jsx'

const FAQ = [
  ['Comment commencer un cas ?', 'Ouvrez la bibliothèque, choisissez un cas, puis entrez dans l’atelier. Les mots-clés, le résumé, la carte et le diagnostic sont enregistrés au fil de l’eau.'],
  ['Quand la note devient-elle finale ?', 'La soumission calcule une note automatique. Elle reste provisoire tant que le formateur ne publie pas la note finale.'],
  ['Comment le barème est-il appliqué ?', 'Quatre axes (mots-clés, résumé, carte, diagnostic) doivent totaliser 100 %. Le score automatique reprend ces poids.'],
]

export default function Help() {
  const [open, setOpen] = useState(0)
  return (
    <Shell title="Aide" subtitle="Tutoriel">
      <h1>Aide</h1>
      <div className="u-col u-gap-3 u-mt-4">
        {FAQ.map(([question, answer], index) => (
          <article className={`card card--pad faq${open === index ? ' is-open' : ''}`} key={question}>
            <button className="faq__q" type="button" onClick={() => setOpen(open === index ? -1 : index)}>{question}</button>
            {open === index ? <p className="t-sm u-mt-3">{answer}</p> : null}
          </article>
        ))}
      </div>
    </Shell>
  )
}

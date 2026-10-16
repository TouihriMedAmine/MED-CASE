import { useEffect, useMemo, useRef, useState } from 'react'
import { Icon } from './Icon.jsx'

const KINDS = [
  ['cause', 'Cause', '#F6C77A'],
  ['mech', 'Mécanisme', '#CDB4FA'],
  ['sign', 'Signe', '#A9C7F7'],
  ['cons', 'Conséquence', '#F6A9A9'],
]
const KIND_IDS = new Set(KINDS.map(([id]) => id))

function fold(value) {
  return String(value || '')
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .trim()
}

function coord(value, fallback, min, max) {
  const number = Number(value)
  if (!Number.isFinite(number)) return fallback
  return Math.min(max, Math.max(min, number))
}

function ring(index, count) {
  const total = Math.max(count, 1)
  const angle = (index / total) * Math.PI * 2 - Math.PI / 2
  const radius = total > 6 ? 34 : 30
  return {
    x: coord(50 + Math.cos(angle) * radius, 50, 14, 86),
    y: coord(50 + Math.sin(angle) * radius * 0.78, 50, 16, 84),
  }
}

function place(list) {
  const source = Array.isArray(list) ? list : []
  return source.map((entry, index) => {
    const spot = ring(index, source.length)
    if (entry && typeof entry === 'object') {
      const kind = KIND_IDS.has(entry.kind) ? entry.kind : 'sign'
      return {
        label: String(entry.label || '').trim(),
        kind,
        x: coord(entry.x, spot.x, 10, 90),
        y: coord(entry.y, spot.y, 12, 88),
      }
    }
    return { label: String(entry || '').trim(), kind: 'sign', x: spot.x, y: spot.y }
  }).filter((node) => node.label)
}

function serialize(list) {
  return list.map((node) => ({
    label: node.label,
    kind: node.kind,
    x: Math.round(node.x * 10) / 10,
    y: Math.round(node.y * 10) / 10,
  }))
}

export function nodeDragStart(event, label) {
  event.dataTransfer.setData('text/plain', label)
  event.dataTransfer.effectAllowed = 'copy'
}

export function ConceptMap({ nodes: value, locked, title, sources = [], onChange }) {
  const mapRef = useRef(null)
  const dragRef = useRef(null)
  const nodesRef = useRef([])
  const onChangeRef = useRef(onChange)
  onChangeRef.current = onChange
  const [nodes, setNodes] = useState(() => place(value))
  const [kind, setKind] = useState('sign')
  const [draft, setDraft] = useState('')
  const [over, setOver] = useState(false)
  const [dragging, setDragging] = useState(null)
  const incoming = useMemo(() => place(value), [value])

  useEffect(() => {
    if (dragRef.current) return
    nodesRef.current = incoming
    setNodes(incoming)
  }, [incoming])

  nodesRef.current = nodes

  function commit(list) {
    nodesRef.current = list
    setNodes(list)
    onChange(serialize(list))
  }

  function add(label, at) {
    const text = String(label || '').trim()
    if (!text || nodesRef.current.some((node) => fold(node.label) === fold(text))) return
    const spot = at || ring(nodesRef.current.length, nodesRef.current.length + 1)
    commit([...nodesRef.current, { label: text, kind, x: spot.x, y: spot.y }])
    setDraft('')
  }

  function point(event) {
    const rect = mapRef.current.getBoundingClientRect()
    return {
      x: coord(((event.clientX - rect.left) / rect.width) * 100, 50, 10, 90),
      y: coord(((event.clientY - rect.top) / rect.height) * 100, 50, 12, 88),
    }
  }

  function onPointerDown(event, index) {
    if (locked || event.button !== 0) return
    event.currentTarget.setPointerCapture?.(event.pointerId)
    const node = nodesRef.current[index]
    dragRef.current = { index, originX: node.x, originY: node.y, moved: false }
    setDragging(index)
  }

  useEffect(() => {
    function move(event) {
      const drag = dragRef.current
      if (!drag || !mapRef.current) return
      const nextPoint = point(event)
      if (Math.abs(nextPoint.x - drag.originX) > 0.4 || Math.abs(nextPoint.y - drag.originY) > 0.4) {
        drag.moved = true
      }
      const next = nodesRef.current.map((node, i) => (i === drag.index ? { ...node, ...nextPoint } : node))
      nodesRef.current = next
      setNodes(next)
    }
    function end() {
      const drag = dragRef.current
      if (!drag) return
      dragRef.current = null
      setDragging(null)
      if (drag.moved) onChangeRef.current(serialize(nodesRef.current))
    }
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', end)
    window.addEventListener('pointercancel', end)
    return () => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerup', end)
      window.removeEventListener('pointercancel', end)
    }
  }, [])

  function onDrop(event) {
    event.preventDefault()
    setOver(false)
    if (locked || !mapRef.current) return
    const raw = event.dataTransfer.getData('text/plain')
    let label = raw
    try {
      const parsed = JSON.parse(raw)
      if (parsed && typeof parsed.label === 'string') label = parsed.label
    } catch {
      label = raw
    }
    add(label, point(event))
  }

  const used = new Set(nodes.map((node) => fold(node.label)))
  const tray = []
  const seen = new Set()
  sources.forEach((label) => {
    const text = String(label || '').trim()
    const key = fold(text)
    if (!text || !key || used.has(key) || seen.has(key)) return
    seen.add(key)
    tray.push(text)
  })
  const root = title && title.length > 32 ? `${title.slice(0, 31)}…` : (title || 'Cas')

  return (
    <div className="u-col u-gap-3">
      <div className="map__legend">
        {KINDS.map(([id, label, color]) => (
          <button
            className={`map__kind${kind === id ? ' is-on' : ''}`}
            type="button"
            key={id}
            disabled={locked}
            onClick={() => setKind(id)}
          >
            <i style={{ background: color }} />
            {label}
          </button>
        ))}
      </div>
      {!locked ? (
        <div className="u-flex u-gap-2">
          <input
            className="input"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault()
                add(draft)
              }
            }}
            placeholder="Nouvelle notion…"
          />
          <button className="btn btn--outline" type="button" onClick={() => add(draft)}>Poser</button>
        </div>
      ) : null}
      {!locked && tray.length ? (
        <div className="u-flex u-wrap u-gap-2">
          {tray.map((label) => (
            <button
              className="chip chip--plain"
              type="button"
              key={label}
              draggable
              onDragStart={(event) => nodeDragStart(event, label)}
            >
              {label}
            </button>
          ))}
        </div>
      ) : null}
      <div
        className={`canvas${over ? ' is-hot' : ''}`}
        onDragOver={(event) => {
          if (locked) return
          event.preventDefault()
          event.dataTransfer.dropEffect = 'copy'
          setOver(true)
        }}
        onDragLeave={(event) => {
          if (event.currentTarget.contains(event.relatedTarget)) return
          setOver(false)
        }}
        onDrop={onDrop}
      >
        <div className="map" ref={mapRef}>
          <svg className="map__lines" aria-hidden="true">
            {nodes.map((node) => (
              <line key={`${node.label}-line`} x1="50%" y1="50%" x2={`${node.x}%`} y2={`${node.y}%`} stroke="#C5D0DC" strokeWidth="1.5" />
            ))}
          </svg>
          <div className="map__node map__node--root" style={{ left: '50%', top: '50%' }}>{root}</div>
          {nodes.map((node, index) => (
            <div
              className={`map__node map__node--${node.kind}${dragging === index ? ' is-drag' : ''}`}
              key={`${node.label}-${index}`}
              style={{ left: `${node.x}%`, top: `${node.y}%` }}
              tabIndex={locked ? -1 : 0}
              aria-label={node.label}
              onPointerDown={(event) => onPointerDown(event, index)}
            >
              {node.label}
              {!locked ? (
                <button
                  className="map__x"
                  type="button"
                  aria-label={`Retirer ${node.label}`}
                  onPointerDown={(event) => event.stopPropagation()}
                  onClick={() => commit(nodesRef.current.filter((_, i) => i !== index))}
                >
                  <Icon name="x" />
                </button>
              ) : null}
            </div>
          ))}
        </div>
      </div>
      <p className="t-xs t-soft">Choisissez un type, glissez une notion sur la carte, puis déplacez-la.</p>
    </div>
  )
}

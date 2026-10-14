export function Icon({ name, className = '' }) {
  return (
    <svg className={`ico ${className}`.trim()} aria-hidden="true">
      <use href={`#i-${name}`} />
    </svg>
  )
}

export function BrandMark() {
  return (
    <span className="brandmark">
      <svg viewBox="0 0 48 48" fill="none" aria-hidden="true">
        <path d="M24 42.5S5.5 31.2 5.5 18.9C5.5 12.3 10.6 7.5 16.8 7.5c3.5 0 6.4 1.6 7.2 3.9.8-2.3 3.7-3.9 7.2-3.9 6.2 0 11.3 4.8 11.3 11.4C42.5 31.2 24 42.5 24 42.5Z" stroke="currentColor" strokeWidth="2.6" strokeLinejoin="round" />
        <path d="M24 18v13M17.5 24.5h13" stroke="currentColor" strokeWidth="3.4" strokeLinecap="round" />
      </svg>
    </span>
  )
}

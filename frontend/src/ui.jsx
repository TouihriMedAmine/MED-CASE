import { createContext, useCallback, useContext, useState } from 'react'
import { Icon } from './components/Icon.jsx'

const UiContext = createContext(null)

export function UiProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const toast = useCallback((title, level = 'info', text) => {
    const id = `${Date.now()}-${Math.random()}`
    setToasts((items) => [...items, { id, title, level, text }])
    setTimeout(() => {
      setToasts((items) => items.filter((item) => item.id !== id))
    }, 3400)
  }, [])

  return (
    <UiContext.Provider value={{ toast }}>
      {children}
      <div className="toast-host" aria-live="polite">
        {toasts.map((item) => (
          <div className={`toast toast--${item.level}`} key={item.id}>
            <Icon name={item.level === 'danger' ? 'alert-circle' : item.level === 'success' ? 'check-circle' : 'info'} />
            <div>
              <div className="toast__title">{item.title}</div>
              {item.text ? <div className="toast__text">{item.text}</div> : null}
            </div>
          </div>
        ))}
      </div>
    </UiContext.Provider>
  )
}

export function useUi() {
  return useContext(UiContext)
}

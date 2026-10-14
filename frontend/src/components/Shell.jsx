import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { homeFor, isStaff, useAuth } from '../auth.jsx'
import { BrandMark, Icon } from './Icon.jsx'

function Item({ to, icon, children, count, countClass = '' }) {
  return (
    <NavLink end to={to} className={({ isActive }) => `navlink${isActive ? ' is-active' : ''}`}>
      {icon ? <Icon name={icon} /> : null}
      {children}
      {count != null ? <span className={`count ${countClass}`.trim()}>{count}</span> : null}
    </NavLink>
  )
}

export function Shell({ title, subtitle, children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const staff = isStaff(user)
  const location = useLocation()
  const etat = new URLSearchParams(location.search).get('etat') || ''
  const onCases = location.pathname === '/cases'
  const [open, setOpen] = useState(false)
  const [menu, setMenu] = useState(false)
  const [casesOpen, setCasesOpen] = useState(true)
  const [dash, setDash] = useState(null)

  useEffect(() => {
    document.body.classList.toggle('sidebar-open', open)
    return () => document.body.classList.remove('sidebar-open')
  }, [open])

  useEffect(() => {
    api('/dashboard/').then(setDash).catch(() => {})
  }, [user?.id])

  function signOut() {
    logout()
    navigate('/login')
  }

  return (
    <div className="app">
      <div className="sidebar-backdrop" onClick={() => setOpen(false)} />
      <aside className="sidebar" id="sidebar">
        <NavLink className="sidebar__brand" to={homeFor(user)}>
          <BrandMark />
          <span>
            <span className="brandname"><b>MED</b> CASE</span>
            <span className="brandsub">Étude de cas patients</span>
          </span>
        </NavLink>

        <nav className="sidebar__nav" aria-label="Navigation principale">
          {staff ? (
            <div className="navgroup">
              <Item to="/users" icon="users">Administration</Item>
              <Item to="/cases" icon="layers">Cas cliniques</Item>
              <Item to="/cases/new" icon="plus">Nouveau cas</Item>
              <Item to="/reviews" icon="clipboard-check">Corrections</Item>
              <Item to="/messages" icon="mail" count={dash?.unread_messages || null} countClass="count--warn">Messages</Item>
              <Item to="/resources" icon="book-open">Ressources</Item>
              <Item to="/settings" icon="settings">Paramètres</Item>
            </div>
          ) : (
            <>
              <div className="navgroup">
                <Item to="/dashboard" icon="grid">Tableau de bord</Item>
              </div>
              <div className={`navgroup${casesOpen ? '' : ' is-collapsed'}`}>
                <button className="navgroup__label" type="button" aria-expanded={casesOpen} onClick={() => setCasesOpen((v) => !v)}>
                  Mes cas
                  <Icon name="chevron-down" className="ico--sm" />
                </button>
                <div className="navgroup__body">
                  <Link className={`navlink navlink--sub${onCases && etat === 'non-traites' ? ' is-active' : ''}`} to="/cases?etat=non-traites">
                    <span className="dot dot--success" /> Non traités
                  </Link>
                  <Link className={`navlink navlink--sub${onCases && etat === 'encours' ? ' is-active' : ''}`} to="/cases?etat=encours">
                    <span className="dot dot--warning" /> En cours
                    {dash?.ongoing ? <span className="count count--warn">{dash.ongoing}</span> : null}
                  </Link>
                  <Link className={`navlink navlink--sub${onCases && etat === 'traites' ? ' is-active' : ''}`} to="/cases?etat=traites">
                    <span className="dot dot--info" /> Traités
                    {dash?.done ? <span className="count count--info">{dash.done}</span> : null}
                  </Link>
                  <Item to="/cases" icon="layers">Tous les cas</Item>
                </div>
              </div>
              <div className="navgroup">
                <Item to="/statistics" icon="activity">Mes statistiques</Item>
                <Item to="/badges" icon="award">Mes badges</Item>
                <Item to="/history" icon="history">Historique</Item>
                <Item to="/messages" icon="mail" count={dash?.unread_messages || null} countClass="count--warn">Messages</Item>
                <Item to="/resources" icon="book-open">Ressources</Item>
                <Item to="/settings" icon="settings">Paramètres</Item>
                <Item to="/help" icon="help">Aide / Tutoriel</Item>
              </div>
            </>
          )}
        </nav>

        <div className="sidebar__foot">
          {!staff ? (
            <div className="tipcard">
              <div className="tipcard__title">
                <Icon name="lightbulb" className="ico--sm" />
                Conseil du jour
              </div>
              <p>Analysez chaque donnée avec rigueur, votre raisonnement clinique fait la différence.</p>
            </div>
          ) : null}
          <button className="navlink navlink--danger" type="button" onClick={signOut}>
            <Icon name="logout" />
            Déconnexion
          </button>
        </div>
      </aside>

      <div className="app__main">
        <header className="topbar">
          <div className="topbar__lead">
            <button className="iconbtn" type="button" aria-label="Ouvrir le menu" onClick={() => setOpen((v) => !v)}>
              <Icon name="menu" />
            </button>
            <div className="topbar__titles">
              <div className="topbar__title">{title || `Bonjour, ${user?.first_name || user?.name}`}</div>
              <div className="topbar__sub">{subtitle || user?.year_label || user?.role_label}</div>
            </div>
          </div>
          <div className="topbar__actions">
            {!staff && dash ? (
              <div className="scorepill">
                <span className="scorepill__label">Ma progression<br /><b className="scorepill__value">{dash.average || 0} %</b></span>
                <span className="ring ring--sm" style={{ '--pct': dash.average || 0, '--ring-c': 'var(--brand-500)' }}>
                  <span className="ring__val">{Math.round(dash.average || 0)}<small>%</small></span>
                </span>
              </div>
            ) : null}
            <NavLink className="topbar__icon" to="/notifications" aria-label="Notifications">
              <Icon name="bell" />
              {dash?.unread_notifications ? <span className="nub">{dash.unread_notifications}</span> : null}
            </NavLink>
            <div className="usermenu">
              <button className="usermenu__btn" type="button" aria-expanded={menu} onClick={() => setMenu((v) => !v)}>
                <span className="avatar avatar--sm avatar--violet">{user?.initials}</span>
                <span>
                  <span className="usermenu__name">{user?.name}</span>
                  <span className="usermenu__role">{user?.role_label}</span>
                </span>
                <Icon name="chevron-down" className="ico--sm t-soft" />
              </button>
              <div className={`menu${menu ? ' is-open' : ''}`} role="menu">
                <NavLink className="menu__item" to="/profile" onClick={() => setMenu(false)}><Icon name="user" className="ico--sm" /> Mon profil</NavLink>
                <NavLink className="menu__item" to="/settings" onClick={() => setMenu(false)}><Icon name="settings" className="ico--sm" /> Paramètres</NavLink>
                <NavLink className="menu__item" to="/notifications" onClick={() => setMenu(false)}><Icon name="bell" className="ico--sm" /> Notifications</NavLink>
                <div className="menu__sep" />
                <button className="menu__item menu__item--danger" type="button" onClick={signOut}>
                  <Icon name="logout" className="ico--sm" /> Déconnexion
                </button>
              </div>
            </div>
          </div>
        </header>
        <main className="page">
          <div className="page__inner">{children}</div>
        </main>
      </div>
    </div>
  )
}

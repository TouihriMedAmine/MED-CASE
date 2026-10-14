import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { homeFor, useAuth } from './auth.jsx'
import Badges from './pages/Badges.jsx'
import CaseDetail from './pages/CaseDetail.jsx'
import CaseNew from './pages/CaseNew.jsx'
import Cases from './pages/Cases.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Help from './pages/Help.jsx'
import History from './pages/History.jsx'
import Login from './pages/Login.jsx'
import Messages from './pages/Messages.jsx'
import Notifications from './pages/Notifications.jsx'
import Profile from './pages/Profile.jsx'
import Register from './pages/Register.jsx'
import Report from './pages/Report.jsx'
import Resources from './pages/Resources.jsx'
import Review from './pages/Review.jsx'
import Scoring from './pages/Scoring.jsx'
import Settings from './pages/Settings.jsx'
import Statistics from './pages/Statistics.jsx'
import Users from './pages/Users.jsx'
import Workspace from './pages/Workspace.jsx'

function Guard({ children }) {
  const { user, ready } = useAuth()
  const location = useLocation()
  if (!ready) return null
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return children
}

function Guest({ children }) {
  const { user, ready } = useAuth()
  if (!ready) return null
  if (user) return <Navigate to={homeFor(user)} replace />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Guest><Login /></Guest>} />
      <Route path="/register" element={<Guest><Register /></Guest>} />
      <Route path="/dashboard" element={<Guard><Dashboard /></Guard>} />
      <Route path="/cases" element={<Guard><Cases /></Guard>} />
      <Route path="/cases/new" element={<Guard><CaseNew /></Guard>} />
      <Route path="/cases/:slug" element={<Guard><CaseDetail /></Guard>} />
      <Route path="/cases/:slug/workspace" element={<Guard><Workspace /></Guard>} />
      <Route path="/cases/:slug/scoring" element={<Guard><Scoring /></Guard>} />
      <Route path="/cases/:slug/report" element={<Guard><Report /></Guard>} />
      <Route path="/reviews" element={<Guard><Review /></Guard>} />
      <Route path="/users" element={<Guard><Users /></Guard>} />
      <Route path="/statistics" element={<Guard><Statistics /></Guard>} />
      <Route path="/badges" element={<Guard><Badges /></Guard>} />
      <Route path="/history" element={<Guard><History /></Guard>} />
      <Route path="/messages" element={<Guard><Messages /></Guard>} />
      <Route path="/resources" element={<Guard><Resources /></Guard>} />
      <Route path="/profile" element={<Guard><Profile /></Guard>} />
      <Route path="/settings" element={<Guard><Settings /></Guard>} />
      <Route path="/notifications" element={<Guard><Notifications /></Guard>} />
      <Route path="/help" element={<Guard><Help /></Guard>} />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  )
}

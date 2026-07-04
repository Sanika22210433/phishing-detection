/**
 * App.jsx
 * Root component — sets up auth context and all routes.
 */

import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth }   from './hooks/useAuth'

import LoginPage       from './pages/LoginPage'
import RegisterPage    from './pages/RegisterPage'
import DashboardPage   from './pages/DashboardPage'
import HistoryPage     from './pages/HistoryPage'
import AdminPage       from './pages/AdminPage'
import Layout          from './components/shared/Layout'

// ── Guard components ──────────────────────────────────────────────────────
function PrivateRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <FullScreenSpinner />
  return user ? children : <Navigate to="/login" replace />
}

function AdminRoute({ children }) {
  const { user, loading, isAdmin } = useAuth()
  if (loading) return <FullScreenSpinner />
  if (!user)    return <Navigate to="/login"     replace />
  if (!isAdmin) return <Navigate to="/dashboard" replace />
  return children
}

function GuestRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <FullScreenSpinner />
  return !user ? children : <Navigate to="/dashboard" replace />
}

function FullScreenSpinner() {
  return (
    <div className="flex items-center justify-center min-h-screen bg-navy-950">
      <div className="w-10 h-10 rounded-full border-2 border-navy-700 border-t-cyan-500 animate-spin" />
    </div>
  )
}

// ── App ───────────────────────────────────────────────────────────────────
export default function App() {
  return (
    <AuthProvider>
      <Routes>
        {/* Public */}
        <Route path="/login"    element={<GuestRoute><LoginPage /></GuestRoute>} />
        <Route path="/register" element={<GuestRoute><RegisterPage /></GuestRoute>} />

        {/* Protected */}
        <Route element={<PrivateRoute><Layout /></PrivateRoute>}>
          <Route index                element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard"     element={<DashboardPage />} />
          <Route path="history"       element={<HistoryPage />} />
          <Route path="admin"         element={<AdminRoute><AdminPage /></AdminRoute>} />
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </AuthProvider>
  )
}

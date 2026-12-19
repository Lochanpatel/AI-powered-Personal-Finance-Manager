import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import AppShell from './components/AppShell'
import LandingPage from './pages/LandingPage'
import AuthPage from './pages/AuthPage'
import DashboardPage from './pages/DashboardPage'
import TransactionsPage from './pages/TransactionsPage'
import BudgetsPage from './pages/BudgetsPage'
import GoalsPage from './pages/GoalsPage'
import AssistantPage from './pages/AssistantPage'
import AnalyticsPage from './pages/AnalyticsPage'

function Protected() {
  const { user } = useAuth()
  return user ? <AppShell /> : <Navigate to="/login" replace />
}

export default function App() {
  const { user } = useAuth()
  return <Routes>
    <Route path="/" element={user ? <Navigate to="/app" replace /> : <LandingPage />} />
    <Route path="/login" element={user ? <Navigate to="/app" replace /> : <AuthPage mode="login" />} />
    <Route path="/register" element={user ? <Navigate to="/app" replace /> : <AuthPage mode="register" />} />
    <Route path="/app" element={<Protected />}>
      <Route index element={<DashboardPage />} />
      <Route path="transactions" element={<TransactionsPage />} />
      <Route path="budgets" element={<BudgetsPage />} />
      <Route path="goals" element={<GoalsPage />} />
      <Route path="assistant" element={<AssistantPage />} />
      <Route path="analytics" element={<AnalyticsPage />} />
      <Route path="*" element={<Navigate to="/app" replace />} />
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
}

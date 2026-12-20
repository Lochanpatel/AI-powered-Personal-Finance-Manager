import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { Activity, ArrowLeftRight, Bot, ChevronDown, CircleHelp, LayoutDashboard, LogOut, Menu, Moon, PiggyBank, Sparkles, Sun, WalletCards, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

const navigation = [
  { label: 'Overview', to: '/app', icon: LayoutDashboard, end: true },
  { label: 'Transactions', to: '/app/transactions', icon: ArrowLeftRight },
  { label: 'Budgets', to: '/app/budgets', icon: WalletCards },
  { label: 'Savings goals', to: '/app/goals', icon: PiggyBank },
  { label: 'Analytics', to: '/app/analytics', icon: Activity },
  { label: 'AI money coach', to: '/app/assistant', icon: Bot },
]
const titleByPath: Record<string, string> = { '/app': 'Overview', '/app/transactions': 'Transactions', '/app/budgets': 'Budgets', '/app/goals': 'Savings goals', '/app/analytics': 'Analytics', '/app/assistant': 'AI money coach' }

export default function AppShell() {
  const [open, setOpen] = useState(false)
  const [darkMode, setDarkMode] = useState(() => localStorage.getItem('financeai.theme') === 'dark')
  const { user, signOut } = useAuth()
  const location = useLocation()
  const title = titleByPath[location.pathname] ?? 'FinanceAI'
  useEffect(() => {
    document.documentElement.classList.toggle('dark-mode', darkMode)
    localStorage.setItem('financeai.theme', darkMode ? 'dark' : 'light')
  }, [darkMode])
  return <div className="app-frame">
    {open && <button className="drawer-scrim" aria-label="Close navigation" onClick={() => setOpen(false)} />}
    <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <NavLink to="/app" className="brand" onClick={() => setOpen(false)}><span className="brand-mark"><Sparkles size={18} /></span><span>finance<span className="brand-ai">ai</span></span></NavLink>
      <div className="workspace-switch"><span className="workspace-avatar">{user?.email.slice(0, 1).toUpperCase()}</span><span className="workspace-copy"><b>Personal space</b><small>Free plan</small></span><ChevronDown size={15} /></div>
      <span className="nav-caption">WORKSPACE</span>
      <nav className="primary-nav" aria-label="Main navigation">{navigation.map(({ label, to, icon: Icon, end }) => <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)} className={({ isActive }) => `nav-link ${isActive ? 'nav-active' : ''}`}><Icon size={18} strokeWidth={1.8} /><span>{label}</span>{label === 'AI money coach' && <span className="nav-new">AI</span>}</NavLink>)}</nav>
      <div className="sidebar-bottom"><div className="upgrade-card"><span className="upgrade-icon"><Sparkles size={16} /></span><b>Money clarity, every day.</b><p>Your financial story, made simple.</p><NavLink to="/app/assistant">Explore AI coach <span>↗</span></NavLink></div><NavLink to="/app/assistant" className="nav-link quiet-link"><CircleHelp size={17} /><span>Help & support</span></NavLink><button className="nav-link quiet-link" onClick={() => setDarkMode(value => !value)}>{darkMode ? <Sun size={17} /> : <Moon size={17} />}<span>{darkMode ? 'Light appearance' : 'Dark appearance'}</span></button><button className="profile-row" onClick={() => void signOut()} title="Sign out"><span className="profile-avatar">{user?.email.slice(0, 1).toUpperCase()}</span><span className="profile-copy"><b>{user?.email.split('@')[0]}</b><small>{user?.email}</small></span><LogOut size={16} /></button></div>
    </aside>
    <div className="main-column"><header className="topbar"><button className="icon-button mobile-menu" onClick={() => setOpen(!open)} aria-label={open ? 'Close menu' : 'Open menu'}>{open ? <X size={20} /> : <Menu size={20} />}</button><div className="breadcrumbs"><span>FinanceAI</span><span className="crumb-slash">/</span><b>{title}</b></div><div className="topbar-right"><span className="secure-label"><span className="secure-dot" />Your data is private</span><button className="profile-mini" title="Sign out" onClick={() => void signOut()}>{user?.email.slice(0, 1).toUpperCase()}</button></div></header><main className="page-content"><Outlet /></main><footer className="app-footer"><span>FinanceAI · Built for a better relationship with money.</span><span>Educational insights only · Not financial advice</span></footer></div>
  </div>
}

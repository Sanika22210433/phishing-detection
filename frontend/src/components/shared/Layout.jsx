/**
 * components/shared/Layout.jsx
 * Persistent sidebar + topbar wrapper for authenticated pages.
 */

import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'
import {
  ShieldCheck, LayoutDashboard, History,
  Settings, LogOut, Users, AlertTriangle,
  Menu, X,
} from 'lucide-react'
import { useState } from 'react'
import toast from 'react-hot-toast'
import clsx from 'clsx'

const navItems = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/history',   icon: History,         label: 'Scan History' },
]

const adminItems = [
  { to: '/admin', icon: Users, label: 'Admin Panel' },
]

export default function Layout() {
  const { user, logout, isAdmin } = useAuth()
  const navigate                  = useNavigate()
  const [sidebarOpen, setSidebar] = useState(false)

  const handleLogout = () => {
    logout()
    toast.success('Logged out')
    navigate('/login')
  }

  const Sidebar = ({ mobile = false }) => (
    <aside className={clsx(
      'flex flex-col bg-navy-900/80 backdrop-blur-md border-r border-navy-700/50',
      mobile ? 'w-64 h-full' : 'w-64 min-h-screen hidden lg:flex',
    )}>
      {/* Logo */}
      <div className="flex items-center gap-3 px-6 py-5 border-b border-navy-700/40">
        <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-cyan-500 to-cyan-600
                        flex items-center justify-center shadow-lg shadow-cyan-500/20">
          <ShieldCheck className="w-5 h-5 text-navy-950" />
        </div>
        <span className="font-bold text-lg tracking-tight text-white">PhishGuard</span>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink key={to} to={to} onClick={() => setSidebar(false)}
            className={({ isActive }) => clsx(
              'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150',
              isActive
                ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20'
                : 'text-slate-400 hover:text-slate-200 hover:bg-navy-700/50',
            )}>
            <Icon className="w-4 h-4" />
            {label}
          </NavLink>
        ))}

        {isAdmin && (
          <>
            <div className="pt-3 pb-1 px-3">
              <span className="text-xs font-semibold text-slate-600 uppercase tracking-widest">Admin</span>
            </div>
            {adminItems.map(({ to, icon: Icon, label }) => (
              <NavLink key={to} to={to} onClick={() => setSidebar(false)}
                className={({ isActive }) => clsx(
                  'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150',
                  isActive
                    ? 'bg-coral-500/10 text-coral-400 border border-coral-500/20'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-navy-700/50',
                )}>
                <Icon className="w-4 h-4" />
                {label}
              </NavLink>
            ))}
          </>
        )}
      </nav>

      {/* User footer */}
      <div className="p-4 border-t border-navy-700/40 space-y-2">
        <div className="flex items-center gap-3 px-2 py-2 rounded-xl">
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-cyan-500 to-cyan-700
                          flex items-center justify-center text-navy-950 font-bold text-sm">
            {user?.email?.[0]?.toUpperCase()}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-xs font-medium text-slate-300 truncate">{user?.email}</p>
            <p className="text-[10px] text-slate-600 capitalize">{user?.role}</p>
          </div>
        </div>
        <button onClick={handleLogout}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-xl text-sm
                     text-slate-400 hover:text-coral-400 hover:bg-coral-500/10
                     transition-all duration-150">
          <LogOut className="w-4 h-4" /> Sign out
        </button>
      </div>
    </aside>
  )

  return (
    <div className="flex min-h-screen">
      {/* Desktop sidebar */}
      <Sidebar />

      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="absolute inset-0 bg-black/60" onClick={() => setSidebar(false)} />
          <div className="relative z-10">
            <Sidebar mobile />
          </div>
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Mobile topbar */}
        <header className="lg:hidden flex items-center gap-3 px-4 py-3
                           bg-navy-900/80 backdrop-blur-md border-b border-navy-700/50">
          <button onClick={() => setSidebar(true)}
            className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-navy-700/50">
            <Menu className="w-5 h-5" />
          </button>
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-cyan-500" />
            <span className="font-bold text-sm">PhishGuard</span>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 p-4 lg:p-8 overflow-auto animate-fade-in">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

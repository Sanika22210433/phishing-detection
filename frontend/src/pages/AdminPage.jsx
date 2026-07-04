/**
 * pages/AdminPage.jsx
 * Admin dashboard — global stats, charts, user management, alert review.
 */

import { useState, useEffect, useCallback } from 'react'
import { adminAPI }  from '../api/services'
import toast         from 'react-hot-toast'
import { format }    from 'date-fns'
import {
  Users, ShieldAlert, ShieldCheck, BarChart2, AlertTriangle,
  CheckCircle, XCircle, UserX, UserCheck, RefreshCw, Activity,
} from 'lucide-react'
import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend,
} from 'recharts'
import clsx from 'clsx'

const TABS = ['Overview', 'Users', 'Scans']
const COLORS = { safe: '#10b981', phishing: '#f43f5e' }
const PIE_COLORS = ['#22d3ee', '#f43f5e', '#a78bfa']

export default function AdminPage() {
  const [tab,          setTab]         = useState('Overview')
  const [stats,        setStats]       = useState(null)
  const [users,        setUsers]       = useState([])
  const [scans,        setScans]       = useState([])
  const [scansMeta,    setScansMeta]   = useState({ total: 0, total_pages: 1 })
  const [scansPage,    setScansPage]   = useState(1)
  const [loading,      setLoading]     = useState(false)

  const loadStats = useCallback(async () => {
    setLoading(true)
    try {
      const [statsRes, usersRes] = await Promise.all([adminAPI.stats(), adminAPI.allUsers()])
      setStats(statsRes.data)
      setUsers(usersRes.data.users)
    } catch {
      toast.error('Failed to load admin data')
    } finally {
      setLoading(false)
    }
  }, [])

  const loadScans = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await adminAPI.allScans({ page: scansPage, per_page: 20 })
      setScans(data.scans)
      setScansMeta({ total: data.total, total_pages: data.total_pages })
    } catch {
      toast.error('Failed to load scans')
    } finally {
      setLoading(false)
    }
  }, [scansPage])

  useEffect(() => { loadStats() }, [loadStats])
  useEffect(() => { if (tab === 'Scans') loadScans() }, [tab, loadScans])

  const toggleUser = async (id) => {
    try {
      const { data } = await adminAPI.toggleUser(id)
      toast.success(data.message)
      setUsers(u => u.map(x => x.id === id ? { ...x, is_active: data.is_active } : x))
    } catch {
      toast.error('Failed to update user')
    }
  }

  const updateAlert = async (alertId, status) => {
    try {
      await adminAPI.updateAlert(alertId, { alert_status: status })
      toast.success(`Alert marked as ${status}`)
      loadScans()
    } catch {
      toast.error('Failed to update alert')
    }
  }

  // Build chart data from stats
  const pieData = stats ? [
    { name: 'Safe',     value: stats.total_safe },
    { name: 'Phishing', value: stats.total_phishing },
  ] : []

  const typeData = stats ? Object.entries(stats.by_type || {}).map(([name, value]) => ({ name, value })) : []

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <BarChart2 className="w-6 h-6 text-coral-400" /> Admin Dashboard
          </h1>
          <p className="text-slate-400 text-sm mt-1">System-wide monitoring and user management</p>
        </div>
        <button onClick={loadStats} className="btn-ghost">
          <RefreshCw className={clsx('w-4 h-4', loading && 'animate-spin')} /> Refresh
        </button>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 glass p-1 w-fit rounded-xl">
        {TABS.map(t => (
          <button key={t} onClick={() => setTab(t)}
            className={clsx('px-5 py-2 rounded-lg text-sm font-medium transition-all duration-150',
              tab === t ? 'bg-navy-700 text-white shadow-sm' : 'text-slate-400 hover:text-white')}>
            {t}
          </button>
        ))}
      </div>

      {/* ── Overview ─────────────────────────────────────────────────────── */}
      {tab === 'Overview' && stats && (
        <div className="space-y-6 animate-fade-in">
          {/* Top stats */}
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
            {[
              { icon: Activity,    label: 'Total Scans',   value: stats.total_scans,    color: 'cyan'   },
              { icon: ShieldAlert, label: 'Phishing',      value: stats.total_phishing, color: 'coral'  },
              { icon: ShieldCheck, label: 'Safe',          value: stats.total_safe,     color: 'safe'   },
              { icon: Users,       label: 'Users',         value: stats.total_users,    color: 'purple' },
              { icon: AlertTriangle, label: 'Open Alerts', value: stats.open_alerts,    color: 'orange' },
            ].map(({ icon: Icon, label, value, color }) => {
              const cls = {
                cyan:   'text-cyan-400 bg-cyan-500/10',
                coral:  'text-coral-400 bg-coral-500/10',
                safe:   'text-safe bg-safe/10',
                purple: 'text-purple-400 bg-purple-500/10',
                orange: 'text-orange-400 bg-orange-500/10',
              }[color]
              return (
                <div key={label} className="stat-card">
                  <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${cls}`}>
                    <Icon className="w-4 h-4" />
                  </div>
                  <p className="text-2xl font-bold mt-2">{value}</p>
                  <p className="text-xs text-slate-500">{label}</p>
                </div>
              )
            })}
          </div>

          {/* Charts row */}
          <div className="grid lg:grid-cols-3 gap-4">
            {/* Daily trend */}
            <div className="glass p-5 lg:col-span-2">
              <h3 className="text-sm font-semibold mb-4 text-slate-300">Scans — Last 7 Days</h3>
              <ResponsiveContainer width="100%" height={180}>
                <AreaChart data={stats.daily_scans} margin={{ top:5, right:5, left:-20, bottom:0 }}>
                  <defs>
                    <linearGradient id="scanGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#22d3ee" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#22d3ee" stopOpacity={0}   />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#22304a" />
                  <XAxis dataKey="day" tick={{ fontSize:11, fill:'#64748b' }} tickFormatter={d => d.slice(5)} />
                  <YAxis tick={{ fontSize:11, fill:'#64748b' }} />
                  <Tooltip contentStyle={{ background:'#131920', border:'1px solid #22304a', borderRadius:'10px', fontSize:'12px' }}
                    labelStyle={{ color:'#94a3b8' }} itemStyle={{ color:'#22d3ee' }} />
                  <Area type="monotone" dataKey="count" stroke="#22d3ee" strokeWidth={2}
                    fill="url(#scanGrad)" dot={{ fill:'#22d3ee', strokeWidth:0, r:3 }} />
                </AreaChart>
              </ResponsiveContainer>
            </div>

            {/* Result breakdown pie */}
            <div className="glass p-5">
              <h3 className="text-sm font-semibold mb-4 text-slate-300">Result Distribution</h3>
              <ResponsiveContainer width="100%" height={180}>
                <PieChart>
                  <Pie data={pieData} cx="50%" cy="50%" innerRadius={50} outerRadius={75}
                    dataKey="value" paddingAngle={3}>
                    <Cell fill={COLORS.safe} />
                    <Cell fill={COLORS.phishing} />
                  </Pie>
                  <Tooltip contentStyle={{ background:'#131920', border:'1px solid #22304a', borderRadius:'10px', fontSize:'12px' }} />
                  <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize:'12px', color:'#94a3b8' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Input type bar */}
          {typeData.length > 0 && (
            <div className="glass p-5">
              <h3 className="text-sm font-semibold mb-4 text-slate-300">Scans by Input Type</h3>
              <ResponsiveContainer width="100%" height={140}>
                <BarChart data={typeData} margin={{ top:0, right:0, left:-30, bottom:0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#22304a" />
                  <XAxis dataKey="name" tick={{ fontSize:12, fill:'#64748b', textTransform:'capitalize' }} />
                  <YAxis tick={{ fontSize:11, fill:'#64748b' }} />
                  <Tooltip contentStyle={{ background:'#131920', border:'1px solid #22304a', borderRadius:'10px', fontSize:'12px' }} />
                  <Bar dataKey="value" radius={[6,6,0,0]}>
                    {typeData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      )}

      {/* ── Users ──────────────────────────────────────────────────────────── */}
      {tab === 'Users' && (
        <div className="glass overflow-hidden animate-fade-in">
          <div className="px-5 py-4 border-b border-navy-700/40">
            <h3 className="font-semibold">{users.length} Registered Users</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-navy-700/40">
                  {['#','Email','Name','Role','Scans','Status','Joined','Action'].map(h => (
                    <th key={h} className="text-left text-xs font-medium text-slate-500 uppercase tracking-wider px-4 py-3">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-700/30">
                {users.map(u => (
                  <tr key={u.id} className="hover:bg-navy-800/30 transition-colors">
                    <td className="px-4 py-3 text-xs text-slate-500 font-mono">#{u.id}</td>
                    <td className="px-4 py-3 text-slate-300 text-xs">{u.email}</td>
                    <td className="px-4 py-3 text-slate-400 text-xs">{u.full_name || '—'}</td>
                    <td className="px-4 py-3">
                      <span className={clsx('text-xs font-medium px-2 py-0.5 rounded-full',
                        u.role === 'admin' ? 'bg-coral-500/15 text-coral-400' : 'bg-navy-700 text-slate-400')}>
                        {u.role}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-400">{u.scan_count}</td>
                    <td className="px-4 py-3">
                      <span className={clsx('text-xs font-medium', u.is_active ? 'text-safe' : 'text-slate-500')}>
                        {u.is_active ? '● Active' : '○ Inactive'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {format(new Date(u.created_at), 'MMM d, yyyy')}
                    </td>
                    <td className="px-4 py-3">
                      <button onClick={() => toggleUser(u.id)}
                        className={clsx('flex items-center gap-1 text-xs px-2.5 py-1 rounded-lg transition-all',
                          u.is_active
                            ? 'text-coral-400 hover:bg-coral-500/10'
                            : 'text-safe hover:bg-safe/10')}>
                        {u.is_active ? <><UserX className="w-3 h-3" /> Deactivate</> : <><UserCheck className="w-3 h-3" /> Activate</>}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── Scans ─────────────────────────────────────────────────────────── */}
      {tab === 'Scans' && (
        <div className="glass overflow-hidden animate-fade-in">
          <div className="px-5 py-4 border-b border-navy-700/40">
            <h3 className="font-semibold">{scansMeta.total} Total Scans (System-wide)</h3>
          </div>
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <div className="w-8 h-8 border-2 border-navy-600 border-t-cyan-500 rounded-full animate-spin" />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-navy-700/40">
                    {['#','User','Type','Input','Result','Confidence','Alert','Date','Action'].map(h => (
                      <th key={h} className="text-left text-xs font-medium text-slate-500 uppercase tracking-wider px-4 py-3">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-navy-700/30">
                  {scans.map(scan => (
                    <tr key={scan.id} className="hover:bg-navy-800/30 transition-colors">
                      <td className="px-4 py-3 font-mono text-xs text-slate-500">#{scan.id}</td>
                      <td className="px-4 py-3 text-xs text-slate-400 font-mono">uid:{scan.user_id}</td>
                      <td className="px-4 py-3 text-xs text-slate-400 capitalize">{scan.input_type}</td>
                      <td className="px-4 py-3 max-w-[180px]">
                        <p className="font-mono text-xs text-slate-400 truncate">{scan.input_data}</p>
                      </td>
                      <td className="px-4 py-3">
                        {scan.result === 'phishing'
                          ? <span className="badge-phish">Phishing</span>
                          : <span className="badge-safe">Safe</span>}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs">{Math.round(scan.confidence * 100)}%</td>
                      <td className="px-4 py-3">
                        {scan.alert ? (
                          <span className={`badge-${scan.alert.severity}`}>{scan.alert.severity}</span>
                        ) : '—'}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">
                        {format(new Date(scan.timestamp), 'MMM d, HH:mm')}
                      </td>
                      <td className="px-4 py-3">
                        {scan.alert && scan.alert.alert_status === 'open' && (
                          <div className="flex gap-1">
                            <button onClick={() => updateAlert(scan.alert.id, 'reviewed')}
                              className="p-1 text-safe hover:bg-safe/10 rounded-lg transition-colors" title="Mark reviewed">
                              <CheckCircle className="w-3.5 h-3.5" />
                            </button>
                            <button onClick={() => updateAlert(scan.alert.id, 'dismissed')}
                              className="p-1 text-slate-500 hover:bg-navy-700 rounded-lg transition-colors" title="Dismiss">
                              <XCircle className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        )}
                        {scan.alert && scan.alert.alert_status !== 'open' && (
                          <span className="text-xs text-slate-600 capitalize">{scan.alert.alert_status}</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          {scansMeta.total_pages > 1 && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-navy-700/40">
              <p className="text-xs text-slate-500">Page {scansPage} of {scansMeta.total_pages}</p>
              <div className="flex gap-2">
                <button onClick={() => setScansPage(p => p - 1)} disabled={scansPage === 1} className="btn-ghost py-1.5 px-3 disabled:opacity-30">←</button>
                <button onClick={() => setScansPage(p => p + 1)} disabled={scansPage === scansMeta.total_pages} className="btn-ghost py-1.5 px-3 disabled:opacity-30">→</button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

/**
 * pages/DashboardPage.jsx
 * Main user dashboard: scan input + result display + quick stats.
 */

import { useState, useEffect } from 'react'
import { scanAPI }             from '../api/services'
import { useAuth }             from '../hooks/useAuth'
import toast                   from 'react-hot-toast'
import {
  ShieldCheck, ShieldAlert, Shield, Link2, Mail, MessageSquare,
  Search, AlertTriangle, TrendingUp, Clock, Zap,
} from 'lucide-react'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
} from 'recharts'

const INPUT_TYPES = [
  { value: 'url',     label: 'URL',     icon: Link2,          placeholder: 'https://example.com/suspicious-page' },
  { value: 'email',   label: 'Email',   icon: Mail,           placeholder: 'Paste email body text here…' },
  { value: 'message', label: 'Message', icon: MessageSquare,  placeholder: 'Paste suspicious message content…' },
]

export default function DashboardPage() {
  const { user }                   = useAuth()
  const [inputType, setInputType]  = useState('url')
  const [inputData, setInputData]  = useState('')
  const [result, setResult]        = useState(null)
  const [scanning, setScanning]    = useState(false)
  const [stats, setStats]          = useState(null)

  const activeType = INPUT_TYPES.find(t => t.value === inputType)

  useEffect(() => {
    scanAPI.myStats()
      .then(r => setStats(r.data))
      .catch(() => {})
  }, [result])   // refresh after each scan

  const handleScan = async (e) => {
    e.preventDefault()
    if (!inputData.trim()) { toast.error('Please enter something to scan'); return }
    setScanning(true)
    setResult(null)
    try {
      const { data } = await scanAPI.scan(inputData, inputType)
      setResult(data)
      if (data.result === 'phishing') {
        toast.error('⚠️ Phishing detected!', { duration: 5000 })
      } else {
        toast.success('✓ Input appears safe')
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Scan failed')
    } finally {
      setScanning(false)
    }
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-bold">
          Welcome back{user?.full_name ? `, ${user.full_name}` : ''}
        </h1>
        <p className="text-slate-400 text-sm mt-1">Scan URLs, emails, or messages for phishing threats</p>
      </div>

      {/* Stat strip */}
      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <StatCard icon={Shield}       label="Total Scans"     value={stats.total}    color="cyan" />
          <StatCard icon={ShieldAlert}  label="Phishing Found"  value={stats.phishing} color="coral" />
          <StatCard icon={ShieldCheck}  label="Safe"            value={stats.safe}     color="safe" />
          <StatCard icon={TrendingUp}   label="URLs Scanned"    value={stats.by_type?.url || 0} color="purple" />
        </div>
      )}

      {/* Scan form */}
      <div className="glass p-6 space-y-5">
        <div className="flex items-center gap-2">
          <Zap className="w-5 h-5 text-cyan-400" />
          <h2 className="font-semibold text-lg">Quick Scan</h2>
        </div>

        {/* Type selector */}
        <div className="flex gap-2">
          {INPUT_TYPES.map(({ value, label, icon: Icon }) => (
            <button key={value} onClick={() => { setInputType(value); setInputData(''); setResult(null) }}
              className={`flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium transition-all duration-150
                ${inputType === value
                  ? 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30'
                  : 'text-slate-400 border border-navy-600 hover:border-navy-500 hover:text-slate-200'
                }`}>
              <Icon className="w-3.5 h-3.5" /> {label}
            </button>
          ))}
        </div>

        {/* Input area */}
        <form onSubmit={handleScan} className="space-y-3">
          {inputType === 'url' ? (
            <input type="text" className="input-field" value={inputData}
              placeholder={activeType.placeholder}
              onChange={e => setInputData(e.target.value)} />
          ) : (
            <textarea rows={5} className="input-field resize-none" value={inputData}
              placeholder={activeType.placeholder}
              onChange={e => setInputData(e.target.value)} />
          )}

          <div className="flex items-center gap-3">
            <button type="submit" disabled={scanning} className="btn-primary">
              {scanning ? (
                <>
                  <span className="w-4 h-4 border-2 border-navy-900/40 border-t-navy-900 rounded-full animate-spin" />
                  Scanning…
                </>
              ) : (
                <><Search className="w-4 h-4" /> Scan now</>
              )}
            </button>
            {inputData && (
              <button type="button" onClick={() => { setInputData(''); setResult(null) }}
                className="btn-ghost">Clear</button>
            )}
          </div>
        </form>
      </div>

      {/* Result card */}
      {result && <ResultCard result={result} inputType={inputType} />}
    </div>
  )
}

// ── Sub-components ─────────────────────────────────────────────────────────

function StatCard({ icon: Icon, label, value, color }) {
  const colors = {
    cyan:   'text-cyan-400  bg-cyan-500/10',
    coral:  'text-coral-400 bg-coral-500/10',
    safe:   'text-safe      bg-safe/10',
    purple: 'text-purple-400 bg-purple-500/10',
  }
  return (
    <div className="stat-card">
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${colors[color]}`}>
        <Icon className="w-4 h-4" />
      </div>
      <p className="text-2xl font-bold mt-2">{value ?? '—'}</p>
      <p className="text-xs text-slate-500">{label}</p>
    </div>
  )
}

function ResultCard({ result, inputType }) {
  const isPhishing   = result.result === 'phishing'
  const pct          = Math.round(result.confidence * 100)
  const Icon         = isPhishing ? ShieldAlert : ShieldCheck

  return (
    <div className={`glass p-6 border animate-slide-up
      ${isPhishing ? 'border-coral-500/30 bg-coral-500/5' : 'border-safe/30 bg-safe/5'}`}>
      {/* Header */}
      <div className="flex items-center gap-3 mb-4">
        <div className={`w-12 h-12 rounded-2xl flex items-center justify-center
          ${isPhishing ? 'bg-coral-500/15 text-coral-400' : 'bg-safe/15 text-safe'}`}>
          <Icon className="w-6 h-6" />
        </div>
        <div>
          <h3 className={`text-xl font-bold ${isPhishing ? 'text-coral-400' : 'text-safe'}`}>
            {isPhishing ? 'Phishing Detected' : 'Safe'}
          </h3>
          <p className="text-sm text-slate-400">
            {isPhishing
              ? 'This content shows signs of phishing — do not interact with it.'
              : 'No phishing indicators detected in the provided input.'}
          </p>
        </div>
      </div>

      {/* Confidence bar */}
      <div className="mb-4">
        <div className="flex justify-between text-xs text-slate-400 mb-1.5">
          <span>Confidence</span>
          <span className="font-mono font-medium">{pct}%</span>
        </div>
        <div className="h-2.5 bg-navy-700 rounded-full overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-700
              ${isPhishing
                ? 'bg-gradient-to-r from-orange-500 to-coral-500'
                : 'bg-gradient-to-r from-cyan-500 to-safe'}`}
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>

      {/* Feature breakdown */}
      {result.features && Object.keys(result.features).length > 0 && (
        <details className="mt-2">
          <summary className="text-xs text-slate-400 cursor-pointer hover:text-slate-200 transition-colors select-none">
            View feature breakdown →
          </summary>
          <div className="mt-3 grid grid-cols-2 sm:grid-cols-3 gap-2">
            {Object.entries(result.features)
              .filter(([, v]) => v !== 0)
              .slice(0, 12)
              .map(([k, v]) => (
                <div key={k} className="bg-navy-800/60 rounded-lg px-3 py-2">
                  <p className="text-[10px] text-slate-500 font-mono">{k}</p>
                  <p className="text-sm font-semibold font-mono mt-0.5">
                    {typeof v === 'number' ? v.toFixed(v % 1 !== 0 ? 3 : 0) : String(v)}
                  </p>
                </div>
              ))}
          </div>
        </details>
      )}

      {/* Alert notice */}
      {isPhishing && result.alert && (
        <div className="mt-4 flex items-start gap-2 p-3 rounded-xl bg-coral-500/10 border border-coral-500/20">
          <AlertTriangle className="w-4 h-4 text-coral-400 flex-shrink-0 mt-0.5" />
          <p className="text-xs text-coral-300">
            An alert has been created with <span className="font-semibold capitalize">{result.alert.severity}</span> severity.
            Your admin has been notified.
          </p>
        </div>
      )}
    </div>
  )
}

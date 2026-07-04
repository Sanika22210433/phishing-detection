/**
 * pages/RegisterPage.jsx
 */

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { ShieldCheck, Mail, Lock, User, ArrowRight, Eye, EyeOff, Check } from 'lucide-react'
import toast from 'react-hot-toast'

const PW_RULES = [
  { label: 'At least 8 characters',         test: p => p.length >= 8 },
  { label: 'One uppercase letter (A–Z)',     test: p => /[A-Z]/.test(p) },
  { label: 'One digit (0–9)',                test: p => /\d/.test(p) },
  { label: 'One special character (!@#…)',   test: p => /[!@#$%^&*(),.?":{}|<>_\-]/.test(p) },
]

export default function RegisterPage() {
  const { register }          = useAuth()
  const navigate              = useNavigate()
  const [form, setForm]       = useState({ email:'', password:'', full_name:'' })
  const [showPw, setShowPw]   = useState(false)
  const [loading, setLoading] = useState(false)
  const [errors, setErrors]   = useState({})

  const validate = () => {
    const e = {}
    if (!form.email.trim()) e.email = 'Email is required'
    else if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(form.email)) e.email = 'Invalid email address'
    if (!PW_RULES.every(r => r.test(form.password))) e.password = 'Password does not meet requirements'
    setErrors(e)
    return Object.keys(e).length === 0
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!validate()) return
    setLoading(true)
    try {
      await register({ email: form.email.trim().toLowerCase(), password: form.password, full_name: form.full_name.trim() || undefined })
      toast.success('Account created! Please sign in.')
      navigate('/login')
    } catch (err) {
      const msg = err.response?.data?.error || 'Registration failed'
      toast.error(msg)
      if (msg.toLowerCase().includes('email')) setErrors({ email: msg })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-12">
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute -top-32 left-1/2 -translate-x-1/2 w-[600px] h-[600px]
                        bg-cyan-500/5 rounded-full blur-3xl" />
      </div>

      <div className="w-full max-w-md animate-slide-up">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl
                          bg-gradient-to-br from-cyan-500 to-cyan-700
                          shadow-xl shadow-cyan-500/25 mb-4">
            <ShieldCheck className="w-8 h-8 text-navy-950" />
          </div>
          <h1 className="text-3xl font-bold tracking-tight">PhishGuard</h1>
          <p className="mt-1 text-slate-400 text-sm">Create your free account</p>
        </div>

        <div className="glass p-8 space-y-5">
          <div>
            <h2 className="text-xl font-semibold">Create account</h2>
            <p className="text-sm text-slate-400 mt-0.5">Start detecting phishing threats today</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Full name */}
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-400 uppercase tracking-wider">Full name (optional)</label>
              <div className="relative">
                <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
                <input type="text" className="input-field pl-9" placeholder="John Doe"
                  value={form.full_name} onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))} />
              </div>
            </div>

            {/* Email */}
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-400 uppercase tracking-wider">Email address</label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
                <input type="email"
                  className={`input-field pl-9 ${errors.email ? 'border-coral-500' : ''}`}
                  placeholder="you@example.com"
                  value={form.email} onChange={e => setForm(f => ({ ...f, email: e.target.value }))} />
              </div>
              {errors.email && <p className="text-xs text-coral-400">{errors.email}</p>}
            </div>

            {/* Password */}
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-slate-400 uppercase tracking-wider">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
                <input type={showPw ? 'text' : 'password'}
                  className={`input-field pl-9 pr-10 ${errors.password ? 'border-coral-500' : ''}`}
                  placeholder="Create a strong password"
                  value={form.password} onChange={e => setForm(f => ({ ...f, password: e.target.value }))} />
                <button type="button" onClick={() => setShowPw(v => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300">
                  {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>

              {/* Strength checklist */}
              {form.password && (
                <ul className="mt-2 space-y-1">
                  {PW_RULES.map(r => (
                    <li key={r.label} className={`flex items-center gap-1.5 text-xs transition-colors
                      ${r.test(form.password) ? 'text-safe' : 'text-slate-500'}`}>
                      <Check className="w-3 h-3" /> {r.label}
                    </li>
                  ))}
                </ul>
              )}
              {errors.password && <p className="text-xs text-coral-400">{errors.password}</p>}
            </div>

            <button type="submit" disabled={loading} className="btn-primary w-full justify-center py-3 mt-2">
              {loading ? (
                <span className="flex items-center gap-2">
                  <span className="w-4 h-4 border-2 border-navy-900/40 border-t-navy-900 rounded-full animate-spin" />
                  Creating account…
                </span>
              ) : (
                <span className="flex items-center gap-2">Create account <ArrowRight className="w-4 h-4" /></span>
              )}
            </button>
          </form>

          <p className="text-sm text-center text-slate-400">
            Already have an account?{' '}
            <Link to="/login" className="text-cyan-400 hover:text-cyan-300 font-medium transition-colors">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  )
}

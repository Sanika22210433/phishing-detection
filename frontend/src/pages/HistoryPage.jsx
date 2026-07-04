/**
 * pages/HistoryPage.jsx
 * User's personal scan history with filtering, pagination, and delete.
 */

import { useState, useEffect, useCallback } from 'react'
import { scanAPI }    from '../api/services'
import toast          from 'react-hot-toast'
import { format }     from 'date-fns'
import {
  History, ShieldAlert, ShieldCheck, Link2, Mail, MessageSquare,
  Trash2, ChevronLeft, ChevronRight, Filter, RefreshCw,
} from 'lucide-react'
import clsx from 'clsx'

const TYPE_ICONS = { url: Link2, email: Mail, message: MessageSquare }

export default function HistoryPage() {
  const [scans,    setScans]    = useState([])
  const [meta,     setMeta]     = useState({ total: 0, total_pages: 1 })
  const [page,     setPage]     = useState(1)
  const [loading,  setLoading]  = useState(false)
  const [filters,  setFilters]  = useState({ result: '', type: '' })

  const fetchScans = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, per_page: 15, ...Object.fromEntries(Object.entries(filters).filter(([,v]) => v)) }
      const { data } = await scanAPI.history(params)
      setScans(data.scans)
      setMeta({ total: data.total, total_pages: data.total_pages })
    } catch {
      toast.error('Failed to load history')
    } finally {
      setLoading(false)
    }
  }, [page, filters])

  useEffect(() => { fetchScans() }, [fetchScans])

  const handleDelete = async (id) => {
    if (!confirm('Delete this scan record?')) return
    try {
      await scanAPI.deleteScan(id)
      toast.success('Scan deleted')
      fetchScans()
    } catch {
      toast.error('Delete failed')
    }
  }

  const handleFilter = (key, value) => {
    setFilters(f => ({ ...f, [key]: f[key] === value ? '' : value }))
    setPage(1)
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <History className="w-6 h-6 text-cyan-400" /> Scan History
          </h1>
          <p className="text-slate-400 text-sm mt-1">{meta.total} total scans</p>
        </div>
        <button onClick={fetchScans} className="btn-ghost">
          <RefreshCw className={clsx('w-4 h-4', loading && 'animate-spin')} /> Refresh
        </button>
      </div>

      {/* Filters */}
      <div className="glass p-4 flex flex-wrap gap-3 items-center">
        <Filter className="w-4 h-4 text-slate-400" />
        <span className="text-xs text-slate-400 font-medium uppercase tracking-wider">Filters</span>

        <div className="flex gap-2">
          {['phishing', 'safe'].map(v => (
            <button key={v} onClick={() => handleFilter('result', v)}
              className={clsx('px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
                filters.result === v
                  ? v === 'phishing' ? 'bg-coral-500/20 text-coral-400 border border-coral-500/30'
                                     : 'bg-safe/20 text-safe border border-safe/30'
                  : 'text-slate-400 border border-navy-600 hover:border-navy-500')}>
              {v.charAt(0).toUpperCase() + v.slice(1)}
            </button>
          ))}
        </div>

        <div className="flex gap-2">
          {['url', 'email', 'message'].map(v => (
            <button key={v} onClick={() => handleFilter('type', v)}
              className={clsx('px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
                filters.type === v
                  ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30'
                  : 'text-slate-400 border border-navy-600 hover:border-navy-500')}>
              {v.charAt(0).toUpperCase() + v.slice(1)}
            </button>
          ))}
        </div>

        {(filters.result || filters.type) && (
          <button onClick={() => { setFilters({ result:'', type:'' }); setPage(1) }}
            className="text-xs text-slate-500 hover:text-slate-300 transition-colors ml-auto">
            Clear filters
          </button>
        )}
      </div>

      {/* Table */}
      <div className="glass overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="w-8 h-8 border-2 border-navy-600 border-t-cyan-500 rounded-full animate-spin" />
          </div>
        ) : scans.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-slate-500">
            <ShieldCheck className="w-12 h-12 mb-3 opacity-30" />
            <p className="font-medium">No scans found</p>
            <p className="text-sm">Try adjusting filters or scan something first</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-navy-700/60">
                  {['#','Type','Input','Result','Confidence','Alert','Date',''].map(h => (
                    <th key={h} className="text-left text-xs font-medium text-slate-500 uppercase tracking-wider px-4 py-3">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-700/40">
                {scans.map(scan => {
                  const TypeIcon = TYPE_ICONS[scan.input_type] || Link2
                  return (
                    <tr key={scan.id} className="hover:bg-navy-800/40 transition-colors group">
                      <td className="px-4 py-3 font-mono text-xs text-slate-500">#{scan.id}</td>
                      <td className="px-4 py-3">
                        <span className="flex items-center gap-1.5 text-slate-300">
                          <TypeIcon className="w-3.5 h-3.5 text-slate-500" />
                          <span className="capitalize text-xs">{scan.input_type}</span>
                        </span>
                      </td>
                      <td className="px-4 py-3 max-w-[220px]">
                        <p className="font-mono text-xs text-slate-400 truncate">{scan.input_data}</p>
                      </td>
                      <td className="px-4 py-3">
                        {scan.result === 'phishing'
                          ? <span className="badge-phish"><ShieldAlert className="w-3 h-3" /> Phishing</span>
                          : <span className="badge-safe"><ShieldCheck className="w-3 h-3" /> Safe</span>}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs">
                        {Math.round(scan.confidence * 100)}%
                      </td>
                      <td className="px-4 py-3">
                        {scan.alert ? (
                          <span className={`badge-${scan.alert.severity}`}>{scan.alert.severity}</span>
                        ) : '—'}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">
                        {format(new Date(scan.timestamp), 'MMM d, HH:mm')}
                      </td>
                      <td className="px-4 py-3">
                        <button onClick={() => handleDelete(scan.id)}
                          className="opacity-0 group-hover:opacity-100 p-1.5 rounded-lg
                                     text-slate-500 hover:text-coral-400 hover:bg-coral-500/10
                                     transition-all duration-150">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        {meta.total_pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-navy-700/40">
            <p className="text-xs text-slate-500">Page {page} of {meta.total_pages}</p>
            <div className="flex gap-2">
              <button onClick={() => setPage(p => p - 1)} disabled={page === 1} className="btn-ghost py-1.5 px-3 disabled:opacity-30">
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button onClick={() => setPage(p => p + 1)} disabled={page === meta.total_pages} className="btn-ghost py-1.5 px-3 disabled:opacity-30">
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

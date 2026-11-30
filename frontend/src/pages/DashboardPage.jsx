import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  History,
  MessageSquareText,
  Sparkles,
  Video,
  AlertTriangle,
} from 'lucide-react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from 'recharts'
import Layout from '../components/Layout'
import { translationsApi } from '../services/api'
import { useAuth } from '../context/AuthContext'

export default function DashboardPage() {
  const { user } = useAuth()
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    translationsApi
      .dashboardSummary()
      .then((data) => {
        if (active) setSummary(data)
      })
      .catch((err) => {
        if (active) setError(err.message || 'Failed to load dashboard summary.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const totals = summary?.totals || {}
  const recStatus = summary?.recognition_status || {}
  const breakdown = (summary?.vocabulary_breakdown || []).map((item) => ({
    name: item.category.charAt(0).toUpperCase() + item.category.slice(1),
    count: item.count,
  }))
  const recent = summary?.recent_translations || []

  const statCards = [
    {
      label: 'Total Translations',
      value: totals.total_translations ?? 0,
      icon: MessageSquareText,
      accent: 'bg-brand-50 text-brand-600',
    },
    {
      label: 'Recognized Signs',
      value: totals.total_recognized_signs ?? 0,
      icon: Sparkles,
      accent: 'bg-sky-50 text-sky-600',
    },
    {
      label: 'Available Vocabulary',
      value: totals.active_vocabulary_count ?? 0,
      icon: BookOpen,
      accent: 'bg-indigo-50 text-indigo-600',
    },
    {
      label: 'Model Status',
      value: recStatus.model_available ? 'Ready' : 'Fallback',
      icon: recStatus.model_available ? CheckCircle2 : AlertTriangle,
      accent: recStatus.model_available
        ? 'bg-emerald-50 text-emerald-600'
        : 'bg-amber-50 text-amber-600',
    },
  ]

  return (
    <Layout
      title={`Welcome, ${user?.full_name || 'Learner'}`}
      subtitle="Overview of your translations, ASL vocabulary, and ML recognition readiness"
    >
      {error && (
        <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Quick Access Banner */}
      <div className="mb-6 rounded-2xl bg-gradient-to-r from-brand-600 to-brand-800 p-6 text-white shadow-md">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-200">
              Real-Time Webcam Translation
            </p>
            <h2 className="mt-1 text-xl sm:text-2xl font-bold">
              Ready to translate hand gestures into text &amp; speech?
            </h2>
            <p className="mt-1 text-sm text-brand-100">
              Supports static ASL alphabet (A–Z), numbers (0–9), and quick static emblem poses.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              to="/translator"
              className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-brand-700 shadow-sm transition hover:bg-brand-50"
            >
              <Video className="h-4 w-4" />
              Start Live Translator
            </Link>
            <Link
              to="/learning"
              className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-4 py-3 text-sm font-semibold text-white transition hover:bg-white/20"
            >
              <BookOpen className="h-4 w-4" />
              Practice Signs
            </Link>
          </div>
        </div>
      </div>

      {/* Stat Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {statCards.map((card) => {
          const Icon = card.icon
          return (
            <div key={card.label} className="card-surface p-5">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-slate-500">{card.label}</p>
                <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${card.accent}`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
              <p className="mt-3 text-2xl font-extrabold text-slate-900">
                {loading ? '—' : card.value}
              </p>
            </div>
          )
        })}
      </div>

      {/* Middle Row: Vocabulary Chart + Recognition Engine Info */}
      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <div className="card-surface p-6 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-slate-900">Supported Sign Vocabulary</h3>
              <p className="text-xs text-slate-500">Breakdown by ASL category stored in SQLite</p>
            </div>
            <Link to="/learning" className="text-xs font-semibold text-brand-600 hover:underline">
              Explore all →
            </Link>
          </div>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#475569' }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#475569' }} />
                <Tooltip />
                <Bar dataKey="count" fill="#2563EB" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-brand-600">
              <Activity className="h-5 w-5" />
              <h3 className="text-base font-bold text-slate-900">Recognition Engine</h3>
            </div>
            <dl className="mt-4 space-y-3 text-sm">
              <div className="flex justify-between">
                <dt className="text-slate-500">Classifier</dt>
                <dd className="font-semibold text-slate-800">Random Forest</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">ML Classes</dt>
                <dd className="font-semibold text-slate-800">{recStatus.num_classes ?? 0} classes</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Test Accuracy</dt>
                <dd className="font-semibold text-emerald-600">
                  {recStatus.metrics?.accuracy
                    ? `${(recStatus.metrics.accuracy * 100).toFixed(2)}%`
                    : 'N/A'}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Macro F1-Score</dt>
                <dd className="font-semibold text-brand-600">
                  {recStatus.metrics?.f1_macro
                    ? `${(recStatus.metrics.f1_macro * 100).toFixed(2)}%`
                    : 'N/A'}
                </dd>
              </div>
            </dl>
          </div>

          <p className="mt-4 rounded-xl bg-slate-50 p-3 text-xs leading-relaxed text-slate-600">
            {recStatus.scope_note ||
              'Static ASL fingerspelling & numbers supported. Dynamic signs require temporal sequence models.'}
          </p>
        </div>
      </div>

      {/* Recent Translation History */}
      <div className="mt-6 card-surface p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <History className="h-5 w-5 text-brand-600" />
            <h3 className="text-base font-bold text-slate-900">Recent Translation History</h3>
          </div>
          <Link to="/history" className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:underline">
            View full history <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {recent.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-200 p-8 text-center">
            <p className="text-sm text-slate-500">
              No saved translations yet. Open the Live Translator to sign and save your first translation!
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-xs uppercase text-slate-500">
                  <th className="py-2.5 pr-4">Translated Text</th>
                  <th className="py-2.5 pr-4">Signs</th>
                  <th className="py-2.5 pr-4">Confidence</th>
                  <th className="py-2.5">Saved At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recent.map((row) => (
                  <tr key={row.id} className="hover:bg-slate-50/70">
                    <td className="py-3 pr-4 font-semibold text-slate-900">{row.translated_text}</td>
                    <td className="py-3 pr-4 text-slate-600">{row.sign_count}</td>
                    <td className="py-3 pr-4">
                      <span className="rounded-lg bg-brand-50 px-2 py-0.5 text-xs font-semibold text-brand-700">
                        {Math.round((row.average_confidence || 0) * 100)}%
                      </span>
                    </td>
                    <td className="py-3 text-xs text-slate-500">
                      {new Date(row.created_at + 'Z').toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Layout>
  )
}

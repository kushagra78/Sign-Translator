import React, { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  BarChart3,
  BookOpen,
  Cpu,
  Plus,
  Trash2,
  Users,
} from 'lucide-react'
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import Layout from '../components/Layout'
import { adminApi } from '../services/api'

export default function AdminDashboardPage() {
  const [tab, setTab] = useState('overview')
  const [stats, setStats] = useState(null)
  const [gestures, setGestures] = useState([])
  const [resources, setResources] = useState([])
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState('')

  const [newGesture, setNewGesture] = useState({
    label: '',
    display_text: '',
    category: 'word',
    sign_type: 'static',
    description: '',
    hand_instructions: '',
    difficulty: 'beginner',
  })

  const [newResource, setNewResource] = useState({
    gesture_id: '',
    title: '',
    description: '',
    tips: '',
    practice_target_confidence: 0.65,
  })

  const loadAll = useCallback(async () => {
    setLoading(true)
    try {
      const [s, g, r, l] = await Promise.all([
        adminApi.stats(),
        adminApi.listGestures(),
        adminApi.listResources(),
        adminApi.logs(40),
      ])
      setStats(s)
      setGestures(g.gestures || [])
      setResources(r.resources || [])
      setLogs(l.logs || [])
      if ((g.gestures || []).length > 0 && !newResource.gesture_id) {
        setNewResource((prev) => ({ ...prev, gesture_id: g.gestures[0].id }))
      }
    } finally {
      setLoading(false)
    }
  }, [newResource.gesture_id])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  const handleAddGesture = async (e) => {
    e.preventDefault()
    setMessage('')
    await adminApi.createGesture(newGesture)
    setNewGesture({
      label: '',
      display_text: '',
      category: 'word',
      sign_type: 'static',
      description: '',
      hand_instructions: '',
      difficulty: 'beginner',
    })
    setMessage('New sign added to vocabulary and learning library.')
    loadAll()
  }

  const handleToggleGesture = async (g) => {
    await adminApi.updateGesture(g.id, { is_active: g.is_active ? 0 : 1 })
    loadAll()
  }

  const handleDeleteGesture = async (id) => {
    await adminApi.deleteGesture(id)
    setMessage('Gesture removed.')
    loadAll()
  }

  const handleAddResource = async (e) => {
    e.preventDefault()
    await adminApi.createResource(newResource)
    setNewResource((prev) => ({ ...prev, title: '', description: '', tips: '' }))
    setMessage('Learning resource added.')
    loadAll()
  }

  const handleDeleteResource = async (id) => {
    await adminApi.deleteResource(id)
    setMessage('Learning resource deleted.')
    loadAll()
  }

  const ov = stats?.overview || {}
  const metrics = stats?.model_status?.metrics || {}

  return (
    <Layout
      title="Admin Dashboard"
      subtitle="Manage ASL vocabulary, learning resources, and monitor ML recognition performance"
    >
      {/* Tabs */}
      <div className="mb-6 flex flex-wrap gap-2">
        {[
          { id: 'overview', label: 'Analytics & ML Metrics' },
          { id: 'vocabulary', label: `Vocabulary (${gestures.length})` },
          { id: 'resources', label: `Learning Resources (${resources.length})` },
          { id: 'logs', label: `Recognition Logs (${logs.length})` },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${
              tab === t.id
                ? 'bg-brand-600 text-white shadow-sm'
                : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {message && (
        <div className="mb-5 rounded-xl border border-brand-200 bg-brand-50 px-4 py-2.5 text-sm font-medium text-brand-800">
          {message}
        </div>
      )}

      {loading && !stats ? (
        <div className="card-surface p-10 text-center text-sm text-slate-500">
          Loading admin telemetry...
        </div>
      ) : null}

      {tab === 'overview' && stats && (
        <div className="space-y-6">
          {/* KPIs */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: 'Registered Users', val: ov.total_users ?? 0, icon: Users },
              { label: 'Active Signs', val: `${ov.active_gestures ?? 0} / ${ov.total_gestures ?? 0}`, icon: BookOpen },
              {
                label: 'ML Test Accuracy',
                val: metrics.accuracy ? `${(metrics.accuracy * 100).toFixed(2)}%` : 'N/A',
                icon: Cpu,
              },
              {
                label: 'Avg Inference Latency',
                val: `${Number(ov.avg_latency_ms || 0).toFixed(1)} ms`,
                icon: Activity,
              },
            ].map((k) => {
              const Icon = k.icon
              return (
                <div key={k.label} className="card-surface p-5">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-slate-500">{k.label}</span>
                    <Icon className="h-5 w-5 text-brand-600" />
                  </div>
                  <p className="mt-3 text-2xl font-extrabold text-slate-900">{k.val}</p>
                </div>
              )
            })}
          </div>

          {/* Charts */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card-surface p-6">
              <h3 className="text-base font-bold text-slate-900 flex items-center gap-2 mb-4">
                <BarChart3 className="h-4 w-4 text-brand-600" />
                Top Recognized Signs
              </h3>
              <div className="h-64">
                {(stats.top_signs || []).length === 0 ? (
                  <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-slate-200 text-xs text-slate-400">
                    No recognition telemetry yet. Start Live Translator to record sign predictions.
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={stats.top_signs || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#2563EB" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="card-surface p-6">
              <h3 className="text-base font-bold text-slate-900 mb-4">
                Daily Recognition Activity &amp; Confidence (%)
              </h3>
              <div className="h-64">
                {(stats.daily_activity || []).length === 0 ? (
                  <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-slate-200 text-xs text-slate-400">
                    Daily trend chart will populate as recognition logs are recorded.
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={stats.daily_activity || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="recognitions"
                        stroke="#2563EB"
                        fill="#DBEAFE"
                        strokeWidth={2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>
          </div>

          {/* Model Evaluation Summary */}
          <div className="card-surface p-6">
            <h3 className="text-base font-bold text-slate-900 mb-3">
              Trained Model Evaluation Summary (Random Forest + MediaPipe)
            </h3>
            <div className="grid gap-4 sm:grid-cols-4 text-sm">
              <div className="rounded-xl bg-slate-50 p-4">
                <p className="text-slate-500">Accuracy</p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {metrics.accuracy ? `${(metrics.accuracy * 100).toFixed(2)}%` : 'N/A'}
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 p-4">
                <p className="text-slate-500">Macro Precision</p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {metrics.precision_macro ? `${(metrics.precision_macro * 100).toFixed(2)}%` : 'N/A'}
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 p-4">
                <p className="text-slate-500">Macro Recall</p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {metrics.recall_macro ? `${(metrics.recall_macro * 100).toFixed(2)}%` : 'N/A'}
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 p-4">
                <p className="text-slate-500">Macro F1-Score</p>
                <p className="mt-1 text-xl font-bold text-brand-600">
                  {metrics.f1_macro ? `${(metrics.f1_macro * 100).toFixed(2)}%` : 'N/A'}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'vocabulary' && (
        <div className="grid gap-6 lg:grid-cols-3">
          <form onSubmit={handleAddGesture} className="card-surface p-5 space-y-3 h-fit">
            <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Plus className="h-4 w-4 text-brand-600" />
              Add Sign to Vocabulary
            </h3>
            <input
              required
              placeholder="Label (e.g. WATER)"
              value={newGesture.label}
              onChange={(e) => setNewGesture({ ...newGesture, label: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Display Text (e.g. Water)"
              value={newGesture.display_text}
              onChange={(e) => setNewGesture({ ...newGesture, display_text: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
            <div className="grid grid-cols-2 gap-2">
              <select
                value={newGesture.category}
                onChange={(e) => setNewGesture({ ...newGesture, category: e.target.value })}
                className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
              >
                <option value="alphabet">Alphabet</option>
                <option value="number">Number</option>
                <option value="word">Word</option>
              </select>
              <select
                value={newGesture.difficulty}
                onChange={(e) => setNewGesture({ ...newGesture, difficulty: e.target.value })}
                className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
              >
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <textarea
              required
              rows={2}
              placeholder="Description"
              value={newGesture.description}
              onChange={(e) => setNewGesture({ ...newGesture, description: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
            <textarea
              required
              rows={2}
              placeholder="Hand posture instructions"
              value={newGesture.hand_instructions}
              onChange={(e) => setNewGesture({ ...newGesture, hand_instructions: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
            <button type="submit" className="btn-primary w-full">
              Add Vocabulary Sign
            </button>
          </form>

          <div className="card-surface p-5 lg:col-span-2 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-xs uppercase text-slate-500">
                  <th className="py-2 pr-3">Sign</th>
                  <th className="py-2 pr-3">Category</th>
                  <th className="py-2 pr-3">Type</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {gestures.map((g) => (
                  <tr key={g.id}>
                    <td className="py-2.5 pr-3 font-bold text-slate-900">
                      {g.display_text} <span className="text-xs font-normal text-slate-400">({g.label})</span>
                    </td>
                    <td className="py-2.5 pr-3 capitalize text-slate-600">{g.category}</td>
                    <td className="py-2.5 pr-3 text-xs text-slate-500">{g.sign_type}</td>
                    <td className="py-2.5 pr-3">
                      <button
                        onClick={() => handleToggleGesture(g)}
                        className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                          g.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'
                        }`}
                      >
                        {g.is_active ? 'Active' : 'Disabled'}
                      </button>
                    </td>
                    <td className="py-2.5 text-right">
                      <button
                        onClick={() => handleDeleteGesture(g.id)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'resources' && (
        <div className="grid gap-6 lg:grid-cols-3">
          <form onSubmit={handleAddResource} className="card-surface p-5 space-y-3 h-fit">
            <h3 className="text-base font-bold text-slate-900">Add Learning Resource</h3>
            <select
              value={newResource.gesture_id}
              onChange={(e) => setNewResource({ ...newResource, gesture_id: Number(e.target.value) })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              {gestures.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.display_text} ({g.category})
                </option>
              ))}
            </select>
            <input
              required
              placeholder="Resource Title"
              value={newResource.title}
              onChange={(e) => setNewResource({ ...newResource, title: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
            <textarea
              required
              rows={2}
              placeholder="Description"
              value={newResource.description}
              onChange={(e) => setNewResource({ ...newResource, description: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
            <textarea
              rows={2}
              placeholder="Practice tips"
              value={newResource.tips}
              onChange={(e) => setNewResource({ ...newResource, tips: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
            <button type="submit" className="btn-primary w-full">
              Create Resource
            </button>
          </form>

          <div className="card-surface p-5 lg:col-span-2 space-y-3">
            {resources.map((r) => (
              <div
                key={r.id}
                className="flex items-start justify-between gap-4 rounded-xl border border-slate-100 p-3.5"
              >
                <div>
                  <p className="text-sm font-bold text-slate-900">{r.title}</p>
                  <p className="text-xs text-slate-500 mt-0.5">{r.description}</p>
                </div>
                <button
                  onClick={() => handleDeleteResource(r.id)}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'logs' && (
        <div className="card-surface p-5 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-100 text-xs uppercase text-slate-500">
                <th className="py-2 pr-4">Label</th>
                <th className="py-2 pr-4">Confidence</th>
                <th className="py-2 pr-4">Latency</th>
                <th className="py-2 pr-4">Mode</th>
                <th className="py-2 pr-4">User</th>
                <th className="py-2">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="py-2.5 pr-4 font-bold text-slate-900">{l.predicted_label}</td>
                  <td className="py-2.5 pr-4">{Math.round((l.confidence || 0) * 100)}%</td>
                  <td className="py-2.5 pr-4">{Number(l.processing_time_ms || 0).toFixed(1)} ms</td>
                  <td className="py-2.5 pr-4 capitalize text-slate-600">{l.mode}</td>
                  <td className="py-2.5 pr-4 text-xs text-slate-500">{l.user_email || 'Guest'}</td>
                  <td className="py-2.5 text-xs text-slate-500">
                    {new Date(l.created_at + 'Z').toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Layout>
  )
}

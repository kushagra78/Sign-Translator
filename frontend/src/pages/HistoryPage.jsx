import React, { useCallback, useEffect, useState } from 'react'
import { Copy, History, Search, Trash2, Volume2 } from 'lucide-react'
import Layout from '../components/Layout'
import { translationsApi } from '../services/api'

export default function HistoryPage() {
  const [items, setItems] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [feedback, setFeedback] = useState('')

  const fetchHistory = useCallback(async (q = '') => {
    setLoading(true)
    try {
      const res = await translationsApi.list(q ? { search: q } : {})
      setItems(res.translations || [])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchHistory()
  }, [fetchHistory])

  const handleSearch = (e) => {
    e.preventDefault()
    fetchHistory(search)
  }

  const handleDelete = async (id) => {
    await translationsApi.remove(id)
    setItems((prev) => prev.filter((item) => item.id !== id))
    setFeedback('Translation entry deleted.')
  }

  const handleClearAll = async () => {
    if (!window.confirm('Delete all saved translations from your history?')) return
    await translationsApi.clearAll()
    setItems([])
    setFeedback('All translation history cleared.')
  }

  const handleSpeak = (text) => {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(text))
  }

  const handleCopy = async (text) => {
    await navigator.clipboard.writeText(text)
    setFeedback(`Copied "${text}" to clipboard.`)
  }

  const parseSequence = (seq) => {
    try {
      const parsed = JSON.parse(seq)
      if (Array.isArray(parsed)) return parsed
    } catch {
      // plain string fallback
    }
    return String(seq || '').split(/\s+/).filter(Boolean)
  }

  return (
    <Layout
      title="Translation History"
      subtitle="Review, replay, copy, or remove your saved sign-to-text translations"
    >
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <form onSubmit={handleSearch} className="flex gap-2 w-full sm:max-w-md">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search saved translations..."
              className="w-full rounded-xl border border-slate-200 bg-white pl-9 pr-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
            />
          </div>
          <button type="submit" className="btn-secondary !py-2">
            Search
          </button>
        </form>

        {items.length > 0 && (
          <button
            onClick={handleClearAll}
            className="inline-flex items-center gap-2 rounded-xl border border-red-200 bg-white px-4 py-2 text-sm font-semibold text-red-600 hover:bg-red-50"
          >
            <Trash2 className="h-4 w-4" />
            Clear All History
          </button>
        )}
      </div>

      {feedback && (
        <div className="mb-4 rounded-xl border border-brand-200 bg-brand-50 px-4 py-2.5 text-xs font-medium text-brand-700">
          {feedback}
        </div>
      )}

      {loading ? (
        <div className="card-surface p-10 text-center text-sm text-slate-500">
          Loading translation history...
        </div>
      ) : items.length === 0 ? (
        <div className="card-surface p-12 text-center">
          <History className="mx-auto h-10 w-10 text-slate-300" />
          <h3 className="mt-3 text-base font-bold text-slate-800">No Translations Saved</h3>
          <p className="mt-1 text-sm text-slate-500">
            Use the Live Translator to capture signs and click &ldquo;Save Translation to History&rdquo;.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((item) => {
            const tokens = parseSequence(item.recognized_sequence)
            return (
              <div
                key={item.id}
                className="card-surface p-5 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="space-y-2 min-w-0">
                  <p className="text-lg font-bold text-slate-900 break-words">
                    {item.translated_text}
                  </p>
                  <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                    <span>{new Date(item.created_at + 'Z').toLocaleString()}</span>
                    <span>•</span>
                    <span className="rounded-md bg-brand-50 px-2 py-0.5 font-semibold text-brand-700">
                      {Math.round((item.average_confidence || 0) * 100)}% avg confidence
                    </span>
                    <span>•</span>
                    <span>{item.sign_count} sign(s)</span>
                  </div>
                  {tokens.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {tokens.map((tok, idx) => (
                        <span
                          key={`${item.id}-${idx}`}
                          className="rounded-lg bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700"
                        >
                          {tok}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <button
                    onClick={() => handleSpeak(item.translated_text)}
                    className="btn-secondary !py-2 !px-3 text-xs"
                    title="Speak text"
                  >
                    <Volume2 className="h-4 w-4 text-brand-600" />
                    Speak
                  </button>
                  <button
                    onClick={() => handleCopy(item.translated_text)}
                    className="btn-secondary !py-2 !px-3 text-xs"
                    title="Copy text"
                  >
                    <Copy className="h-4 w-4" />
                    Copy
                  </button>
                  <button
                    onClick={() => handleDelete(item.id)}
                    className="rounded-xl border border-slate-200 p-2 text-slate-500 hover:border-red-200 hover:bg-red-50 hover:text-red-600"
                    title="Delete entry"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </Layout>
  )
}

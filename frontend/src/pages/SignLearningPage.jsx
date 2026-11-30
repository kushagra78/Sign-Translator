import React, { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  BookOpen,
  Camera,
  CameraOff,
  CheckCircle2,
  Search,
  Sparkles,
} from 'lucide-react'
import Layout from '../components/Layout'
import SignVisualBadge from '../components/SignVisualBadge'
import { gesturesApi, predictApi } from '../services/api'
import { drawHandOverlay, getCameraErrorMessage } from '../utils/handDrawing'

export default function SignLearningPage() {
  const [resources, setResources] = useState([])
  const [category, setCategory] = useState('all')
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)

  // Practice webcam state
  const videoRef = useRef(null)
  const overlayRef = useRef(null)
  const captureRef = useRef(null)
  const streamRef = useRef(null)
  const timerRef = useRef(null)
  const inFlightRef = useRef(false)

  const [practicing, setPracticing] = useState(false)
  const [cameraError, setCameraError] = useState('')
  const [practiceFeedback, setPracticeFeedback] = useState(null)

  useEffect(() => {
    setLoading(true)
    gesturesApi
      .learningResources()
      .then((res) => {
        const list = res.resources || []
        setResources(list)
        if (list.length > 0) setSelected(list[0])
      })
      .finally(() => setLoading(false))
  }, [])

  const stopPracticeCamera = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current)
      timerRef.current = null
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop())
      streamRef.current = null
    }
    if (videoRef.current) videoRef.current.srcObject = null
    inFlightRef.current = false
    setPracticing(false)
  }, [])

  useEffect(() => () => stopPracticeCamera(), [stopPracticeCamera])

  const runPracticeCheck = useCallback(async () => {
    if (inFlightRef.current || !videoRef.current || !captureRef.current || !selected) return
    const video = videoRef.current
    if (video.readyState < 2 || video.videoWidth === 0) return

    inFlightRef.current = true
    try {
      const cap = captureRef.current
      cap.width = 480
      cap.height = Math.round((video.videoHeight / video.videoWidth) * 480) || 360
      cap.getContext('2d').drawImage(video, 0, 0, cap.width, cap.height)
      const dataUrl = cap.toDataURL('image/jpeg', 0.7)

      const mode =
        selected.category === 'alphabet'
          ? 'alphabet'
          : selected.category === 'number'
          ? 'number'
          : 'word'

      const res = await predictApi.predictFrame({
        image: dataUrl,
        mode,
        log: true,
        context: 'learning',
      })

      if (overlayRef.current) {
        overlayRef.current.width = video.videoWidth
        overlayRef.current.height = video.videoHeight
        drawHandOverlay(overlayRef.current, res.landmarks || [], true)
      }

      if (!res.hand_detected) {
        setPracticeFeedback({
          status: 'no_hand',
          message: 'No hand detected — hold your hand clearly inside the frame.',
          confidence: 0,
        })
        return
      }

      const target = selected.label.toUpperCase()
      const predicted = (res.predicted_label || '').toUpperCase()
      const conf = Number(res.confidence || 0)
      const targetConf = Number(selected.practice_target_confidence || 0.6)

      if (predicted === target && conf >= targetConf) {
        setPracticeFeedback({
          status: 'success',
          message: `Great job! Matched "${selected.display_text}" with ${Math.round(conf * 100)}% confidence.`,
          confidence: conf,
          predicted: res.display_text,
        })
      } else {
        setPracticeFeedback({
          status: 'adjust',
          message: `Detected "${res.display_text || 'Uncertain'}" (${Math.round(conf * 100)}%). Adjust hand shape for "${selected.display_text}".`,
          confidence: conf,
          predicted: res.display_text,
        })
      }
    } catch (err) {
      setPracticeFeedback({
        status: 'error',
        message: err.message || 'Practice check failed.',
        confidence: 0,
      })
    } finally {
      inFlightRef.current = false
    }
  }, [selected])

  useEffect(() => {
    if (!practicing) return
    timerRef.current = setInterval(runPracticeCheck, 300)
    return () => {
      if (timerRef.current) clearInterval(timerRef.current)
    }
  }, [practicing, runPracticeCheck])

  const startPracticeCamera = async () => {
    setCameraError('')
    setPracticeFeedback(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
        audio: false,
      })
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
      }
      setPracticing(true)
    } catch (err) {
      setCameraError(getCameraErrorMessage(err))
      stopPracticeCamera()
    }
  }

  const filtered = resources.filter((item) => {
    const matchesCat = category === 'all' || item.category === category
    const q = search.trim().toLowerCase()
    const matchesSearch =
      !q ||
      item.label.toLowerCase().includes(q) ||
      item.display_text.toLowerCase().includes(q) ||
      item.description.toLowerCase().includes(q)
    return matchesCat && matchesSearch
  })

  return (
    <Layout
      title="Sign Language Learning Module"
      subtitle="Study ASL fingerspelling, numbers, and common phrases with live webcam practice feedback"
    >
      {/* Filters */}
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-2">
          {[
            { id: 'all', label: 'All Signs' },
            { id: 'alphabet', label: 'Alphabet (A–Z)' },
            { id: 'number', label: 'Numbers (0–9)' },
            { id: 'word', label: 'Words & Phrases' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setCategory(tab.id)}
              className={`rounded-xl px-3.5 py-2 text-xs sm:text-sm font-semibold transition ${
                category === tab.id
                  ? 'bg-brand-600 text-white shadow-sm'
                  : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-64">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search letter, number, word..."
            className="w-full rounded-xl border border-slate-200 bg-white pl-9 pr-3.5 py-2 text-sm focus:border-brand-500 focus:outline-none"
          />
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Sign Grid */}
        <div className="lg:col-span-7">
          {loading ? (
            <div className="card-surface p-10 text-center text-sm text-slate-500">
              Loading ASL learning library...
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-3">
              {filtered.map((item) => {
                const isSelected = selected?.gesture_id === item.gesture_id
                return (
                  <button
                    key={item.gesture_id}
                    onClick={() => {
                      setSelected(item)
                      setPracticeFeedback(null)
                    }}
                    className={`text-left rounded-2xl border p-4 transition ${
                      isSelected
                        ? 'border-brand-500 bg-brand-50/60 ring-2 ring-brand-500/20 shadow-sm'
                        : 'border-slate-200 bg-white hover:border-brand-200 hover:bg-slate-50/60'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xl font-extrabold text-slate-900">
                        {item.display_text}
                      </span>
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-bold uppercase text-slate-600">
                        {item.category}
                      </span>
                    </div>
                    <p className="mt-2 line-clamp-2 text-xs text-slate-500">
                      {item.description}
                    </p>
                    <div className="mt-2.5 flex items-center justify-between text-[11px] font-medium">
                      <span className="capitalize text-brand-700">{item.difficulty}</span>
                      {item.sign_type === 'dynamic_note' && (
                        <span className="text-amber-600">Dynamic Ref</span>
                      )}
                    </div>
                  </button>
                )
              })}
            </div>
          )}
        </div>

        {/* Selected Sign Guide & Webcam Practice Panel */}
        <div className="lg:col-span-5">
          {selected ? (
            <div className="card-surface p-5 sticky top-24 space-y-5">
              <SignVisualBadge
                label={selected.label}
                displayText={selected.display_text}
                category={selected.category}
                signType={selected.sign_type}
              />

              <div>
                <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <BookOpen className="h-4 w-4 text-brand-600" />
                  How to Form This Sign
                </h3>
                <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
                  {selected.hand_instructions}
                </p>
              </div>

              {selected.sign_type === 'dynamic_note' && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
                  <strong>Dynamic Sign Note:</strong> This phrase requires hand motion over time.
                  Full dynamic recognition requires temporal sequence models (LSTM/Transformer);
                  use the guide above to study the motion path.
                </div>
              )}

              {/* Practice Webcam */}
              <div className="border-t border-slate-100 pt-4 space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-brand-600" />
                    Live Practice Feedback
                  </h4>
                  {selected.sign_type !== 'dynamic_note' && (
                    !practicing ? (
                      <button onClick={startPracticeCamera} className="btn-primary !py-1.5 !px-3 text-xs">
                        <Camera className="h-3.5 w-3.5" />
                        Practice Now
                      </button>
                    ) : (
                      <button
                        onClick={stopPracticeCamera}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-red-600 px-3 py-1.5 text-xs font-semibold text-white"
                      >
                        <CameraOff className="h-3.5 w-3.5" />
                        Stop
                      </button>
                    )
                  )}
                </div>

                {cameraError && (
                  <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700">
                    <AlertTriangle className="h-4 w-4 shrink-0" />
                    <span>{cameraError}</span>
                  </div>
                )}

                <div className="relative aspect-video w-full overflow-hidden rounded-2xl bg-slate-900">
                  <video
                    ref={videoRef}
                    playsInline
                    muted
                    className={`h-full w-full object-cover -scale-x-100 ${practicing ? 'block' : 'hidden'}`}
                  />
                  <canvas
                    ref={overlayRef}
                    className="pointer-events-none absolute inset-0 h-full w-full object-cover"
                  />
                  <canvas ref={captureRef} className="hidden" />
                  {!practicing && (
                    <div className="flex h-full items-center justify-center p-4 text-center text-xs text-slate-400">
                      {selected.sign_type === 'dynamic_note'
                        ? 'Static landmark practice is disabled for dynamic motion phrases.'
                        : `Click "Practice Now" to test "${selected.display_text}" against the trained ML model.`}
                    </div>
                  )}
                </div>

                {practiceFeedback && (
                  <div
                    className={`flex items-start gap-2.5 rounded-xl border p-3 text-xs font-medium ${
                      practiceFeedback.status === 'success'
                        ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                        : practiceFeedback.status === 'adjust'
                        ? 'border-brand-200 bg-brand-50 text-brand-800'
                        : 'border-amber-200 bg-amber-50 text-amber-800'
                    }`}
                  >
                    <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
                    <span>{practiceFeedback.message}</span>
                  </div>
                )}
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </Layout>
  )
}

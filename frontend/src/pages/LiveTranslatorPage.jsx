import React, { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  Camera,
  CameraOff,
  Check,
  Copy,
  Hand,
  Plus,
  RotateCcw,
  Save,
  Space,
  Square,
  Trash2,
  Volume2,
  VolumeX,
} from 'lucide-react'
import Layout from '../components/Layout'
import { predictApi, translationsApi } from '../services/api'
import { drawHandOverlay, getCameraErrorMessage } from '../utils/handDrawing'

export default function LiveTranslatorPage() {
  const videoRef = useRef(null)
  const overlayCanvasRef = useRef(null)
  const captureCanvasRef = useRef(null)
  const streamRef = useRef(null)
  const loopTimerRef = useRef(null)
  const inFlightRef = useRef(false)
  const stableHoldRef = useRef({ label: null, streak: 0, lastAddedAt: 0 })

  const [cameraActive, setCameraActive] = useState(false)
  const [cameraError, setCameraError] = useState('')
  const [modelStatus, setModelStatus] = useState(null)
  const [mode, setMode] = useState('all')
  const [autoCapture, setAutoCapture] = useState(false)

  const [handDetected, setHandDetected] = useState(false)
  const [detectedLabel, setDetectedLabel] = useState('')
  const [displayText, setDisplayText] = useState('')
  const [confidence, setConfidence] = useState(0)
  const [topPredictions, setTopPredictions] = useState([])
  const [latencyMs, setLatencyMs] = useState(0)
  const [recognitionNote, setRecognitionNote] = useState('Start the camera to begin gesture recognition.')

  const [tokens, setTokens] = useState([])
  const [translatedText, setTranslatedText] = useState('')
  const [confidences, setConfidences] = useState([])

  const [copied, setCopied] = useState(false)
  const [saving, setSaving] = useState(false)
  const [saveFeedback, setSaveFeedback] = useState('')
  const [speaking, setSpeaking] = useState(false)
  const [speechRate, setSpeechRate] = useState(1.0)

  const speechSupported = typeof window !== 'undefined' && 'speechSynthesis' in window

  useEffect(() => {
    predictApi
      .status()
      .then((res) => setModelStatus(res))
      .catch(() =>
        setModelStatus({
          model_available: false,
          status_text: 'Backend Unreachable',
          error: 'Unable to reach Flask prediction API. Ensure backend server is running.',
        })
      )
  }, [])

  const stopSpeech = useCallback(() => {
    if (speechSupported) {
      window.speechSynthesis.cancel()
    }
    setSpeaking(false)
  }, [speechSupported])

  const stopCamera = useCallback(() => {
    if (loopTimerRef.current) {
      clearInterval(loopTimerRef.current)
      loopTimerRef.current = null
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null
    }
    if (overlayCanvasRef.current) {
      const ctx = overlayCanvasRef.current.getContext('2d')
      ctx?.clearRect(0, 0, overlayCanvasRef.current.width, overlayCanvasRef.current.height)
    }
    inFlightRef.current = false
    setCameraActive(false)
    setHandDetected(false)
    setRecognitionNote('Camera stopped. Click Start Camera to resume.')
  }, [])

  useEffect(() => {
    return () => {
      stopCamera()
      stopSpeech()
    }
  }, [stopCamera, stopSpeech])

  const appendSign = useCallback((tokenText, confValue = 0) => {
    if (!tokenText) return
    setTokens((prev) => [...prev, tokenText])
    setConfidences((prev) => [...prev, confValue])
    setTranslatedText((prev) => {
      // Single letters join smoothly into words unless a trailing space exists; whole words add spaces
      if (tokenText.length === 1 && /^[A-Z0-9]$/.test(tokenText)) {
        if (!prev || prev.endsWith(' ')) return prev + tokenText
        const lastWord = prev.split(' ').pop() || ''
        if (lastWord.length <= 12 && /^[A-Z0-9]+$/.test(lastWord)) {
          return prev + tokenText
        }
        return `${prev} ${tokenText}`
      }
      return prev ? `${prev.trimEnd()} ${tokenText} ` : `${tokenText} `
    })
  }, [])

  const processFrame = useCallback(async () => {
    if (inFlightRef.current || !videoRef.current || !captureCanvasRef.current) return
    const video = videoRef.current
    if (video.readyState < 2 || video.videoWidth === 0) return

    inFlightRef.current = true
    try {
      const capCanvas = captureCanvasRef.current
      capCanvas.width = 480
      capCanvas.height = Math.round((video.videoHeight / video.videoWidth) * 480) || 360
      const capCtx = capCanvas.getContext('2d')
      // Send non-mirrored raw orientation to match standard MediaPipe training orientation
      capCtx.drawImage(video, 0, 0, capCanvas.width, capCanvas.height)
      const dataUrl = capCanvas.toDataURL('image/jpeg', 0.72)

      const res = await predictApi.predictFrame({
        image: dataUrl,
        mode,
        log: true,
        context: 'translator',
      })

      if (overlayCanvasRef.current) {
        overlayCanvasRef.current.width = video.videoWidth
        overlayCanvasRef.current.height = video.videoHeight
        drawHandOverlay(overlayCanvasRef.current, res.landmarks || [], true)
      }

      setLatencyMs(res.processing_time_ms || 0)

      if (!res.hand_detected) {
        setHandDetected(false)
        setDetectedLabel('')
        setDisplayText('')
        setConfidence(0)
        setTopPredictions([])
        setRecognitionNote(res.message || 'No hand detected in frame. Center your hand in good lighting.')
        stableHoldRef.current = { label: null, streak: 0, lastAddedAt: stableHoldRef.current.lastAddedAt }
        return
      }

      setHandDetected(true)
      if (!res.model_available && mode !== 'word') {
        setRecognitionNote(res.fallback_message || 'ML model unavailable.')
        return
      }

      const label = res.predicted_label || ''
      const text = res.display_text || label
      const conf = Number(res.confidence || 0)
      setDetectedLabel(label)
      setDisplayText(text)
      setConfidence(conf)
      setTopPredictions(res.top_predictions || [])
      setRecognitionNote(
        res.meets_threshold
          ? `Recognized "${text}" (${Math.round(conf * 100)}% confidence)`
          : 'Hand detected — hold gesture steady for clearer confidence'
      )

      // Optional auto-hold capture (requires 4 consecutive frames >= 0.60 and 1.4s cooldown)
      if (autoCapture && label && conf >= 0.6) {
        const now = Date.now()
        if (stableHoldRef.current.label === label) {
          stableHoldRef.current.streak += 1
        } else {
          stableHoldRef.current.label = label
          stableHoldRef.current.streak = 1
        }
        if (
          stableHoldRef.current.streak >= 4 &&
          now - stableHoldRef.current.lastAddedAt > 1400
        ) {
          appendSign(text, conf)
          stableHoldRef.current.lastAddedAt = now
          stableHoldRef.current.streak = 0
        }
      }
    } catch (err) {
      setRecognitionNote(err.message || 'Prediction request failed.')
    } finally {
      inFlightRef.current = false
    }
  }, [appendSign, autoCapture, mode])

  useEffect(() => {
    if (!cameraActive) return
    if (loopTimerRef.current) clearInterval(loopTimerRef.current)
    loopTimerRef.current = setInterval(processFrame, 240)
    return () => {
      if (loopTimerRef.current) clearInterval(loopTimerRef.current)
    }
  }, [cameraActive, processFrame])

  const startCamera = async () => {
    setCameraError('')
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('Your browser does not support webcam capture (MediaDevices API).')
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
        audio: false,
      })
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
      }
      setCameraActive(true)
      setRecognitionNote('Scanning webcam feed for hand landmarks...')
    } catch (err) {
      setCameraError(getCameraErrorMessage(err))
      stopCamera()
    }
  }

  const handleAddDetectedWord = () => {
    if (!displayText) return
    appendSign(displayText, confidence)
  }

  const handleAddSpace = () => {
    setTranslatedText((prev) => (prev.endsWith(' ') ? prev : `${prev} `))
  }

  const handleUndo = () => {
    if (tokens.length === 0) {
      setTranslatedText((prev) => prev.slice(0, -1))
      return
    }
    const lastToken = tokens[tokens.length - 1]
    setTokens((prev) => prev.slice(0, -1))
    setConfidences((prev) => prev.slice(0, -1))
    setTranslatedText((prev) => {
      const trimmed = prev.trimEnd()
      if (trimmed.endsWith(lastToken)) {
        return trimmed.slice(0, trimmed.length - lastToken.length).trimEnd()
      }
      return prev.slice(0, -1)
    })
  }

  const handleClearText = () => {
    setTokens([])
    setConfidences([])
    setTranslatedText('')
    setSaveFeedback('')
  }

  const handleCopyText = async () => {
    const clean = translatedText.trim()
    if (!clean) return
    try {
      await navigator.clipboard.writeText(clean)
      setCopied(true)
      setTimeout(() => setCopied(false), 1800)
    } catch {
      setSaveFeedback('Clipboard copy was blocked by browser permissions.')
    }
  }

  const handleSpeakText = () => {
    const clean = translatedText.trim()
    if (!clean) return
    if (!speechSupported) {
      setSaveFeedback('Text-to-Speech is not supported in this browser.')
      return
    }
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(clean)
    utterance.rate = speechRate
    utterance.lang = 'en-US'
    utterance.onstart = () => setSpeaking(true)
    utterance.onend = () => setSpeaking(false)
    utterance.onerror = () => setSpeaking(false)
    setSpeaking(true)
    window.speechSynthesis.speak(utterance)
  }

  const handleSaveHistory = async () => {
    const clean = translatedText.trim()
    if (!clean) return
    setSaving(true)
    setSaveFeedback('')
    try {
      const avgConf =
        confidences.length > 0
          ? confidences.reduce((a, b) => a + b, 0) / confidences.length
          : confidence
      await translationsApi.create({
        translated_text: clean,
        recognized_sequence: tokens.length > 0 ? tokens : clean.split(/\s+/),
        average_confidence: avgConf,
        sign_count: Math.max(tokens.length, clean.split(/\s+/).length),
        source_mode: 'live_webcam',
      })
      setSaveFeedback('Saved to your SQLite Translation History!')
    } catch (err) {
      setSaveFeedback(err.message || 'Could not save translation.')
    } finally {
      setSaving(false)
    }
  }

  const confidencePct = Math.round(confidence * 100)

  return (
    <Layout
      title="Live Sign Language Translator"
      subtitle="Real-time webcam landmark extraction, ML classification, text builder, and speech output"
    >
      {/* Model Fallback Banner */}
      {modelStatus && !modelStatus.model_available && (
        <div className="mb-5 flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
          <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5 text-amber-600" />
          <div>
            <p className="font-bold">ML Model Fallback Active</p>
            <p className="mt-0.5">{modelStatus.error || 'Trained gesture_model.pkl is not loaded. Word pose geometry mode remains available.'}</p>
          </div>
        </div>
      )}

      {/* Two-Panel Layout */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* LEFT PANEL: Webcam, Controls, Status, Hand Indicator */}
        <section className="card-surface p-5 lg:col-span-7 flex flex-col gap-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  cameraActive
                    ? handDetected
                      ? 'bg-emerald-500 animate-pulse'
                      : 'bg-brand-500 animate-pulse'
                    : 'bg-slate-300'
                }`}
              />
              <span className="text-sm font-bold text-slate-900">
                {cameraActive
                  ? handDetected
                    ? 'Hand Detected'
                    : 'No Hand Detected'
                  : 'Camera Standby'}
              </span>
              {cameraActive && (
                <span className="rounded-lg bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">
                  {latencyMs} ms
                </span>
              )}
            </div>

            <div className="flex items-center gap-2">
              {!cameraActive ? (
                <button onClick={startCamera} className="btn-primary !py-2">
                  <Camera className="h-4 w-4" />
                  Start Camera
                </button>
              ) : (
                <button
                  onClick={stopCamera}
                  className="inline-flex items-center gap-2 rounded-xl bg-red-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-red-700"
                >
                  <CameraOff className="h-4 w-4" />
                  Stop Camera
                </button>
              )}
            </div>
          </div>

          {cameraError && (
            <div className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-3.5 text-sm text-red-700">
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{cameraError}</span>
            </div>
          )}

          {/* Webcam Feed + 21-Landmark Overlay */}
          <div className="relative aspect-video w-full overflow-hidden rounded-2xl bg-slate-900 border border-slate-200">
            <video
              ref={videoRef}
              playsInline
              muted
              className={`h-full w-full object-cover -scale-x-100 ${cameraActive ? 'block' : 'hidden'}`}
            />
            <canvas
              ref={overlayCanvasRef}
              className="pointer-events-none absolute inset-0 h-full w-full object-cover"
            />
            <canvas ref={captureCanvasRef} className="hidden" />

            {!cameraActive && (
              <div className="flex h-full flex-col items-center justify-center p-6 text-center text-slate-400">
                <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-slate-800 text-brand-400">
                  <Hand className="h-8 w-8" />
                </div>
                <p className="mt-4 text-sm font-semibold text-slate-200">
                  Webcam Feed Inactive
                </p>
                <p className="mt-1 max-w-sm text-xs text-slate-400">
                  Click &ldquo;Start Camera&rdquo; above to allow browser webcam access and detect 21 hand landmarks in real time.
                </p>
              </div>
            )}

            {cameraActive && (
              <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between rounded-xl bg-slate-900/75 px-3.5 py-2 text-xs text-white backdrop-blur-sm">
                <span className="truncate">{recognitionNote}</span>
                <span
                  className={`ml-2 shrink-0 rounded-md px-2 py-0.5 font-semibold ${
                    handDetected ? 'bg-emerald-500/20 text-emerald-300' : 'bg-amber-500/20 text-amber-300'
                  }`}
                >
                  {handDetected ? '21 Landmarks' : 'Searching'}
                </span>
              </div>
            )}
          </div>

          {/* Recognition Controls */}
          <div className="grid gap-3 sm:grid-cols-2 rounded-2xl bg-slate-50 p-4 border border-slate-100">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Recognition Scope
              </label>
              <select
                value={mode}
                onChange={(e) => setMode(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-800 focus:border-brand-500 focus:outline-none"
              >
                <option value="all">All Trained Signs (A–Z &amp; 0–9)</option>
                <option value="alphabet">ASL Alphabet Only (A–Z)</option>
                <option value="number">ASL Numbers Only (0–9)</option>
                <option value="word">Common Static Words (Hello, Yes, No, OK, Stop, ILY)</option>
              </select>
            </div>

            <div className="flex flex-col justify-between">
              <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Auto-Capture Steady Sign
              </span>
              <label className="mt-1.5 flex items-center justify-between rounded-xl border border-slate-200 bg-white px-3 py-2 cursor-pointer">
                <span className="text-sm font-medium text-slate-700">
                  {autoCapture ? 'Enabled (~1.2s hold)' : 'Manual Add Mode'}
                </span>
                <input
                  type="checkbox"
                  checked={autoCapture}
                  onChange={(e) => setAutoCapture(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
                />
              </label>
            </div>
          </div>
        </section>

        {/* RIGHT PANEL: Detected Gesture, Confidence, Translated Text, Actions & Speech */}
        <section className="card-surface p-5 lg:col-span-5 flex flex-col justify-between gap-5">
          <div className="space-y-5">
            {/* Detected Gesture + Confidence */}
            <div className="rounded-2xl bg-gradient-to-br from-brand-50 via-white to-sky-50 border border-brand-100 p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-brand-700">
                  Detected Gesture
                </span>
                <span className="text-xs font-semibold text-slate-600">
                  Confidence: <strong className="text-brand-700">{confidencePct}%</strong>
                </span>
              </div>

              <div className="mt-3 flex items-baseline justify-between gap-4">
                <div className="text-4xl font-extrabold tracking-tight text-slate-900">
                  {handDetected && displayText ? displayText : '—'}
                </div>
                <button
                  type="button"
                  onClick={handleAddDetectedWord}
                  disabled={!handDetected || !displayText}
                  className="btn-primary !py-2 !px-3.5 text-xs"
                >
                  <Plus className="h-4 w-4" />
                  Add Word
                </button>
              </div>

              <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
                <div
                  className="h-full rounded-full bg-brand-600 transition-all duration-200"
                  style={{ width: `${Math.min(confidencePct, 100)}%` }}
                />
              </div>

              {topPredictions.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {topPredictions.map((p) => (
                    <button
                      key={p.label}
                      type="button"
                      onClick={() => appendSign(p.display_text, p.confidence)}
                      className="rounded-lg border border-brand-200 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-brand-50"
                      title="Click to append this candidate"
                    >
                      {p.display_text} ({Math.round(p.confidence * 100)}%)
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Translated Text Composer */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="text-sm font-bold text-slate-900">Translated Text</label>
                <span className="text-xs text-slate-500">{tokens.length} sign(s) added</span>
              </div>
              <textarea
                rows={4}
                value={translatedText}
                onChange={(e) => setTranslatedText(e.target.value)}
                placeholder="Detected letters and words appear here. You can also edit or type spaces directly..."
                className="w-full rounded-2xl border border-slate-200 bg-slate-50/60 p-3.5 text-base font-semibold text-slate-900 focus:border-brand-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              />

              {/* Editing Controls: Add Space, Undo, Clear, Copy */}
              <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-2">
                <button type="button" onClick={handleAddSpace} className="btn-secondary !py-2 text-xs">
                  <Space className="h-3.5 w-3.5" />
                  Space
                </button>
                <button
                  type="button"
                  onClick={handleUndo}
                  disabled={!translatedText && tokens.length === 0}
                  className="btn-secondary !py-2 text-xs"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Undo
                </button>
                <button
                  type="button"
                  onClick={handleClearText}
                  disabled={!translatedText}
                  className="btn-secondary !py-2 text-xs hover:!text-red-600"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Clear Text
                </button>
                <button
                  type="button"
                  onClick={handleCopyText}
                  disabled={!translatedText.trim()}
                  className="btn-secondary !py-2 text-xs"
                >
                  {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                  {copied ? 'Copied' : 'Copy Text'}
                </button>
              </div>
            </div>
          </div>

          {/* Speech & Persistence Controls */}
          <div className="space-y-3 border-t border-slate-100 pt-4">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Speech Speed: {speechRate.toFixed(1)}x</span>
              <input
                type="range"
                min="0.7"
                max="1.4"
                step="0.1"
                value={speechRate}
                onChange={(e) => setSpeechRate(parseFloat(e.target.value))}
                className="w-28 accent-brand-600"
              />
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              <button
                type="button"
                onClick={handleSpeakText}
                disabled={!translatedText.trim() || !speechSupported}
                className="btn-primary"
              >
                <Volume2 className="h-4 w-4" />
                {speaking ? 'Speaking...' : 'Speak Text'}
              </button>
              <button
                type="button"
                onClick={stopSpeech}
                disabled={!speaking}
                className="btn-secondary"
              >
                {speaking ? <Square className="h-4 w-4 text-red-600" /> : <VolumeX className="h-4 w-4" />}
                Stop Speaking
              </button>
            </div>

            <button
              type="button"
              onClick={handleSaveHistory}
              disabled={!translatedText.trim() || saving}
              className="btn-secondary w-full border-brand-200 text-brand-700 hover:bg-brand-50"
            >
              <Save className="h-4 w-4" />
              {saving ? 'Saving...' : 'Save Translation to History'}
            </button>

            {saveFeedback && (
              <p className="text-center text-xs font-medium text-brand-700">{saveFeedback}</p>
            )}
          </div>
        </section>
      </div>
    </Layout>
  )
}

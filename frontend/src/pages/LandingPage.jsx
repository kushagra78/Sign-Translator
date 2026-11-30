import React from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookOpen,
  Camera,
  CheckCircle2,
  Cpu,
  Hand,
  History,
  Shield,
  Volume2,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function LandingPage() {
  const { isAuthenticated } = useAuth()

  const features = [
    {
      icon: Camera,
      title: 'Live Webcam Recognition',
      desc: 'Captures real-time video frames in your browser and extracts 21 3D hand keypoints via MediaPipe.',
    },
    {
      icon: Cpu,
      title: 'Trained Random Forest ML',
      desc: 'Trained on 25,886 genuine open-licensed ASL landmark samples across A–Z letters and 0–9 digits.',
    },
    {
      icon: Volume2,
      title: 'Text-to-Speech Output',
      desc: 'Converts recognized signs and composed sentences into spoken audio using browser speech synthesis.',
    },
    {
      icon: BookOpen,
      title: 'Interactive Sign Learning',
      desc: 'Explore ASL vocabulary cards with posture guides and live webcam practice confidence feedback.',
    },
    {
      icon: History,
      title: 'Persistent SQLite History',
      desc: 'Save translated sentences with timestamps, confidence scores, and sequence tokens for review.',
    },
    {
      icon: Shield,
      title: 'Role-Based Admin Portal',
      desc: 'Manage sign vocabulary, learning resources, and inspect real-time recognition analytics with Recharts.',
    },
  ]

  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-100 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
              <Hand className="h-5 w-5" />
            </div>
            <div>
              <span className="text-lg font-extrabold tracking-tight text-slate-900">SignBridge</span>
              <span className="ml-1 rounded-md bg-brand-50 px-1.5 py-0.5 text-xs font-bold text-brand-700">AI</span>
            </div>
          </Link>

          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <Link to="/dashboard" className="btn-primary">
                Go to Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn-secondary">
                  Sign In
                </Link>
                <Link to="/register" className="btn-primary">
                  Get Started <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-b from-brand-50/70 via-white to-white py-16 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid items-center gap-12 lg:grid-cols-2">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-brand-200 bg-brand-50 px-3.5 py-1.5 text-xs font-semibold text-brand-700">
                <CheckCircle2 className="h-3.5 w-3.5" />
                MediaPipe 21-Landmark + Scikit-learn Random Forest
              </div>
              <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl">
                Bridging Sign Language and Spoken Communication in{' '}
                <span className="text-brand-600">Real Time</span>
              </h1>
              <p className="mt-5 text-base leading-relaxed text-slate-600 sm:text-lg">
                SignBridge AI recognizes American Sign Language (ASL) fingerspelling (A–Z),
                numbers (0–9), and common static emblem gestures through your webcam—translating
                hand landmarks into readable text and natural speech.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-3.5">
                <Link to={isAuthenticated ? '/translator' : '/register'} className="btn-primary !px-6 !py-3 text-base">
                  Launch Translator <ArrowRight className="h-4 w-4" />
                </Link>
                <Link to="/login" className="btn-secondary !px-6 !py-3 text-base">
                  Try Demo Account
                </Link>
              </div>

              <div className="mt-8 grid grid-cols-3 gap-4 border-t border-slate-200/70 pt-6">
                <div>
                  <p className="text-2xl font-extrabold text-brand-600">36+</p>
                  <p className="text-xs font-medium text-slate-500">Trained Static Signs</p>
                </div>
                <div>
                  <p className="text-2xl font-extrabold text-brand-600">21</p>
                  <p className="text-xs font-medium text-slate-500">3D Hand Landmarks</p>
                </div>
                <div>
                  <p className="text-2xl font-extrabold text-brand-600">92.85%</p>
                  <p className="text-xs font-medium text-slate-500">Test Set Accuracy</p>
                </div>
              </div>
            </div>

            {/* Architecture Preview Card */}
            <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-xl shadow-brand-900/5">
              <div className="rounded-2xl bg-slate-900 p-5 text-white">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>Live Recognition Pipeline</span>
                  <span className="inline-flex items-center gap-1.5 text-emerald-400 font-semibold">
                    <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                    Real-Time Ready
                  </span>
                </div>
                <div className="mt-5 grid grid-cols-2 gap-3">
                  {[
                    { step: '1. Webcam Capture', detail: 'Browser MediaDevices API' },
                    { step: '2. Hand Landmarks', detail: 'MediaPipe 21 Keypoints' },
                    { step: '3. Normalization', detail: 'Wrist-Relative Scale-Inv.' },
                    { step: '4. ML & Speech', detail: 'Random Forest + Web TTS' },
                  ].map((item) => (
                    <div key={item.step} className="rounded-xl bg-slate-800/80 p-3.5 border border-slate-700/60">
                      <p className="text-xs font-bold text-brand-300">{item.step}</p>
                      <p className="mt-1 text-xs text-slate-300">{item.detail}</p>
                    </div>
                  ))}
                </div>
                <div className="mt-4 rounded-xl bg-brand-600/20 border border-brand-400/30 p-3.5">
                  <p className="text-xs font-semibold text-brand-200">Transparent ML Scope</p>
                  <p className="mt-1 text-xs text-slate-300 leading-relaxed">
                    Static classification covers ASL A–Z, 0–9, and static emblem poses.
                    Dynamic motion signs (e.g., full dynamic phrases) require temporal video sequences
                    and are clearly labeled in the learning module.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto">
          <h2 className="text-3xl font-extrabold tracking-tight text-slate-900">
            Complete End-to-End Platform
          </h2>
          <p className="mt-3 text-slate-600">
            Built with React, Tailwind CSS, Flask REST API, SQLite, OpenCV, MediaPipe, and Scikit-learn.
          </p>
        </div>

        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((feat) => {
            const Icon = feat.icon
            return (
              <div key={feat.title} className="card-surface p-6 transition hover:-translate-y-0.5 hover:shadow-md">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-bold text-slate-900">{feat.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{feat.desc}</p>
              </div>
            )
          })}
        </div>
      </section>

      <footer className="border-t border-slate-100 bg-slate-50 py-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:flex-row sm:px-6 lg:px-8">
          <p>SignBridge AI — Software Engineering Project • ASL Static Gesture Recognition</p>
          <p>Datasets: AkramOM606/ASL (MIT) &amp; ardamavi/Sign-Language-Digits (Apache-2.0)</p>
        </div>
      </footer>
    </div>
  )
}

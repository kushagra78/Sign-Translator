import React from 'react'

/**
 * Clean visual reference card showing finger posture cues and category badge
 * for each ASL sign in the Sign Learning Module.
 */
const FINGER_POSTURES = {
  A: [0, 0, 0, 0, 1],
  B: [1, 1, 1, 1, 0],
  C: [0.6, 0.6, 0.6, 0.6, 0.6],
  D: [1, 0.2, 0.2, 0.2, 0.4],
  E: [0.3, 0.3, 0.3, 0.3, 0.2],
  F: [0.3, 1, 1, 1, 0.3],
  G: [0.9, 0, 0, 0, 0.8],
  H: [0.9, 0.9, 0, 0, 0.2],
  I: [0, 0, 0, 1, 0.2],
  J: [0, 0, 0, 1, 0.2],
  K: [1, 0.9, 0, 0, 0.7],
  L: [1, 0, 0, 0, 1],
  M: [0.4, 0.4, 0.4, 0, 0.2],
  N: [0.4, 0.4, 0, 0, 0.2],
  O: [0.5, 0.5, 0.5, 0.5, 0.5],
  P: [0.7, 0.6, 0, 0, 0.5],
  Q: [0.7, 0, 0, 0, 0.6],
  R: [1, 1, 0, 0, 0.2],
  S: [0, 0, 0, 0, 0.3],
  T: [0.3, 0, 0, 0, 0.5],
  U: [1, 1, 0, 0, 0.2],
  V: [1, 1, 0, 0, 0.2],
  W: [1, 1, 1, 0, 0.2],
  X: [0.5, 0, 0, 0, 0.2],
  Y: [0, 0, 0, 1, 1],
  Z: [1, 0, 0, 0, 0.2],
  '0': [0.5, 0.5, 0.5, 0.5, 0.5],
  '1': [1, 0, 0, 0, 0.2],
  '2': [1, 1, 0, 0, 0.2],
  '3': [1, 1, 0, 0, 1],
  '4': [1, 1, 1, 1, 0.1],
  '5': [1, 1, 1, 1, 1],
  '6': [1, 1, 1, 0.3, 0.4],
  '7': [1, 1, 0.3, 1, 0.4],
  '8': [1, 0.3, 1, 1, 0.4],
  '9': [0.3, 1, 1, 1, 0.4],
  HELLO: [1, 1, 1, 1, 0.7],
  YES: [0, 0, 0, 0, 0.3],
  NO: [0.4, 0.4, 0, 0, 0.5],
  LOVE_YOU: [1, 0, 0, 1, 1],
  OK: [0.3, 1, 1, 1, 0.3],
  STOP: [1, 1, 1, 1, 1],
  THANK_YOU: [1, 1, 1, 1, 0.7],
  PLEASE: [1, 1, 1, 1, 0.7],
  SORRY: [0, 0, 0, 0, 0.3],
}

export default function SignVisualBadge({ label, displayText, category, signType }) {
  const posture = FINGER_POSTURES[label?.toUpperCase()] || [0.8, 0.8, 0.8, 0.8, 0.8]
  // Order: [index, middle, ring, pinky, thumb] -> render left to right thumb..pinky
  const [idx, mid, ring, pinky, thumb] = posture
  const bars = [
    { name: 'T', ext: thumb, x: 18, baseW: 9 },
    { name: 'I', ext: idx, x: 33, baseW: 9 },
    { name: 'M', ext: mid, x: 47, baseW: 9 },
    { name: 'R', ext: ring, x: 61, baseW: 9 },
    { name: 'P', ext: pinky, x: 75, baseW: 9 },
  ]

  return (
    <div className="relative flex items-center justify-between gap-4 rounded-2xl bg-gradient-to-br from-brand-50 via-white to-sky-50 border border-brand-100 p-4">
      <div>
        <span className="inline-block rounded-lg bg-brand-600 px-2.5 py-1 text-xs font-bold uppercase tracking-wide text-white">
          {category}
        </span>
        <div className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900">
          {displayText || label}
        </div>
        <p className="mt-1 text-[11px] font-medium text-slate-500">
          {signType === 'dynamic_note' ? 'Dynamic Motion Reference' : 'Static Handshape Pose'}
        </p>
      </div>

      {/* Stylized 5-finger extension schematic */}
      <svg
        viewBox="0 0 100 84"
        className="h-20 w-24 shrink-0"
        aria-label={`Hand posture diagram for ${displayText || label}`}
      >
        <rect x="24" y="48" width="56" height="28" rx="10" fill="#DBEAFE" stroke="#2563EB" strokeWidth="2" />
        {bars.map((b) => {
          const h = Math.max(10, Math.round(b.ext * 36))
          const y = 50 - h
          return (
            <g key={b.name}>
              <rect
                x={b.x}
                y={y}
                width={b.baseW}
                height={h}
                rx="4.5"
                fill={b.ext >= 0.75 ? '#2563EB' : b.ext >= 0.4 ? '#60A5FA' : '#CBD5E1'}
              />
              <circle
                cx={b.x + b.baseW / 2}
                cy={y + 4}
                r="2.2"
                fill="#FFFFFF"
              />
            </g>
          )
        })}
      </svg>
    </div>
  )
}

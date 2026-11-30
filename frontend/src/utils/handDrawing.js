/**
 * MediaPipe 21-point hand skeleton connections and canvas overlay renderer.
 */

export const HAND_CONNECTIONS = [
  [0, 1], [1, 2], [2, 3], [3, 4],       // Thumb
  [0, 5], [5, 6], [6, 7], [7, 8],       // Index
  [0, 9], [9, 10], [10, 11], [11, 12],  // Middle
  [0, 13], [13, 14], [14, 15], [15, 16],// Ring
  [0, 17], [17, 18], [18, 19], [19, 20],// Pinky
  [5, 9], [9, 13], [13, 17],            // Palm bridge
]

export function drawHandOverlay(canvas, landmarks, mirrored = true) {
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  ctx.clearRect(0, 0, canvas.width, canvas.height)
  if (!landmarks || landmarks.length !== 21) return

  const toCanvasPoint = (lm) => ({
    x: (mirrored ? 1 - lm.x : lm.x) * canvas.width,
    y: lm.y * canvas.height,
  })

  const pts = landmarks.map(toCanvasPoint)

  // Bone lines
  ctx.lineWidth = 3
  ctx.strokeStyle = '#38BDF8'
  ctx.lineCap = 'round'
  for (const [startIdx, endIdx] of HAND_CONNECTIONS) {
    const p1 = pts[startIdx]
    const p2 = pts[endIdx]
    ctx.beginPath()
    ctx.moveTo(p1.x, p1.y)
    ctx.lineTo(p2.x, p2.y)
    ctx.stroke()
  }

  // Joint keypoints
  pts.forEach((p, idx) => {
    const isTip = idx === 4 || idx === 8 || idx === 12 || idx === 16 || idx === 20
    ctx.beginPath()
    ctx.arc(p.x, p.y, isTip ? 5.5 : 4, 0, Math.PI * 2)
    ctx.fillStyle = idx === 0 ? '#1D4ED8' : isTip ? '#F59E0B' : '#FFFFFF'
    ctx.fill()
    ctx.lineWidth = 2
    ctx.strokeStyle = '#1D4ED8'
    ctx.stroke()
  })
}

export function getCameraErrorMessage(err) {
  if (!window.isSecureContext && window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1') {
    return 'Camera access requires HTTPS in deployed environments. Please open this app over HTTPS.'
  }
  const name = err?.name || ''
  if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
    return 'Camera permission was denied. Please allow webcam access in your browser address bar settings and try again.'
  }
  if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
    return 'No webcam device was found. Please connect a camera and retry.'
  }
  if (name === 'NotReadableError' || name === 'TrackStartError') {
    return 'Your webcam is currently in use by another application. Close other video apps and try again.'
  }
  return err?.message || 'Unable to access webcam. Please check browser permissions and hardware.'
}

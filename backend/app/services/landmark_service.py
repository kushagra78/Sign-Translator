"""
Shared hand landmark normalization and geometric helper utilities.

Both dataset preparation/training and live inference call `normalize_landmarks`
so that feature scaling and wrist-centering are strictly identical.
"""

from typing import Iterable, List, Sequence, Tuple
import math


def normalize_landmarks(
    landmarks: Sequence[Sequence[float]],
    image_width: int = 1,
    image_height: int = 1,
) -> List[float]:
    """
    Normalize 21 MediaPipe hand landmarks into a translation- and scale-invariant
    42-element vector [x0, y0, x1, y1, ..., x20, y20] in [-1, 1].

    Parameters
    ----------
    landmarks : Sequence of 21 items, each having at least (x, y) coordinates.
        If `image_width` and `image_height` > 1 are provided, normalized [0..1]
        MediaPipe coordinates are first projected into aspect-preserved pixel space
        before wrist-centering and max-abs scaling (matching Kazuhito00 / AkramOM606).
    """
    if len(landmarks) != 21:
        raise ValueError(f"Expected 21 hand landmarks, received {len(landmarks)}")

    pts: List[Tuple[float, float]] = []
    for lm in landmarks:
        x = float(lm[0]) * float(image_width)
        y = float(lm[1]) * float(image_height)
        pts.append((x, y))

    base_x, base_y = pts[0]
    relative: List[float] = []
    for x, y in pts:
        relative.append(x - base_x)
        relative.append(y - base_y)

    max_val = max((abs(v) for v in relative), default=0.0)
    if max_val < 1e-8:
        return [0.0] * 42

    return [v / max_val for v in relative]


def _dist2d(a: Sequence[float], b: Sequence[float]) -> float:
    return math.hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))


def classify_static_word_pose(landmarks: Sequence[Sequence[float]]) -> tuple[str, float] | None:
    """
    Lightweight geometric pose matcher for a small set of static emblem signs
    ('LOVE_YOU', 'STOP', 'YES', 'OK', 'NO', 'HELLO') used only when the user
    explicitly selects 'word' recognition mode.

    Note: Dynamic ASL signs (e.g., THANK_YOU, PLEASE, SORRY) require temporal
    video sequence models (LSTM/Transformer) and are intentionally NOT claimed
    as full dynamic translations here.
    """
    if len(landmarks) != 21:
        return None

    wrist = landmarks[0]
    palm_scale = max(_dist2d(wrist, landmarks[9]), 1e-5)

    # Finger extension ratios relative to wrist vs PIP joint
    index_ext = _dist2d(wrist, landmarks[8]) > _dist2d(wrist, landmarks[6]) * 1.12
    middle_ext = _dist2d(wrist, landmarks[12]) > _dist2d(wrist, landmarks[10]) * 1.12
    ring_ext = _dist2d(wrist, landmarks[16]) > _dist2d(wrist, landmarks[14]) * 1.12
    pinky_ext = _dist2d(wrist, landmarks[20]) > _dist2d(wrist, landmarks[18]) * 1.12

    thumb_out = _dist2d(landmarks[4], landmarks[17]) / palm_scale > 0.78
    thumb_index_touch = _dist2d(landmarks[4], landmarks[8]) / palm_scale < 0.34
    thumb_mid_touch = _dist2d(landmarks[4], landmarks[12]) / palm_scale < 0.42

    # I Love You (ILY): thumb + index + pinky extended, middle + ring curled
    if thumb_out and index_ext and not middle_ext and not ring_ext and pinky_ext:
        return ("LOVE_YOU", 0.91)

    # OK: thumb & index form a circle while middle, ring, pinky extended
    if thumb_index_touch and middle_ext and ring_ext and pinky_ext:
        return ("OK", 0.89)

    # NO: index + middle tips pinched near thumb, ring & pinky curled
    if thumb_index_touch and thumb_mid_touch and not ring_ext and not pinky_ext:
        return ("NO", 0.84)

    # YES: closed fist (all four fingers curled)
    if not index_ext and not middle_ext and not ring_ext and not pinky_ext:
        return ("YES", 0.82)

    # STOP vs HELLO: all four fingers extended; spread fingers -> STOP, tight fingers -> HELLO
    if index_ext and middle_ext and ring_ext and pinky_ext:
        finger_spread = _dist2d(landmarks[8], landmarks[20]) / palm_scale
        if finger_spread > 0.72 and thumb_out:
            return ("STOP", 0.86)
        return ("HELLO", 0.84)

    return None

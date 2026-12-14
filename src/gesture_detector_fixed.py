"""
gesture_detector_fixed.py  --  Study-specific gesture detector.

Changes from the original gesture_detector.py:
  1. SWIPE DIRECTION FIX: main.py flips the frame BEFORE tracking, so
     MediaPipe x-coords already match real-world direction. The original
     code assumed un-flipped coords and inverted swipe_left / swipe_right.
  2. DISABLED fist, thumbs_up, thumbs_down (irrelevant for study, caused
     false activations of Win+Shift+S and volume keys).
  3. ANTI-REPEAT for pinch: requires the pinch shape to break before it
     can fire again (prevents repeated F5 triggers while fingers are held).
  4. Only study-relevant gestures: swipe_right, swipe_left, open_palm, pinch.
"""

import time
import math
from typing import Optional

# ── Landmark indices ─────────────────────────────────────────────────────────
WRIST        = 0
THUMB_TIP    = 4
INDEX_MCP    = 5;  INDEX_PIP   = 6;  INDEX_TIP   = 8
MIDDLE_MCP   = 9;  MIDDLE_PIP  = 10; MIDDLE_TIP  = 12
RING_MCP     = 13; RING_PIP    = 14; RING_TIP    = 16
PINKY_MCP    = 17; PINKY_PIP   = 18; PINKY_TIP   = 20

# ── Thresholds ───────────────────────────────────────────────────────────────
COOLDOWN_S         = 0.8
SWIPE_WINDOW_S     = 0.6
SWIPE_MIN_DELTA_X  = 0.15
PINCH_THRESHOLD    = 0.08
PALM_HOLD_S        = 0.5
STATIC_THRESHOLD   = 0.03


class GestureDetector:
    def __init__(self) -> None:
        self._last_gesture_time: float = 0.0
        # Open palm state
        self._palm_hold_start: Optional[float] = None
        self._palm_fired_this_hold: bool = False
        # Pinch anti-repeat
        self._pinch_active: bool = False

    def detect(self, landmarks, position_history: list) -> Optional[str]:
        now = time.monotonic()
        cooldown_ok = (now - self._last_gesture_time) >= COOLDOWN_S

        # ── Pinch with anti-repeat ───────────────────────────────────────
        is_pinch = self._is_pinch(landmarks)
        if cooldown_ok and is_pinch and not self._pinch_active:
            self._pinch_active = True
            return self._fire("pinch", now)
        if not is_pinch:
            self._pinch_active = False          # re-arm when fingers separate

        # ── Open palm hold (stateful) ────────────────────────────────────
        gesture = self._check_open_palm(landmarks, position_history, now, cooldown_ok)
        if gesture:
            return gesture

        # ── Swipe (motion-based) ─────────────────────────────────────────
        if cooldown_ok:
            gesture = self._check_swipe(position_history, now)
            if gesture:
                return self._fire(gesture, now)

        return None

    def reset_palm_state(self) -> None:
        self._palm_hold_start = None
        self._palm_fired_this_hold = False
        self._pinch_active = False

    # ── Pinch ────────────────────────────────────────────────────────────────

    def _is_pinch(self, lm) -> bool:
        palm_size = _dist(lm[WRIST], lm[MIDDLE_MCP])
        if palm_size < 1e-6:
            return False
        return (_dist(lm[THUMB_TIP], lm[INDEX_TIP]) / palm_size) < PINCH_THRESHOLD

    # ── Open palm ────────────────────────────────────────────────────────────

    def _is_open_palm(self, lm) -> bool:
        return (
            lm[INDEX_TIP].y  < lm[INDEX_MCP].y  and
            lm[MIDDLE_TIP].y < lm[MIDDLE_MCP].y and
            lm[RING_TIP].y   < lm[RING_MCP].y   and
            lm[PINKY_TIP].y  < lm[PINKY_MCP].y
        )

    def _check_open_palm(self, lm, history, now, cooldown_ok):
        if not self._is_open_palm(lm):
            self._palm_hold_start = None
            self._palm_fired_this_hold = False
            return None
        if not self._is_hand_still(history, now):
            self._palm_hold_start = None
            self._palm_fired_this_hold = False
            return None
        if self._palm_hold_start is None:
            self._palm_hold_start = now
            return None
        if (now - self._palm_hold_start) >= PALM_HOLD_S and not self._palm_fired_this_hold and cooldown_ok:
            self._palm_fired_this_hold = True
            return self._fire("open_palm", now)
        return None

    def _is_hand_still(self, history, now):
        window = [e for e in history if now - e[0] <= PALM_HOLD_S]
        if len(window) < 2:
            return True
        xs = [e[1] for e in window]
        ys = [e[2] for e in window]
        travel = math.sqrt((max(xs) - min(xs))**2 + (max(ys) - min(ys))**2)
        return travel < STATIC_THRESHOLD

    # ── Swipe — FIXED DIRECTION ──────────────────────────────────────────────

    def _check_swipe(self, history, now):
        window = [e for e in history if now - e[0] <= SWIPE_WINDOW_S]
        if len(window) < 2:
            return None
        delta_x = window[-1][1] - window[0][1]

        # Empirically confirmed by the user: moving the hand to the RIGHT
        # (from the user's own point of view, facing the camera) produces
        # a DECREASING x in MediaPipe's coordinate space on this setup.
        if delta_x < -SWIPE_MIN_DELTA_X:
            return "swipe_right"
        if delta_x > SWIPE_MIN_DELTA_X:
            return "swipe_left"
        return None

    # ── Fire helper ──────────────────────────────────────────────────────────

    def _fire(self, gesture, now):
        self._last_gesture_time = now
        return gesture


def _dist(a, b):
    return math.sqrt((a.x - b.x)**2 + (a.y - b.y)**2)

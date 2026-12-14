"""
study.py  --  Controlled study runner: gesture vs keyboard presentation control.

Usage
-----
    python src/study.py --participant 1 --camera 0

Participant ID determines condition order (counterbalancing):
    Even IDs  ->  Gesture first, then Keyboard
    Odd  IDs  ->  Keyboard first, then Gesture

Operator controls (press in the slide window)
----------------------------------------------
    SPACE   Start next task
    E       Mark a false activation / recognition error
    Q       Abort study

Output (saved in data/ folder)
-------------------------------
    P{id}_{timestamp}_tasks.csv   one row per task
    P{id}_{timestamp}_events.csv  one row per event
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from hand_tracker import HandTracker
from gesture_detector_fixed import GestureDetector

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────
TOTAL_SLIDES       = 10
SLIDE_W, SLIDE_H   = 960, 720
CAM_W, CAM_H       = 400, 300
TASK_TIMEOUT_S      = 60
INTER_TASK_DELAY_S  = 2.0
FONT                = cv2.FONT_HERSHEY_SIMPLEX

# BGR colours for each slide
SLIDE_COLORS = [
    (185, 128, 41),   # 1  steel blue
    (96,  174, 39),   # 2  green
    (43,   57, 192),  # 3  red
    (173,  68, 142),  # 4  purple
    (18,  156, 243),  # 5  orange
    (133, 160, 22),   # 6  teal
    (60,   76, 231),  # 7  coral
    (94,   73, 52),   # 8  dark navy
    (113, 204, 46),   # 9  emerald
    (182,  89, 155),  # 10 amethyst
]

# Gesture -> logical action
GESTURE_ACTIONS = {
    "swipe_right": "next",
    "swipe_left":  "prev",
    "open_palm":   "pause",
    "pinch":       "pointer",   # logged but no slide effect
}

# ── Task lists (identical for every participant & condition) ─────────────────
PRACTICE_TASKS = [
    {"type": "navigate", "target": 3,  "instruction": "Navigate to Slide 3"},
    {"type": "navigate", "target": 7,  "instruction": "Navigate to Slide 7"},
]

TEST_TASKS = [
    {"type": "navigate", "target": 4,  "instruction": "Navigate to Slide 4"},
    {"type": "navigate", "target": 8,  "instruction": "Navigate to Slide 8"},
    {"type": "pause",    "target": 0,  "instruction": "Pause the presentation"},
    {"type": "navigate", "target": 2,  "instruction": "Navigate to Slide 2"},
    {"type": "navigate", "target": 9,  "instruction": "Navigate to Slide 9"},
    {"type": "pause",    "target": 0,  "instruction": "Pause the presentation"},
]


# ─────────────────────────────────────────────────────────────────────────────
# Logger
# ─────────────────────────────────────────────────────────────────────────────
class StudyLogger:
    def __init__(self, pid: int, out_dir: str = "data"):
        self.pid = pid
        Path(out_dir).mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        self._tf = open(Path(out_dir) / f"P{pid}_{ts}_tasks.csv", "w", newline="")
        self._tw = csv.writer(self._tf)
        self._tw.writerow([
            "participant_id", "condition", "condition_order", "block",
            "task_num", "task_type", "target_slide", "start_slide",
            "start_time", "end_time", "duration_ms", "success",
            "num_inputs", "num_correct", "num_wrong", "slides_visited",
        ])

        self._ef = open(Path(out_dir) / f"P{pid}_{ts}_events.csv", "w", newline="")
        self._ew = csv.writer(self._ef)
        self._ew.writerow([
            "participant_id", "condition", "block", "task_num",
            "timestamp", "elapsed_ms", "event_type", "detail",
        ])

        self.condition = ""
        self.cond_order = 0
        self.block = ""
        self.task_num = 0
        self._t0 = 0.0

        self.task_path = str(Path(out_dir) / f"P{pid}_{ts}_tasks.csv")
        self.event_path = str(Path(out_dir) / f"P{pid}_{ts}_events.csv")

    # -- context ---------------------------------------------------------
    def set_context(self, condition, cond_order, block, task_num):
        self.condition = condition
        self.cond_order = cond_order
        self.block = block
        self.task_num = task_num
        self._t0 = time.monotonic()

    # -- events ----------------------------------------------------------
    def log_event(self, etype, detail=""):
        elapsed = int((time.monotonic() - self._t0) * 1000)
        self._ew.writerow([
            self.pid, self.condition, self.block, self.task_num,
            datetime.now().isoformat(timespec="milliseconds"),
            elapsed, etype, detail,
        ])
        self._ef.flush()

    # -- task summary ----------------------------------------------------
    def log_task(self, task_type, target, start_slide, duration_ms,
                 success, n_in, n_ok, n_err, visited):
        now_iso = datetime.now().isoformat(timespec="milliseconds")
        self._tw.writerow([
            self.pid, self.condition, self.cond_order, self.block,
            self.task_num, task_type, target, start_slide,
            now_iso, "", duration_ms, int(success),
            n_in, n_ok, n_err, ";".join(str(s) for s in visited),
        ])
        self._tf.flush()

    def close(self):
        self._tf.close()
        self._ef.close()


# ─────────────────────────────────────────────────────────────────────────────
# Drawing helpers
# ─────────────────────────────────────────────────────────────────────────────
def _centered(frame, text, cx, cy, scale, color, thick=2):
    (tw, th), _ = cv2.getTextSize(text, FONT, scale, thick)
    cv2.putText(frame, text, (cx - tw // 2, cy + th // 2),
                FONT, scale, color, thick, cv2.LINE_AA)


def render_slide(slide_num, task="", status="", paused=False):
    if paused:
        f = np.zeros((SLIDE_H, SLIDE_W, 3), np.uint8)
        _centered(f, "PAUSED", SLIDE_W // 2, SLIDE_H // 2 - 20, 3.0, (255, 255, 255), 5)
        _centered(f, "(Screen Blanked)", SLIDE_W // 2, SLIDE_H // 2 + 60, 0.8, (180, 180, 180), 2)
    else:
        f = np.full((SLIDE_H, SLIDE_W, 3), SLIDE_COLORS[slide_num - 1], np.uint8)
        _centered(f, str(slide_num), SLIDE_W // 2, SLIDE_H // 2 + 20, 8.0, (255, 255, 255), 12)
        _centered(f, f"Slide {slide_num} of {TOTAL_SLIDES}",
                  SLIDE_W // 2, SLIDE_H - 50, 0.7, (220, 220, 220), 2)
    if task:
        cv2.rectangle(f, (0, 0), (SLIDE_W, 65), (30, 30, 30), -1)
        _centered(f, task, SLIDE_W // 2, 38, 0.85, (100, 255, 255), 2)
    if status:
        cv2.rectangle(f, (0, SLIDE_H - 32), (SLIDE_W, SLIDE_H), (30, 30, 30), -1)
        _centered(f, status, SLIDE_W // 2, SLIDE_H - 12, 0.5, (180, 180, 180), 1)
    return f


def msg_screen(win, line1, line2=""):
    """Show a message, wait for SPACE.  Returns False on quit."""
    f = np.zeros((SLIDE_H, SLIDE_W, 3), np.uint8)
    _centered(f, line1, SLIDE_W // 2, SLIDE_H // 2 - 40, 1.0, (255, 255, 255), 2)
    if line2:
        _centered(f, line2, SLIDE_W // 2, SLIDE_H // 2 + 20, 0.6, (180, 180, 180), 1)
    _centered(f, "Press SPACE to continue", SLIDE_W // 2, SLIDE_H - 50, 0.6, (100, 255, 100), 1)
    cv2.imshow(win, f)
    while True:
        k = cv2.waitKeyEx(100)
        if k == ord(" "):
            return True
        if k in (ord("q"), ord("Q"), 27):
            return False


# ─────────────────────────────────────────────────────────────────────────────
# Core: run one block of tasks
# ─────────────────────────────────────────────────────────────────────────────
def run_block(win, cond, cond_order, block, tasks, log, cam_idx):
    """Returns True on normal finish, False on operator quit."""

    cap = tracker = detector = None
    cam_win = "Study - Camera"

    if cond == "gesture":
        cap = cv2.VideoCapture(cam_idx)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        if not cap.isOpened():
            print("[ERROR] Cannot open camera.")
            return False
        tracker = HandTracker()
        detector = GestureDetector()
        cv2.namedWindow(cam_win, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(cam_win, CAM_W, CAM_H)

    cur_slide = 1
    paused = False

    def _cleanup():
        if cap:
            cap.release()
            tracker.release()
            cv2.destroyWindow(cam_win)

    def _pump_camera():
        """Read one camera frame, run detection, return gesture or None."""
        if not cap:
            return None
        ret, cf = cap.read()
        if not ret:
            return None
        cf = cv2.flip(cf, 1)
        lm, hp = tracker.process_frame(cf)
        gesture = None
        if lm is None:
            detector.reset_palm_state()
        else:
            gesture = detector.detect(lm, tracker.get_position_history())
            if hp:
                tracker.draw_landmarks(cf, hp)
        cv2.imshow(cam_win, cf)
        return gesture

    for ti, task in enumerate(tasks):
        tnum = ti + 1
        log.set_context(cond, cond_order, block, tnum)
        if paused:
            paused = False          # auto-resume from previous pause task
        if ti == 0:
            cur_slide = 1

        ttype = task["type"]
        target = task.get("target", 0)
        instr = task["instruction"]
        start_slide = cur_slide

        # -- wait for operator SPACE -----------------------------------------
        stat = f"Task {tnum}/{len(tasks)} | {cond.upper()} | SPACE to start"
        cv2.imshow(win, render_slide(cur_slide, instr, stat, paused))
        waiting = True
        while waiting:
            if cond == "gesture":
                _pump_camera()
            k = cv2.waitKeyEx(30)
            if k == ord(" "):
                waiting = False
            elif k in (ord("q"), ord("Q"), 27):
                _cleanup()
                return False

        log.log_event("TASK_START", instr)
        t_start = time.monotonic()
        n_in = n_ok = n_err = 0
        visited = [cur_slide]
        completed = False

        # -- task loop -------------------------------------------------------
        while not completed:
            elapsed = time.monotonic() - t_start
            if elapsed > TASK_TIMEOUT_S:
                log.log_event("TASK_TIMEOUT", f"{TASK_TIMEOUT_S}s")
                break

            action = None

            # gesture input
            if cond == "gesture":
                g = _pump_camera()
                if g:
                    a = GESTURE_ACTIONS.get(g)
                    if a and a != "pointer":
                        action = a
                    log.log_event("GESTURE_DETECTED", g)

            # keyboard / operator
            k = cv2.waitKeyEx(1)
            if cond == "keyboard":
                if k in (2555904, 0x270000):
                    action = "next"
                    log.log_event("KEY_PRESSED", "right")
                elif k in (2424832, 0x250000):
                    action = "prev"
                    log.log_event("KEY_PRESSED", "left")
                elif k in (ord("b"), ord("B")):
                    action = "pause"
                    log.log_event("KEY_PRESSED", "b")

            if k in (ord("e"), ord("E")):
                log.log_event("OPERATOR_ERROR_MARK")
            elif k in (ord("r"), ord("R")):
                # Operator fallback: force-resume if stuck in pause.
                # Not counted as a participant input/error — this is an
                # operator rescue action, not something the participant did.
                if paused:
                    paused = False
                    log.log_event("OPERATOR_FORCE_RESUME")
            elif k in (ord("q"), ord("Q"), 27):
                _cleanup()
                return False

            # apply action
            if action:
                n_in += 1
                prev = cur_slide
                if action == "next" and not paused and cur_slide < TOTAL_SLIDES:
                    cur_slide += 1
                    log.log_event("SLIDE_CHANGE", f"{prev}->{cur_slide}")
                elif action == "prev" and not paused and cur_slide > 1:
                    cur_slide -= 1
                    log.log_event("SLIDE_CHANGE", f"{prev}->{cur_slide}")
                elif action == "pause":
                    paused = not paused
                    log.log_event("PAUSE_TOGGLE", "paused" if paused else "resumed")

                if cur_slide not in visited:
                    visited.append(cur_slide)

                # correctness
                if ttype == "navigate":
                    if action == "pause":
                        n_err += 1
                    else:
                        d_old = abs(prev - target)
                        d_new = abs(cur_slide - target)
                        if d_new < d_old:
                            n_ok += 1
                        elif d_new > d_old:
                            n_err += 1
                        else:
                            n_ok += 1
                elif ttype == "pause":
                    if action == "pause" and paused:
                        n_ok += 1
                    else:
                        n_err += 1

                # completion check
                if ttype == "navigate" and cur_slide == target and not paused:
                    completed = True
                    log.log_event("TASK_COMPLETE", f"slide_{target}")
                elif ttype == "pause" and paused:
                    completed = True
                    log.log_event("TASK_COMPLETE", "paused")

            # update display
            el_str = f"{elapsed:.1f}s"
            stat = f"Task {tnum}/{len(tasks)} | {cond.upper()} | {el_str}"
            cv2.imshow(win, render_slide(cur_slide, instr, stat, paused))

        # -- task done -------------------------------------------------------
        dur = int((time.monotonic() - t_start) * 1000)
        ok = completed and (time.monotonic() - t_start) < TASK_TIMEOUT_S
        log.log_task(ttype, target, start_slide, dur, ok, n_in, n_ok, n_err, visited)

        tag = "DONE" if ok else "TIMEOUT"
        stat = f"Task {tnum} {tag} ({dur} ms)"
        cv2.imshow(win, render_slide(cur_slide, "", stat, paused))
        cv2.waitKey(int(INTER_TASK_DELAY_S * 1000))

    _cleanup()
    return True


# ─────────────────────────────────────────────────────────────────────────────
# Main study flow
# ─────────────────────────────────────────────────────────────────────────────
def run_study(pid, cam_idx):
    conditions = ["gesture", "keyboard"] if pid % 2 == 0 else ["keyboard", "gesture"]
    log = StudyLogger(pid)
    win = "Study - Presentation"

    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win, SLIDE_W, SLIDE_H)

    if not msg_screen(win, "Welcome to the Study",
                      f"Participant {pid}  |  Order: {conditions[0].upper()} first"):
        log.close(); cv2.destroyAllWindows(); return

    for ci, cond in enumerate(conditions):
        order = ci + 1
        if cond == "gesture":
            intro = "GESTURE CONDITION"
            detail = "Swipe Right = Next | Swipe Left = Prev | Open Palm (hold) = Pause"
        else:
            intro = "KEYBOARD CONDITION"
            detail = "Right Arrow = Next | Left Arrow = Prev | B = Pause"

        if not msg_screen(win, intro, detail):
            break

        # practice
        if not msg_screen(win, "PRACTICE ROUND", "2 practice tasks to get comfortable"):
            break
        if not run_block(win, cond, order, "practice", PRACTICE_TASKS, log, cam_idx):
            break
        if not msg_screen(win, "Practice done!", "Ready for the 10 test tasks?"):
            break

        # test
        if not run_block(win, cond, order, "test", TEST_TASKS, log, cam_idx):
            break

        # questionnaires
        msg_screen(win,
                   f"{cond.upper()} condition complete!",
                   "Please fill out the SUS and NASA-TLX forms now.")

    msg_screen(win, "Study Complete!",
               "Thank you! Please proceed to the short interview.")

    log.close()
    cv2.destroyAllWindows()
    print(f"\n[Study] Task log  -> {log.task_path}")
    print(f"[Study] Event log -> {log.event_path}")


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="HCI Study Runner")
    ap.add_argument("--participant", type=int, required=True, help="Participant ID (1-99)")
    ap.add_argument("--camera", type=int, default=0, help="Webcam index (default 0)")
    args = ap.parse_args()
    run_study(args.participant, args.camera)

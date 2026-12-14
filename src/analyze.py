"""
analyze.py  --  Descriptive analysis of study data.

Usage
-----
    python src/analyze.py                      # analyse all P*_tasks.csv in data/
    python src/analyze.py --data data/         # specify folder
    python src/analyze.py --sus sus_scores.csv # include SUS/TLX scores

Outputs (in data/ folder)
--------------------------
    summary_stats.csv       per-condition means and SDs
    per_participant.csv     per-participant condition summaries
    comparison_chart.png    bar chart: gesture vs keyboard
    learning_curve.png      task time across task number
"""

import argparse
import csv
import glob
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

# Try importing matplotlib; if missing, charts are skipped
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_PLT = True
except ImportError:
    HAS_PLT = False
    print("[WARN] matplotlib not found — charts will be skipped.")


def load_task_logs(data_dir):
    """Load all P*_tasks.csv files, return list of dicts."""
    rows = []
    for path in sorted(glob.glob(os.path.join(data_dir, "P*_tasks.csv"))):
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            for r in reader:
                r["duration_ms"] = int(r["duration_ms"])
                r["success"] = int(r["success"])
                r["num_inputs"] = int(r["num_inputs"])
                r["num_correct"] = int(r["num_correct"])
                r["num_wrong"] = int(r["num_wrong"])
                r["task_num"] = int(r["task_num"])
                rows.append(r)
    return rows


def load_event_logs(data_dir):
    """Load all P*_events.csv files."""
    rows = []
    for path in sorted(glob.glob(os.path.join(data_dir, "P*_events.csv"))):
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                rows.append(r)
    return rows


def load_questionnaire_scores(csv_path):
    """Load SUS and NASA-TLX scores from a manually-entered CSV.

    Expected columns:
        participant_id, condition, sus_score, tlx_mental, tlx_physical,
        tlx_temporal, tlx_performance, tlx_effort, tlx_frustration
    """
    rows = []
    if not os.path.isfile(csv_path):
        return rows
    with open(csv_path, newline="") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    return rows


# ─────────────────────────────────────────────────────────────────────────────
# Analysis
# ─────────────────────────────────────────────────────────────────────────────

def analyse(data_dir, sus_path=None):
    tasks = load_task_logs(data_dir)
    if not tasks:
        print("[ERROR] No task logs found in", data_dir)
        return

    # Filter to test block only
    test = [t for t in tasks if t["block"] == "test"]

    # ── Per-participant, per-condition summary ──────────────────────────────
    by_pid_cond = defaultdict(list)
    for t in test:
        by_pid_cond[(t["participant_id"], t["condition"])].append(t)

    pp_rows = []
    for (pid, cond), ts in sorted(by_pid_cond.items()):
        durs = [t["duration_ms"] for t in ts]
        succs = [t["success"] for t in ts]
        wrongs = [t["num_wrong"] for t in ts]
        inps = [t["num_inputs"] for t in ts]
        err_rate = sum(wrongs) / max(sum(inps), 1)
        pp_rows.append({
            "participant_id": pid,
            "condition": cond,
            "mean_duration_ms": int(np.mean(durs)),
            "sd_duration_ms": int(np.std(durs, ddof=1)) if len(durs) > 1 else 0,
            "success_rate": f"{np.mean(succs):.2f}",
            "error_rate": f"{err_rate:.3f}",
            "total_inputs": sum(inps),
            "total_errors": sum(wrongs),
            "n_tasks": len(ts),
        })

    pp_path = Path(data_dir) / "per_participant.csv"
    with open(pp_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=pp_rows[0].keys())
        w.writeheader()
        w.writerows(pp_rows)
    print(f"[OK] Per-participant stats -> {pp_path}")

    # ── Overall condition summary ──────────────────────────────────────────
    by_cond = defaultdict(list)
    for r in pp_rows:
        by_cond[r["condition"]].append(r)

    summary = []
    for cond in ["gesture", "keyboard"]:
        if cond not in by_cond:
            continue
        rs = by_cond[cond]
        durs = [r["mean_duration_ms"] for r in rs]
        errs = [float(r["error_rate"]) for r in rs]
        succs = [float(r["success_rate"]) for r in rs]
        summary.append({
            "condition": cond,
            "n_participants": len(rs),
            "mean_task_time_ms": int(np.mean(durs)),
            "sd_task_time_ms": int(np.std(durs, ddof=1)) if len(durs) > 1 else 0,
            "mean_success_rate": f"{np.mean(succs):.2f}",
            "mean_error_rate": f"{np.mean(errs):.3f}",
        })

    sum_path = Path(data_dir) / "summary_stats.csv"
    with open(sum_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=summary[0].keys())
        w.writeheader()
        w.writerows(summary)
    print(f"[OK] Summary stats -> {sum_path}")

    # ── Gesture recognition stats ──────────────────────────────────────────
    events = load_event_logs(data_dir)
    gesture_events = [e for e in events if e["event_type"] == "GESTURE_DETECTED" and e["block"] == "test"]
    operator_errors = [e for e in events if e["event_type"] == "OPERATOR_ERROR_MARK" and e["condition"] == "gesture"]
    total_gestures = len(gesture_events)
    total_op_errors = len(operator_errors)
    if total_gestures > 0:
        recognition_note = (
            f"Total gestures detected: {total_gestures}, "
            f"Operator-marked errors: {total_op_errors}, "
            f"Estimated accuracy: {(total_gestures - total_op_errors) / total_gestures:.1%}"
        )
    else:
        recognition_note = "No gesture events found."
    print(f"[OK] Recognition: {recognition_note}")

    # ── SUS / NASA-TLX (if provided) ───────────────────────────────────────
    if sus_path:
        q = load_questionnaire_scores(sus_path)
        if q:
            for cond in ["gesture", "keyboard"]:
                cq = [r for r in q if r["condition"] == cond]
                if not cq:
                    continue
                sus = [float(r["sus_score"]) for r in cq]
                tlx_fields = ["tlx_mental", "tlx_physical", "tlx_temporal",
                              "tlx_performance", "tlx_effort", "tlx_frustration"]
                tlx_raw = []
                for r in cq:
                    vals = [float(r[f]) for f in tlx_fields if r.get(f)]
                    if vals:
                        tlx_raw.append(np.mean(vals))
                print(f"  {cond.upper()}: SUS = {np.mean(sus):.1f} (SD {np.std(sus, ddof=1):.1f})"
                      + (f", NASA-TLX = {np.mean(tlx_raw):.1f}" if tlx_raw else ""))

    # ── Print summary table ────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print(f"{'Metric':<25} {'Gesture':>15} {'Keyboard':>15}")
    print("-" * 60)
    s = {r["condition"]: r for r in summary}
    for label, key in [
        ("Mean task time (ms)", "mean_task_time_ms"),
        ("SD task time (ms)", "sd_task_time_ms"),
        ("Success rate", "mean_success_rate"),
        ("Error rate", "mean_error_rate"),
    ]:
        g = s.get("gesture", {}).get(key, "-")
        k = s.get("keyboard", {}).get(key, "-")
        print(f"  {label:<23} {str(g):>15} {str(k):>15}")
    print("=" * 60)

    # ── Charts ─────────────────────────────────────────────────────────────
    if not HAS_PLT:
        return

    # 1. Comparison bar chart
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    conds = ["gesture", "keyboard"]
    colors = ["#3498db", "#2ecc71"]

    # Task time
    ax = axes[0]
    vals = [int(s.get(c, {}).get("mean_task_time_ms", 0)) for c in conds]
    sds  = [int(s.get(c, {}).get("sd_task_time_ms", 0)) for c in conds]
    ax.bar(conds, vals, yerr=sds, color=colors, capsize=5)
    ax.set_title("Mean Task Time (ms)")
    ax.set_ylabel("ms")

    # Success rate
    ax = axes[1]
    vals = [float(s.get(c, {}).get("mean_success_rate", 0)) for c in conds]
    ax.bar(conds, vals, color=colors)
    ax.set_title("Success Rate")
    ax.set_ylim(0, 1.1)

    # Error rate
    ax = axes[2]
    vals = [float(s.get(c, {}).get("mean_error_rate", 0)) for c in conds]
    ax.bar(conds, vals, color=colors)
    ax.set_title("Error Rate")

    fig.suptitle("Gesture vs Keyboard — Summary", fontsize=14)
    fig.tight_layout()
    chart_path = Path(data_dir) / "comparison_chart.png"
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)
    print(f"[OK] Chart -> {chart_path}")

    # 2. Learning curve (task time by task number)
    fig, ax = plt.subplots(figsize=(8, 4))
    for cond, color in zip(conds, colors):
        ct = [t for t in test if t["condition"] == cond]
        by_tn = defaultdict(list)
        for t in ct:
            by_tn[t["task_num"]].append(t["duration_ms"])
        tns = sorted(by_tn.keys())
        means = [np.mean(by_tn[n]) for n in tns]
        ax.plot(tns, means, "o-", color=color, label=cond.capitalize(), linewidth=2)
    ax.set_xlabel("Task Number")
    ax.set_ylabel("Mean Duration (ms)")
    ax.set_title("Learning Curve — Task Time by Task Number")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    lc_path = Path(data_dir) / "learning_curve.png"
    fig.savefig(lc_path, dpi=150)
    plt.close(fig)
    print(f"[OK] Learning curve -> {lc_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data", help="Folder with CSV logs")
    ap.add_argument("--sus", default=None, help="CSV with SUS/TLX scores")
    args = ap.parse_args()
    analyse(args.data, args.sus)

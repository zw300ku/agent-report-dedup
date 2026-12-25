#!/usr/bin/env python3
"""Decide whether a scheduled-agent report is worth notifying about.

Rule: notify on first occurrence, on any state change, and on recovery.
Suppress exact repeats, but count them and re-notify after a repeat
threshold so a persistent failure is never hidden forever.
Local only: reads/writes one JSON state file, no network.
"""
import argparse, hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path

def fingerprint(report):
    # Identity = job + status + reason + material facts. Timestamps and
    # wording of the message itself are deliberately excluded.
    core = {k: report.get(k) for k in ("job", "status", "reason", "facts")}
    raw = json.dumps(core, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]

def decide(state, report, repeat_threshold=8):
    job = report["job"]
    fp = fingerprint(report)
    prev = state.get(job)
    now = report.get("at") or datetime.now(timezone.utc).isoformat()
    if prev is None:
        entry = {"fingerprint": fp, "status": report["status"], "reason": report.get("reason"),
                 "streak": 1, "first_seen": now, "last_seen": now, "last_notified_streak": 1}
        state[job] = entry
        return {"notify": True, "why": "first", "streak": 1}
    if prev["fingerprint"] != fp:
        recovered = prev["status"] != "ok" and report["status"] == "ok"
        entry = {"fingerprint": fp, "status": report["status"], "reason": report.get("reason"),
                 "streak": 1, "first_seen": now, "last_seen": now, "last_notified_streak": 1,
                 "previous_status": prev["status"], "previous_streak": prev["streak"]}
        state[job] = entry
        return {"notify": True, "why": "recovered" if recovered else "changed", "streak": 1,
                "previous_streak": prev["streak"]}
    prev["streak"] += 1
    prev["last_seen"] = now
    since = prev["streak"] - prev.get("last_notified_streak", 1)
    if since >= repeat_threshold:
        prev["last_notified_streak"] = prev["streak"]
        return {"notify": True, "why": "still_failing", "streak": prev["streak"]}
    return {"notify": False, "why": "repeat_suppressed", "streak": prev["streak"]}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True, help="JSON state file (created if missing)")
    ap.add_argument("--job", required=True)
    ap.add_argument("--status", required=True, choices=["ok", "failed", "blocked", "no_op"])
    ap.add_argument("--reason", default="")
    ap.add_argument("--facts", default="{}", help='material facts as JSON, e.g. {"queue_remaining":5}')
    ap.add_argument("--repeat-threshold", type=int, default=8)
    a = ap.parse_args()
    p = Path(a.state)
    state = json.loads(p.read_text()) if p.exists() else {}
    report = {"job": a.job, "status": a.status, "reason": a.reason,
              "facts": json.loads(a.facts)}
    result = decide(state, report, a.repeat_threshold)
    p.write_text(json.dumps(state, ensure_ascii=False, indent=2))
    print(json.dumps(result, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())

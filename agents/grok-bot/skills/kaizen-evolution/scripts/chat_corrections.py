#!/usr/bin/env python3
"""Print corrections and failures from runs/<slug>/history.jsonl (stdlib, read-only scan,
append-aware cutoff, staged draft Dec 21 2026).

Change vs the live script (skills/kaizen-evolution/scripts/chat_corrections.py): instead of
printing every corrected line ever written, this remembers the last line number read per
bot in a state file and prints only what was appended after it. A date cutoff would miss
late-logged lines (backfill lines carry their original ts), and the history files are
append-only, so line numbers are the safe cutoff.

Usage:
  chat_corrections.py [--history ROOT] [--state FILE] [--update]
  chat_corrections.py --commit STATEFILE
    --state FILE  where to keep {slug: lines_read}; default ROOT/runs/kaizen/scan-state.json
    --update      write the new counts to the state file after printing (dry-run without it)
    --pending     also write the SCAN-TIME counts to STATEFILE.pending (never to the state
                  file itself); a later --commit promotes that file, so lines appended
                  between the scan and the commit are printed again next run, never skipped
    --commit F    promote F.pending to F (the kaizen note must be written and read back
                  first); fails if no pending file exists

Safety rules:
  - A file shorter than the remembered count means it was rewritten or truncated:
    print the WHOLE file and prefix the entry with a warning.
  - A bot not in the state file: print the whole file (first run) and mark it "first".
"""
import glob, json, os, sys

NONE = {"", "none", "n/a", "none."}
APPROVAL = __import__("re").compile(
    r"^\W*(yes|yep|approved?|approve|sounds good|go ahead|ok(ay)?[,.! ]|do it|push forward|go for it)",
    __import__("re").I,
)


def is_correction(d):
    fb = str(d.get("user_feedback", "") or "").strip()
    return d.get("status") in ("corrected", "failed") or (
        fb and fb.lower() not in NONE and not APPROVAL.match(fb)
    )


def load_state(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def main():
    if "--commit" in sys.argv:
        statefile = sys.argv[sys.argv.index("--commit") + 1]
        pending = statefile + ".pending"
        if not os.path.exists(pending):
            print("REJECT: no pending file %s" % pending, file=sys.stderr)
            sys.exit(2)
        os.replace(pending, statefile)
        print("COMMITTED %s" % statefile, file=sys.stderr)
        return
    root = sys.argv[sys.argv.index("--history") + 1] if "--history" in sys.argv else "runs/"
    default_state = os.path.join(root, "kaizen", "scan-state.json")
    state_path = sys.argv[sys.argv.index("--state") + 1] if "--state" in sys.argv else default_state
    update = "--update" in sys.argv
    pending = "--pending" in sys.argv
    state = load_state(state_path)
    new_state = {}

    for path in sorted(glob.glob(os.path.join(root, "*", "history.jsonl"))):
        slug = os.path.basename(os.path.dirname(path))
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
        total = len(lines)
        known = state.get(slug)
        new_state[slug] = total
        if known is None:
            start, note = 0, "first"
        elif total < known:
            start, note = 0, "WARNING file shrank from %d to %d lines; printing whole file" % (known, total)
        else:
            start, note = known, "new"
        if note != "new":
            print(json.dumps({"bot": slug, "scan": note}, ensure_ascii=False))
        for n, raw in enumerate(lines[start:], start + 1):
            try:
                d = json.loads(raw)
            except ValueError:
                continue
            if is_correction(d):
                fb = str(d.get("user_feedback", "") or "").strip()
                out = {"bot": slug, "line": n, "ts": d.get("ts"), "status": d.get("status"),
                       "feedback": fb[:200], "task": str(d.get("task", ""))[:120], "scan": note}
                print(json.dumps(out, ensure_ascii=False))

    if update:
        os.makedirs(os.path.dirname(state_path), exist_ok=True)
        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump(new_state, fh, indent=1, sort_keys=True)
        print("STATE_UPDATED %s" % state_path, file=sys.stderr)
    elif pending:
        # Scan-time counts only, to a side file; --commit promotes them after the
        # kaizen note is written and read back. Lines appended in between stay
        # unreviewed for the next run, so nothing is skipped.
        os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
        with open(state_path + ".pending", "w", encoding="utf-8") as fh:
            json.dump(new_state, fh, indent=1, sort_keys=True)
        print("PENDING_WRITTEN %s.pending" % state_path, file=sys.stderr)


if __name__ == "__main__":
    main()

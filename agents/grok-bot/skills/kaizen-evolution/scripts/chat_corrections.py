#!/usr/bin/env python3
"""Print corrections and failures from runs/<slug>/history.jsonl (stdlib, read-only)."""
import glob, json, os, re, sys

NONE = {"", "none", "n/a", "none."}
# Feedback that records a yes is an approval, not a correction.
APPROVAL = re.compile(r"^\W*(yes|yep|approved?|approve|sounds good|go ahead|ok(ay)?[,.! ]|do it|push forward|go for it)", re.I)


def lines(root):
    for path in sorted(glob.glob(os.path.join(root, "*", "history.jsonl"))):
        slug = os.path.basename(os.path.dirname(path))
        with open(path, encoding="utf-8", errors="replace") as fh:
            for n, raw in enumerate(fh, 1):
                try:
                    d = json.loads(raw)
                except ValueError:
                    continue
                    continue
                fb = str(d.get("user_feedback", "") or "").strip()
                is_corr = d.get("status") in ("corrected", "failed") or (fb and fb.lower() not in NONE and not APPROVAL.match(fb))
                if is_corr:
                    yield {"bot": slug, "line": n, "ts": d.get("ts"), "status": d.get("status"),
                           "feedback": fb[:200], "task": str(d.get("task", ""))[:120]}


if __name__ == "__main__":
    root = sys.argv[sys.argv.index("--history") + 1] if "--history" in sys.argv else "runs/"
    for r in lines(root):
        print(json.dumps(r, ensure_ascii=False))

#!/usr/bin/env python3
"""Mechanical call metrics from a Plaud transcript block (stdlib only).

Input: the JSON returned by plaud get_transcript (block "transaction"), saved
to a file. Rep-percentage counts are by talk time; questions and price/budget
mentions are keyword counts and are marked as such. Judgement items
(objection handling, agreed next step) are scored by the person reading.
"""
import json, re, sys

Q = re.compile(r"\?\s*$")
OBJ = re.compile(r"\b(price|pricing|budget|cost|expensive|afford|already have|another "
                 r"vendor|current provider|not sure|think about it|too fast|cheaper|"
                 r"we do it in[- ]house|\$\s?\d)", re.I)
NEXT = re.compile(r"\b(follow(?: up)?|send (?:you|it)|I'?ll send|we'?ll send|next step|"
                  r"schedule|put (?:a|the) proposal|quote|scope|by (?:monday|tuesday|"
                  r"wednesday|thursday|friday|next week|end of))", re.I)


def metrics(doc, rep):
    segs = [s for s in doc.get("segments", []) if s.get("content")]
    talk, words, qs = {}, {}, {}
    for s in segs:
        sp = s.get("speaker", "?")
        talk[sp] = talk.get(sp, 0) + (s["end_time"] - s["start_time"])
        words[sp] = words.get(sp, 0) + len(s["content"].split())
        qs[sp] = qs.get(sp, 0) + (1 if Q.search(s["content"].strip()) else 0)
    total = sum(talk.values()) or 1
    rep_ms = talk.get(rep, 0)
    last = [s for s in segs if s.get("speaker") != rep][-4:]
    return {
        "segments": len(segs),
        "speakers": {k: round(100.0 * v / total) for k, v in talk.items()},
        "rep_talk_pct": round(100.0 * rep_ms / total),
        "rep_questions": qs.get(rep, 0),
        "other_questions": sum(v for k, v in qs.items() if k != rep),
        "price_budget_mentions_rep": sum(1 for s in segs if s.get("speaker") == rep and OBJ.search(s["content"])),
        "price_budget_mentions_other": sum(1 for s in segs if s.get("speaker") != rep and OBJ.search(s["content"])),
        "next_step_keyword_hits": sum(1 for s in segs if NEXT.search(s["content"])),
        "closing_lines_other": [s["content"][:200] for s in last],
    }


if __name__ == "__main__":
    doc = json.load(open(sys.argv[1]))
    print(json.dumps(metrics(doc, sys.argv[2]), indent=2))

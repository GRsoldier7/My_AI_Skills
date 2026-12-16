#!/usr/bin/env python3
"""Compare two folders of screenshots by file name and save each changed pair as one picture.

  compare_shots.py BEFORE AFTER --out PAIRS [--expect home-1440-0,home-390-0] [--blind KEY.json]

Needs Pillow. A shot that is missing, damaged or a different size is UNVERIFIED, never a pass.
"""
import argparse, json, random, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw


def load(path):
    if not path.is_file():
        return None, "missing"
    try:
        with Image.open(path) as im:
            return im.convert("RGB"), None
    except Exception as err:
        return None, f"cannot be read ({type(err).__name__})"


def changed_share(a, b):
    """Percent of pixels that differ by more than a rounding error, and the area they sit in."""
    mask = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > 6 else 0)
    return 100 * mask.histogram()[255] / (a.width * a.height), mask.getbbox()


def pair(a, b, names):
    beside, gap, bar = a.width <= 800, 24, 28
    w, h = (a.width * 2 + gap, a.height + bar) if beside else (a.width, (a.height + bar) * 2)
    sheet = Image.new("RGB", (w, h), "#777777")
    draw = ImageDraw.Draw(sheet)
    for i, (im, label) in enumerate(zip((a, b), names)):
        x, y = (i * (a.width + gap), 0) if beside else (0, i * (a.height + bar))
        draw.text((x + 8, y + 7), label, fill="white")
        sheet.paste(im, (x, y + bar))
    return sheet


def compare(before, after, out, expect=(), blind=None, rng=random):
    before, after, out = Path(before), Path(after), Path(out)
    found = {p.stem for d in (before, after) if d.is_dir() for p in d.glob("*.png")}
    rows, key = [], {}
    for name in sorted(found | set(expect)):
        (a, why_a), (b, why_b) = load(before / f"{name}.png"), load(after / f"{name}.png")
        if why_a or why_b:
            rows.append((name, "UNVERIFIED", "; ".join(f"{k} {v}" for k, v in (("before", why_a), ("after", why_b)) if v)))
        elif a.size != b.size:
            rows.append((name, "UNVERIFIED", f"different sizes: {a.width}x{a.height} and {b.width}x{b.height}"))
        else:
            share, area = changed_share(a, b)
            if share < 0.01:
                rows.append((name, "NO CHANGE", ""))
                continue
            rows.append((name, "CHANGED", f"{share:.1f}% of the picture, inside x {area[0]} to {area[2]}, y {area[1]} to {area[3]}"))
            out.mkdir(parents=True, exist_ok=True)
            if blind:
                swap = rng.random() < 0.5
                key[name] = "A" if swap else "B"
                pair(*((b, a) if swap else (a, b)), ("A", "B")).save(out / f"{name}.png")
            else:
                pair(a, b, ("Before", "After")).save(out / f"{name}.png")
    if blind:
        Path(blind).write_text(json.dumps({"the_new_version_is": key}, indent=1))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("before"), ap.add_argument("after"), ap.add_argument("--out", required=True)
    ap.add_argument("--expect", default="", help="shot names that must exist, with commas between")
    ap.add_argument("--blind", metavar="KEY", help="label the pairs A and B in random order; write the answer to KEY")
    a = ap.parse_args()
    if a.blind and Path(a.out).resolve() in Path(a.blind).resolve().parents:
        ap.error("keep the key outside the pairs folder, so the reviewer does not see it")
    rows = compare(a.before, a.after, a.out, [n for n in a.expect.split(",") if n], a.blind)
    if not rows:
        print("UNVERIFIED: no screenshots found in either folder")
        return 1
    for name, state, note in rows:
        print(f"{state:<11}{name}" + (f"  {note}" if note else ""))
    count = {s: sum(r[1] == s for r in rows) for s in ("CHANGED", "NO CHANGE", "UNVERIFIED")}
    print(f"\n{count['CHANGED']} changed, {count['NO CHANGE']} without a change, {count['UNVERIFIED']} unverified")
    return 1 if count["UNVERIFIED"] else 0


if __name__ == "__main__":
    sys.exit(main())

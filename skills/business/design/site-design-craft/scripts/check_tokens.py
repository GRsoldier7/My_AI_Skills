#!/usr/bin/env python3
"""Check a design token file and, with --css, write it out as CSS variables.

  check_tokens.py tokens.json [--css tokens.css]

Checks: every colour can be read, every stated pair has enough contrast, every colour has a use,
and the type sizes form clear steps. Standard library only. Exit code 1 when something fails.
See assets/tokens.example.json for the form.
"""
import argparse, json, math, re, sys
from pathlib import Path

NEED = {"text": 4.5, "large": 3.0, "ui": 3.0, "decor": 0.0}  # large: 24px and up, or 18.66px bold. ui: icons, input borders, focus rings.
NARROW, WIDE = 360, 1280  # screen widths at which a size reaches its smallest and largest value


def linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def parse(value):
    """Return (linear red, green, blue), and whether a normal screen can show the colour."""
    v = value.strip().lower()
    if m := re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", v):
        h = m[1] if len(m[1]) == 6 else "".join(c * 2 for c in m[1])
        return tuple(linear(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)), True
    if m := re.fullmatch(r"oklch\(\s*([\d.]+)(%?)\s+([\d.]+)\s+([\d.]+)(?:deg)?\s*\)", v):
        light, chroma, hue = float(m[1]) / (100 if m[2] else 1), float(m[3]), math.radians(float(m[4]))
        if light > 1:
            raise ValueError("lightness must be 0 to 1, or a percentage")
        a, b = chroma * math.cos(hue), chroma * math.sin(hue)
        l, m_, s = ((light + x * a + y * b) ** 3 for x, y in ((0.3963377774, 0.2158037573), (-0.1055613458, -0.0638541728), (-0.0894841775, -1.2914855480)))
        rgb = (4.0767416621 * l - 3.3077115913 * m_ + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m_ - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m_ + 1.7076147010 * s)
        return tuple(min(1, max(0, c)) for c in rgb), all(-0.002 <= c <= 1.002 for c in rgb)
    raise ValueError("use #rrggbb or oklch(0.62 0.15 40)")


def contrast(a, b):
    x, y = sorted((0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] for c in (a, b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def fluid(low, high):
    """A size that grows with the screen. Uses rem, so it still follows the reader's own text size."""
    if low == high:
        return f"{low / 16:g}rem"
    slope = (high - low) / (WIDE - NARROW)
    return f"clamp({low / 16:g}rem, {(low - slope * NARROW) / 16:.4g}rem + {slope * 100:.4g}vw, {high / 16:g}rem)"


def check(data):
    fails, warns, notes, seen = [], [], [], {}
    for name, value in data.get("colors", {}).items():
        try:
            seen[name], shown = parse(value)
            if not shown:
                warns.append(f"colour {name}: {value} is outside what a normal screen shows; lower the middle number")
        except (ValueError, AttributeError) as err:
            fails.append(f"colour {name}: {value!r} cannot be read ({err})")
    if not seen:
        fails.append("no colours found")
    used = set()
    for row in data.get("pairs", []):
        if len(row) != 3 or row[2] not in NEED:
            fails.append(f"pair {row}: write [front, back, use], where use is one of {', '.join(NEED)}")
            continue
        front, back, use = row
        used |= {front, back}
        if unknown := [c for c in (front, back) if c not in data.get("colors", {})]:
            fails.append(f"pair {front} on {back}: no colour named {', '.join(unknown)}")
        elif front in seen and back in seen:
            got = contrast(seen[front], seen[back])
            line = f"{front} on {back} ({use}): {math.floor(got * 100) / 100:.2f}:1, needs {NEED[use]:g}:1"
            (notes if got >= NEED[use] else fails).append(line)
    if not any(len(r) == 3 and r[2] == "text" for r in data.get("pairs", [])):
        fails.append("no text pair listed, so contrast is not checked")
    warns += [f"colour {name} is in no pair: give it a job or remove it" for name in seen if name not in used]

    roles, families, weights = data.get("type", {}), set(), set()
    if "body" not in roles:
        fails.append("type: no body role")
    sizes = []
    for role, t in roles.items():
        try:
            low, high = t["min"], t["max"]
            families.add(str(t["family"]).split(",")[0].strip(" \"'")), weights.add(t["weight"])
            sizes.append((high, role))
            if low > high:
                fails.append(f"type {role}: min {low} is larger than max {high}")
            elif high > low * 2.5:
                warns.append(f"type {role}: grows more than 2.5 times, so browser zoom cannot double it")
            if role == "body" and low < 16:
                fails.append(f"type body: {low}px on a phone; use 16 or more")
            elif low < 12:
                warns.append(f"type {role}: {low}px is hard to read")
        except (KeyError, TypeError) as err:
            fails.append(f"type {role}: needs family, weight, min and max in px ({err})")
    sizes.sort(reverse=True)
    for (a, ra), (b, rb) in zip(sizes, sizes[1:]):
        if a != b and a / b < 1.12:
            warns.append(f"type {ra} ({a}px) and {rb} ({b}px) are too close to look like two levels")
    if len(families) > 2:
        warns.append(f"{len(families)} font families: {', '.join(sorted(families))}")
    if len(weights) > 4:
        warns.append(f"{len(weights)} font weights; each one is a download")
    return fails, warns, notes


def to_css(data):
    out = [":root {"] + [f"  --{k}: {v};" for k, v in data["colors"].items()]
    for role, t in data["type"].items():
        out += [f"  --font-{role}: {t['family']};", f"  --size-{role}: {fluid(t['min'], t['max'])};", f"  --weight-{role}: {t['weight']};", f"  --line-{role}: {t.get('line', 1.5)};"]
        if "tracking" in t:
            out.append(f"  --tracking-{role}: {t['tracking']};")
    out += [f"  --space-{i}: {v / 16:g}rem;" for i, v in enumerate(data.get("space", []), 1)]
    return "\n".join(out + [f"  --{k}: {v};" for k, v in data.get("other", {}).items()] + ["}", ""])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tokens"), ap.add_argument("--css", help="write the CSS variables here when all checks pass")
    a = ap.parse_args()
    try:
        data = json.loads(Path(a.tokens).read_text())
        if not isinstance(data, dict):
            raise ValueError("the file must hold one object with colors, pairs and type")
    except (OSError, ValueError) as err:
        print(f"FAIL  {a.tokens}: {err}")
        return 1
    fails, warns, notes = check(data)
    for word, rows in (("FAIL", fails), ("LOOK", warns), ("ok", notes)):
        for row in rows:
            print(f"{word:<5} {row}")
    print(f"\n{len(fails)} failed, {len(warns)} to look at, {len(notes)} pairs fine")
    if a.css and not fails:
        Path(a.css).write_text(to_css(data))
        print(f"wrote {a.css}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

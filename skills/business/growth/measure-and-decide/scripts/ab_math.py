#!/usr/bin/env python3
"""Numbers for an A/B test decision. Plain Python 3, no network, nothing to install.

  size     visitors needed per version, and weeks
  verdict  TEST or NOT TESTABLE at this traffic, and what would be detectable
  split    did visitors divide the way they should have?
  result   difference between two versions, with an honest range

Exit codes: 0 answered, 1 the traffic split is broken, 2 bad input.
"""
import argparse
import json
import math
import re
import sys
from statistics import NormalDist

MIN_WEEKS = 2          # two full weeks, so every weekday counts at least twice
LONG_WEEKS = 8         # past this, season and returning visitors blur the answer
SPLIT_LIMIT = 0.001    # a split this unlikely means something is broken
SMALL_CELL = 10        # fewer expected than this in any group: use the exact test
MAX_COUNT = 10**9
MAX_WEEKS = 520
_N = NormalDist()


class BadInput(ValueError):
    """The question cannot be answered as asked."""


# ---------- reading input ----------

def parse_share(text, what):
    """'6%' or '0.06' gives 0.06. A bare '6' is refused, because it is a guess."""
    raw = str(text).strip()
    match = re.fullmatch(r"(\d+(?:\.\d+)?|\.\d+)\s*(%?)", raw, re.ASCII)
    if not match or len(raw) > 30:
        raise BadInput(f"{what}: cannot read {raw[:30]!r}. Write it as 6% or 0.06.")
    number = float(match.group(1))
    if match.group(2):
        return number / 100
    if number >= 1:
        raise BadInput(f"{what}: {raw} is unclear. Write {raw}% or a decimal such as 0.06.")
    return number


def parse_count(text, what, least=0):
    """'1400' or '1,400' gives 1400."""
    raw = str(text).strip()
    if not re.fullmatch(r"\d{1,12}|\d{1,3}(,\d{3}){1,3}", raw, re.ASCII):
        raise BadInput(f"{what}: {raw[:30]!r} is not a whole number of 0 or more.")
    number = int(raw.replace(",", ""))
    if number < least:
        raise BadInput(f"{what}: must be at least {least}.")
    if number > MAX_COUNT:
        raise BadInput(f"{what}: {number} is too large to be a visitor count here.")
    return number


def parse_pair(text, what):
    """'716/17990' gives (716, 17990): conversions / visitors."""
    parts = str(text).split("/")
    if len(parts) != 2:
        raise BadInput(f"{what}: write conversions/visitors, for example 716/17990.")
    hits = parse_count(parts[0], f"{what} conversions")
    seen = parse_count(parts[1], f"{what} visitors", least=1)
    if hits > seen:
        raise BadInput(f"{what}: {hits} conversions from {seen} visitors is impossible. "
                       "Count each visitor once.")
    return hits, seen


def check_rate(rate, allow_zero=False):
    if rate == 0 and allow_zero:
        return
    if rate == 0:
        raise BadInput("rate: a rate of 0 has no lift to size. Use `verdict` or count for longer.")
    if not 0.00001 <= rate < 1:
        raise BadInput("rate: must be from 0.001% up to, but not including, 100%.")


def check_lift(lift):
    if lift < 0.001:
        raise BadInput("lift: must be at least 0.1%.")


def check_levels(alpha, power):
    if not 0.001 <= alpha <= 0.2:
        raise BadInput("alpha: must be between 0.001 and 0.2.")
    if not 0.5 <= power <= 0.99:
        raise BadInput("power: must be between 50% and 99%.")


# ---------- the maths ----------

def sample_size(rate, lift, alpha=0.05, power=0.80):
    """Visitors per version for a two-sided test. A negative lift is a drop."""
    other = rate * (1 + lift)
    if not 0 <= other < 1:
        raise BadInput(f"a change of {lift:+.0%} on a rate of {rate:.2%} leaves the range 0 to 100%.")
    middle = (rate + other) / 2
    z_alpha = _N.inv_cdf(1 - alpha / 2)
    z_power = _N.inv_cdf(power)
    top = (z_alpha * math.sqrt(2 * middle * (1 - middle))
           + z_power * math.sqrt(rate * (1 - rate) + other * (1 - other)))
    return max(2, math.ceil((top / (other - rate)) ** 2))


def weeks_needed(per_version, weekly_visitors):
    if weekly_visitors <= 0:
        return None
    return max(MIN_WEEKS, -(-2 * per_version // weekly_visitors))


def detectable_lift(rate, per_version, alpha=0.05, power=0.80):
    """Smallest relative lift this many visitors per version can find, or None."""
    if rate <= 0 or per_version < 2:
        return None
    high = (1 - 1e-9) / rate - 1
    if high <= 0.001 or sample_size(rate, high, alpha, power) > per_version:
        return None
    low = 0.0
    for _ in range(200):
        middle = (low + high) / 2
        if middle <= 1e-7 or sample_size(rate, middle, alpha, power) > per_version:
            low = middle
        else:
            high = middle
        if high - low < 1e-9:
            break
    return high


def split_check(a, b, share=0.5):
    """Chance of a split at least this uneven when the split works as planned."""
    total = a + b
    if total <= 0:
        raise BadInput("split: no visitors in either version.")
    if not 0 < share < 1:
        raise BadInput("share: must be above 0% and below 100%.")
    want_a, want_b = total * share, total * (1 - share)
    chi = (a - want_a) ** 2 / want_a + (b - want_b) ** 2 / want_b
    p = math.erfc(math.sqrt(chi / 2))
    return {"a": a, "b": b, "share_a": a / total, "planned_share_a": share, "p_value": p,
            "broken": p < SPLIT_LIMIT, "small": min(want_a, want_b) < SMALL_CELL}


def wilson(hits, seen, z):
    """Range for one rate. Stays sensible at 0 and at 100%."""
    rate = hits / seen
    extra = z * z / seen
    centre = (rate + extra / 2) / (1 + extra)
    half = z * math.sqrt(rate * (1 - rate) / seen + extra / (4 * seen)) / (1 + extra)
    low = 0.0 if hits == 0 else max(0.0, centre - half)
    high = 1.0 if hits == seen else min(1.0, centre + half)
    return low, high


def newcombe(a, na, b, nb, alpha=0.05):
    """Range for rate B minus rate A, built from two Wilson ranges."""
    z = _N.inv_cdf(1 - alpha / 2)
    pa, pb = a / na, b / nb
    la, ua = wilson(a, na, z)
    lb, ub = wilson(b, nb, z)
    return (pb - pa - math.hypot(pb - lb, ua - pa), pb - pa + math.hypot(ub - pb, pa - la))


def _log_choose(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def midp_test(a, na, b, nb):
    """Two-sided Fisher test with half weight on the observed table."""
    hits, total = a + b, na + nb
    first, last = max(0, hits - nb), min(hits, na)
    if first == last:  # only one outcome was possible, so it says nothing
        return 1.0
    base = _log_choose(total, hits)
    seen = math.exp(_log_choose(na, a) + _log_choose(nb, b) - base)
    p = -seen / 2
    for k in range(first, last + 1):
        chance = math.exp(_log_choose(na, k) + _log_choose(nb, hits - k) - base)
        if chance <= seen * (1 + 1e-7):
            p += chance
    return min(1.0, max(0.0, p))


def z_test(a, na, b, nb):
    pooled = (a + b) / (na + nb)
    spread = math.sqrt(pooled * (1 - pooled) * (1 / na + 1 / nb))
    if spread == 0:
        return 1.0
    return math.erfc(abs(b / nb - a / na) / spread / math.sqrt(2))


def compare(a, na, b, nb, alpha=0.05):
    if na < 1 or nb < 1:
        raise BadInput("each version needs at least one visitor.")
    if not (0 <= a <= na and 0 <= b <= nb):
        raise BadInput("conversions must lie between 0 and the number of visitors.")
    hits, total = a + b, na + nb
    least_expected = min(na, nb) * min(hits, total - hits) / total
    small = least_expected < SMALL_CELL
    p = midp_test(a, na, b, nb) if small else z_test(a, na, b, nb)
    low, high = newcombe(a, na, b, nb, alpha)
    pa, pb = a / na, b / nb
    reading = "no clear difference"
    if p < alpha and low > 0:
        reading = "B is higher"
    elif p < alpha and high < 0:
        reading = "A is higher"
    return {"rate_a": pa, "rate_b": pb, "difference": pb - pa, "low": low, "high": high,
            "relative": (pb / pa - 1) if pa > 0 else None, "p_value": p,
            "test": "exact, mid-p" if small else "normal", "small_counts": small,
            "reading": reading}


def _binomial_tail(k, n, p):
    """Chance of k or fewer, summed downwards until nothing is left to add."""
    if k < 0:
        return 0.0
    total = 0.0
    for i in range(min(k, n), -1, -1):
        term = math.exp(_log_choose(n, i) + i * math.log(p) + (n - i) * math.log1p(-p))
        total += term
        if term < total * 1e-15 or term == 0.0:
            break
    return total


def undo_count(before, false_alarm=0.05):
    """Largest later count that is a real drop from `before`, or None.

    Both windows are taken to have the same length and traffic. Both counts
    wobble, so with no real change the later one holds half of the total.
    """
    k = max(-1, math.floor(before - 1.645 * math.sqrt(2 * before)))
    while k >= 0 and _binomial_tail(k, before + k, 0.5) > false_alarm:
        k -= 1
    while _binomial_tail(k + 1, before + k + 1, 0.5) <= false_alarm:
        k += 1
    return k if k >= 0 else None


def decide(visitors, rate, lift, max_weeks=LONG_WEEKS, alpha=0.05, power=0.80, watch_weeks=4):
    check_rate(rate, allow_zero=True)
    check_lift(lift)
    check_levels(alpha, power)
    if max_weeks < MIN_WEEKS:
        raise BadInput(f"max-weeks: a test needs at least {MIN_WEEKS} full weeks.")
    if watch_weeks < 1 or max(max_weeks, watch_weeks) > MAX_WEEKS:
        raise BadInput(f"weeks: must be between 1 and {MAX_WEEKS}.")
    before = round(rate * visitors * watch_weeks)
    out = {"verdict": "NOT TESTABLE", "weekly_visitors": visitors, "rate": rate, "lift": lift,
           "max_weeks": max_weeks, "per_version": None, "total": None, "weeks": None,
           "available_per_version": visitors * max_weeks // 2, "detectable_lift": None,
           "rough": False, "watch_weeks": watch_weeks, "watch_visitors": visitors * watch_weeks,
           "watch_expected": before,
           "undo_at_or_below": undo_count(before)}
    if rate == 0:
        out["reason"] = ("The current rate is 0, so there is nothing to compare a lift with. "
                         "First check that the event is recorded at all.")
        return out
    need = sample_size(rate, lift, alpha, power)
    out.update(per_version=need, total=2 * need, weeks=weeks_needed(need, visitors),
               detectable_lift=detectable_lift(rate, out["available_per_version"], alpha, power),
               rough=need * min(rate, 1 - rate * (1 + lift)) < SMALL_CELL)
    if visitors == 0:
        out["reason"] = "No visitors, so a test would never end."
    elif out["weeks"] <= max_weeks:
        out["verdict"] = "TEST"
        out["reason"] = (f"Needs {need:,} visitors per version, {2 * need:,} in all. "
                         f"That takes {out['weeks']} full weeks. The limit is {max_weeks}.")
    else:
        out["reason"] = (f"Needs {need:,} visitors per version, {2 * need:,} in all. "
                         f"That takes {out['weeks']:,} weeks. The limit is {max_weeks}.")
    return out


# ---------- commands ----------

def pct(x, digits=2):
    return f"{x * 100:.{digits}f}%"


def show_p(p):
    return "below 0.0001" if p < 0.0001 else f"{p:.4f}"


def cmd_size(args):
    rate = parse_share(args.rate, "rate")
    change = parse_share(args.drop, "drop") * -1 if args.drop else parse_share(args.lift, "lift")
    alpha, power = parse_share(args.alpha, "alpha"), parse_share(args.power, "power")
    check_rate(rate)
    check_lift(abs(change))
    check_levels(alpha, power)
    need = sample_size(rate, change, alpha, power)
    out = {"rate": rate, "change": change, "target_rate": rate * (1 + change), "alpha": alpha,
           "power": power, "per_version": need, "total": 2 * need, "weeks": None}
    lines = [f"{need:,} visitors per version, {2 * need:,} in all.",
             f"To tell {pct(rate)} from {pct(rate * (1 + change))} ({change:+.1%}), "
             f"two-sided alpha {alpha:g}, power {power:.0%}."]
    if args.visitors is not None:
        visitors = parse_count(args.visitors, "visitors", least=1)
        out["weeks"] = weeks_needed(need, visitors)
        lines.append(f"{out['weeks']:,} full weeks at {visitors:,} visitors a week "
                     f"(never fewer than {MIN_WEEKS}).")
    return out, lines, 0


def cmd_verdict(args):
    out = decide(parse_count(args.visitors, "visitors"), parse_share(args.rate, "rate"),
                 parse_share(args.lift, "lift"), parse_count(args.max_weeks, "max-weeks"),
                 parse_share(args.alpha, "alpha"), parse_share(args.power, "power"),
                 parse_count(args.watch_weeks, "watch-weeks"))
    lines = [out["verdict"], out["reason"]]
    if out["detectable_lift"] is not None:
        lines.append(f"Smallest lift you could detect in {out['max_weeks']} weeks: about "
                     f"{math.ceil(out['detectable_lift'] * 1000) / 10:.1f}% "
                     f"({pct(out['rate'])} to {pct(out['rate'] * (1 + out['detectable_lift']))}).")
    else:
        lines.append(f"No lift of any size is detectable in {out['max_weeks']} weeks.")
    if out["max_weeks"] > LONG_WEEKS:
        lines.append(f"Note: past {LONG_WEEKS} weeks, season and returning visitors blur the answer.")
    if out["rough"]:
        lines.append("Note: very few conversions expected. Treat the sample size as a rough guide.")
    if out["verdict"] != "TEST" and out["rate"] > 0 and out["weekly_visitors"] > 0:
        window = (f"{out['watch_weeks']} weeks, about {out['watch_visitors']:,} visitors, "
                  f"about {out['watch_expected']:,} conversions before the change")
        if out["undo_at_or_below"] is None:
            lines.append(f"Undo trigger: no count works ({window}). "
                         "Even zero could be chance. Watch longer, or trigger on faults.")
        else:
            lines.append(f"Undo trigger if you ship and watch: {out['undo_at_or_below']:,} or fewer "
                         f"conversions ({window}). With no real change, chance alone trips this "
                         "at most 1 time in 20.")
    return out, lines, 0


def split_lines(out):
    lines = [("SPLIT BROKEN. Do not read the result. Find the cause first." if out["broken"]
              else "Split looks fine."),
             f"Version A got {pct(out['share_a'])} of visitors, planned {pct(out['planned_share_a'])}. "
             f"p = {show_p(out['p_value'])}, limit {SPLIT_LIMIT}."]
    if out["small"]:
        lines.append("Note: too few visitors for this check to mean much yet.")
    return lines


def cmd_split(args):
    out = split_check(parse_count(args.a, "a"), parse_count(args.b, "b"),
                      parse_share(args.share, "share"))
    return out, split_lines(out), 1 if out["broken"] else 0


def result_lines(out, args, alpha, names):
    first, second = names
    gap = f"{second} minus {first}" if first == "A" else "Change"
    lines = [f"{first} {pct(out['rate_a'])} ({args.a}), {second} {pct(out['rate_b'])} ({args.b}).",
             f"{gap}: {out['difference'] * 100:+.2f} points, "
             f"{100 * (1 - alpha):g}% range {out['low'] * 100:+.2f} to {out['high'] * 100:+.2f}."
             + (f" Relative {out['relative']:+.1%}." if out["relative"] is not None
                else " No relative lift, because the first rate is 0.")]
    lines.append(f"p = {show_p(out['p_value'])} ({out['test']} test).")
    if out["small_counts"]:
        lines.append("Note: few conversions. The range matters more than the p value.")
    return lines


def cmd_result(args):
    a, na = parse_pair(args.a, "a")
    b, nb = parse_pair(args.b, "b")
    alpha = parse_share(args.alpha, "alpha")
    check_levels(alpha, 0.8)
    if args.before_after:
        if args.planned:
            raise BadInput("--planned belongs to a test. Leave it out with --before-after.")
        out = compare(a, na, b, nb, alpha)
        out["before_after"], out["usable"] = True, False
        out["reading"] = {"A is higher": "the rate is lower after the change",
                          "B is higher": "the rate is higher after the change"
                          }.get(out["reading"], out["reading"])
        lines = ["OBSERVATION, NOT PROOF. " + out["reading"][0].upper() + out["reading"][1:] + "."]
        lines += result_lines(out, args, alpha, ("Before", "after"))
        lines.append("The range covers chance only. Season, ads and other changes are not in it.")
        return out, lines, 0
    split = split_check(na, nb, parse_share(args.share, "share"))
    out = compare(a, na, b, nb, alpha)
    out["split"] = split
    out["planned"] = parse_count(args.planned, "planned", least=2) if args.planned else None
    out["early"] = out["planned"] is not None and na + nb < 2 * out["planned"]
    out["usable"] = not split["broken"] and not out["early"]
    if not out["usable"]:
        out["reading"] = "do not read"
    lines = []
    if split["broken"]:
        lines += split_lines(split)
    if out["early"]:
        lines.append(f"TOO EARLY. Planned {out['planned']:,} per version. Do not decide on this.")
    if out["usable"]:
        lines.append(out["reading"][0].upper() + out["reading"][1:] + ".")
    lines += result_lines(out, args, alpha, ("A", "B"))
    if out["planned"] is None:
        lines.append("Note: counts only if the size was fixed before the start and this is the one look.")
    return out, lines, 1 if split["broken"] else 0


def build_parser():
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--json", action="store_true", help="print JSON")
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    subs = parser.add_subparsers(dest="command", required=True)

    def add(name, func, text):
        sub = subs.add_parser(name, parents=[shared], help=text, description=text)
        sub.set_defaults(func=func)
        return sub

    def levels(sub):
        sub.add_argument("--alpha", default="0.05", help="false alarm rate, default 0.05")
        sub.add_argument("--power", default="0.80", help="chance to find a real lift, default 0.80")

    size = add("size", cmd_size, "visitors needed per version, and weeks")
    size.add_argument("--rate", required=True, help="current rate, 6%% or 0.06")
    change = size.add_mutually_exclusive_group(required=True)
    change.add_argument("--lift", help="relative lift worth having, 10%% or 0.10")
    change.add_argument("--drop", help="relative drop a guardrail must catch, 20%% or 0.20")
    size.add_argument("--visitors", help="eligible visitors a week, all versions together")
    levels(size)

    verdict = add("verdict", cmd_verdict, "TEST or NOT TESTABLE at this traffic")
    verdict.add_argument("--visitors", required=True, help="eligible visitors a week, all versions together")
    verdict.add_argument("--rate", required=True, help="current rate, 6%% or 0.06")
    verdict.add_argument("--lift", required=True, help="smallest relative lift worth having, 10%% or 0.10")
    verdict.add_argument("--max-weeks", default=str(LONG_WEEKS), help="longest acceptable test, default 8")
    verdict.add_argument("--watch-weeks", default="4", help="window for the undo trigger, default 4")
    levels(verdict)

    split = add("split", cmd_split, "did visitors divide the way they should have?")
    split.add_argument("--a", required=True, help="visitors in version A")
    split.add_argument("--b", required=True, help="visitors in version B")
    split.add_argument("--share", default="50%", help="planned share for A, default 50%%")

    result = add("result", cmd_result, "difference between two versions, with a range")
    result.add_argument("--a", required=True, help="version A as conversions/visitors, 716/17990")
    result.add_argument("--b", required=True, help="version B as conversions/visitors, 811/17954")
    result.add_argument("--share", default="50%", help="planned share for A, default 50%%")
    result.add_argument("--before-after", action="store_true",
                        help="A is before a change and B is after it: no split check, no proof")
    result.add_argument("--planned", help="visitors per version fixed before the start")
    result.add_argument("--alpha", default="0.05", help="false alarm rate, default 0.05")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        out, lines, code = args.func(args)
    except BadInput as problem:
        print(f"Bad input. {problem}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2) if args.json else "\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())

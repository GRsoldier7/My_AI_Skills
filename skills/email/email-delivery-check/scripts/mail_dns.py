#!/usr/bin/env python3
"""Read-only check of the public mail records of a domain: MX, SPF, DKIM, DMARC, and reports.

  python3 -I mail_dns.py example.com [--selector s1 ...] [--headers mail.txt] [--json] [--records saved.json]

It asks the DNS resolver this computer already uses (/etc/resolv.conf) for public records. No web service is
called and nothing is changed. --headers reads one saved mail (headers are
enough) and checks whether SPF and DKIM line up with the From address; the mail text is not read or printed.
--records answers from a file instead of the network: {"TXT example.com": ["v=spf1 -all"], "MX ...": [...]}.

Exit code: 0 no problem found, 1 problems found, 2 wrong use, 3 a main record (MX, SPF, DMARC) got no answer, so the
result is not complete. What could not be asked is listed under NOT CHECKED.
"""
import argparse, base64, binascii, email, email.policy, ipaddress, json, random, re, socket, struct, sys
from email.utils import getaddresses

TYPES = {"A": 1, "MX": 15, "TXT": 16, "AAAA": 28}
# Names that common mail services publish their key under. Not finding one here proves nothing.
USUAL = ("google selector1 selector2 default dkim mail k1 k2 k3 s1 s2 s1024 s2048 resend pm mandrill "
         "fm1 fm2 fm3 zoho zmail protonmail protonmail2 protonmail3 sig1 mxvault everlytickey1 krs hs1 hs2 ctct1 ctct2 brevo1 brevo2 ml cm").split()
NAME = re.compile(r"^(?=.{1,253}$)([a-z0-9_]([a-z0-9_-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]$")

# Inside SPF more is allowed: a part may start or end with - or _
SPF_NAME = re.compile(r"^(?=.{1,253}$)([a-z0-9_-]{1,63}\.)+[a-z0-9-]*[a-z][a-z0-9-]*$")
MACRO = re.compile(r"%\{[slodiphcrtv](?:[1-9]\d*)?r?[.+,/_=-]*\}|%[%_-]", re.I)
POLICIES = ("none", "quarantine", "reject")


class NoAnswer(Exception):
    pass


def show(s, most=420):
    """Text from DNS or a mail is written by strangers: no control codes, and a cut is always marked."""
    s = "".join(c if c.isprintable() else "?" for c in str(s))
    return s if len(s) <= most else s[:most] + " ... [cut, the full text is in --json]"


def ascii_name(name):
    """Domain name in the form that DNS uses, or None. Python would change a few letters into others: those are refused."""
    name = name.strip().rstrip(".").lower()
    if re.search("[\u00df\u03c2\u200c\u200d]", name):
        return None
    try:
        name = name.encode("idna").decode()
    except UnicodeError:
        return None
    return name if NAME.match(name) else None


def read_name(b, i, depth=0):
    out = []
    while b[i]:
        if b[i] & 0xC0 == 0xC0:
            if depth > 20:
                raise ValueError("name goes in a circle")
            rest, _ = read_name(b, (b[i] & 0x3F) << 8 | b[i + 1], depth + 1)
            return ".".join(out + ([rest] if rest else [])), i + 2
        out.append(b[i + 1:i + 1 + b[i]].decode("latin-1"))
        i += 1 + b[i]
    return ".".join(out), i + 1


def query(server, kind, name):
    """One plain DNS question to the resolver of this computer -> (values, name exists)."""
    num = random.randrange(65536)
    ask = struct.pack(">6H", num, 0x0100, 1, 0, 0, 1)
    ask += b"".join(bytes([len(x)]) + x.encode("ascii") for x in name.split(".")) + b"\0" + struct.pack(">2H", TYPES[kind], 1)
    ask += b"\0" + struct.pack(">2HIH", 41, 1232, 0, 0)
    family, _, _, _, where = socket.getaddrinfo(server, 53, type=socket.SOCK_DGRAM, flags=socket.AI_NUMERICHOST)[0]
    for attempt in (1, 2):
        try:
            with socket.socket(family, socket.SOCK_DGRAM) as s:
                s.settimeout(5)
                s.connect(where)
                s.send(ask)
                b = s.recv(65535)
            break
        except OSError:
            if attempt == 2:
                raise
    if b[2] & 2:  # cut short: ask again over TCP
        with socket.create_connection((server, 53), timeout=8) as s, s.makefile("rb") as f:
            s.sendall(struct.pack(">H", len(ask)) + ask)
            size = struct.unpack(">H", f.read(2))[0]
            b = f.read(size)
            if len(b) != size:
                raise ValueError("answer cut short")
    got, flags, nq, na, _, _ = struct.unpack(">6H", b[:12])
    code = flags & 15
    if got != num or code not in (0, 3):  # 0 answer, 3 name does not exist, the rest is a failure
        raise ValueError(f"code {code}")
    i, out = 12, []
    for _ in range(nq):
        i = read_name(b, i)[1] + 4
    for _ in range(na):
        i = read_name(b, i)[1]
        typ, _, _, size = struct.unpack(">2HIH", b[i:i + 10])
        i += 10
        if typ == TYPES[kind]:
            if kind == "TXT":
                j, parts = i, []
                while j < i + size:
                    parts.append(b[j + 1:j + 1 + b[j]])
                    j += 1 + b[j]
                out.append(b"".join(parts).decode("utf-8", "replace"))
            elif kind == "MX":
                out.append(f"{struct.unpack('>H', b[i:i + 2])[0]} {read_name(b, i + 2)[0]}.")
            else:
                out.append(str(ipaddress.ip_address(b[i:i + size])))
        i += size
    return out, code == 0


class DNS:
    def __init__(self, records=None):
        self.saved = None if records is None else {self.key(*k.split(None, 1)): v for k, v in records.items()}
        self.seen = {}

    @staticmethod
    def key(kind, name):
        return kind.upper(), name.lower().rstrip(".")

    @staticmethod
    def servers():
        found = []
        try:
            with open("/etc/resolv.conf") as f:
                found = [x.split()[1] for x in f if x.startswith("nameserver") and len(x.split()) > 1]
        except OSError:
            pass
        return found or ["127.0.0.1"]

    def get(self, kind, name):
        """-> (list of values, exists). An error of the DNS service raises NoAnswer, it is never 'no record'."""
        k = self.key(kind, name)
        if k not in self.seen:
            self.seen[k] = self._ask(*k)
        return self.seen[k]

    def _ask(self, kind, name):
        if self.saved is not None:
            v = self.saved.get((kind, name))
            if v == "ERROR":
                raise NoAnswer(f"{kind} {name}")
            return list(v or []), any(n == name or n.endswith("." + name) for _, n in self.saved)
        for server in self.servers():
            try:
                return query(server, kind, name)
            except (OSError, ValueError, IndexError, struct.error):
                continue
        raise NoAnswer(f"{kind} {name}")


def spf_of(dns, domain):
    return [t for t in dns.get("TXT", domain)[0] if re.match(r"v=spf1(\s|$)", t, re.I)]


MECH = re.compile(r"^([+?~-]?)(all|include|a|mx|ptr|exists|ip4|ip6)(?:([:/])(.*))?$", re.I)
STOP = 50  # the limit is 10, so counting further than this tells nothing new


def term_error(term):
    """What is wrong in the writing of one SPF part, or None. One such fault makes the whole record an error."""
    m = MECH.match(term)
    if (m or re.match(r"^[a-z][a-z0-9_.-]*=", term, re.I)) and "%" in MACRO.sub("", term):
        return "holds a broken % part"
    if term.lower().startswith("redirect=") and "%" not in term and not SPF_NAME.match(term[9:].lower().rstrip(".")):
        return "holds no valid name"
    if not m:
        return None if re.match(r"^[a-z][a-z0-9_.-]*=", term, re.I) else "is not a valid SPF part"
    kind, sep, arg = m.group(2).lower(), m.group(3), m.group(4) or ""
    if kind == "all":
        return "is not a valid SPF part" if sep else None
    if kind in ("ip4", "ip6"):
        shape = r"[\d.]+(/\d{1,2})?$" if kind == "ip4" else r"[0-9a-f:.]+(/\d{1,3})?$"
        try:
            if sep != ":" or not re.match(shape, arg, re.I):
                raise ValueError
            (ipaddress.IPv4Network if kind == "ip4" else ipaddress.IPv6Network)(arg, strict=False)
        except ValueError:
            return "holds no valid address"
        return None
    if kind in ("include", "exists") and (sep != ":" or not arg):
        return "has no name after it"
    name, size = MACRO.sub("m", arg) if sep == ":" else None, ""
    if kind in ("a", "mx"):
        name, slash, size = (MACRO.sub("m", (sep or "") + arg)).partition("/")
        size, name = slash + size, name[1:] if sep == ":" else None
    n = re.match(r"^(?:/(0|[1-9]\d?))?(?://(0|[1-9]\d{0,2}))?$", size)
    if sep == "/" and kind == "ptr" or not n or int(n.group(1) or 0) > 32 or int(n.group(2) or 0) > 128:
        return "has a wrong / part"
    if name is not None and ("/" in name or not MACRO.search(arg) and not SPF_NAME.match(name.lower().rstrip("."))):
        return "holds no valid name"
    return None


def walk_spf(dns, domain, trail=(), work=None):
    """Count the lookups of one SPF record the way a receiver does, worst case (all parts are tried)."""
    work = {"n": 0} if work is None else work
    r = {"lookups": 0, "void": 0, "errors": [], "notes": [], "missed": [], "all": None, "by": {}, "stopped": False}
    recs = spf_of(dns, domain)
    if len(recs) != 1:
        what = "no SPF record" if not recs else f"{len(recs)} SPF records"
        r["errors"].append(f"{trail[-1] if trail else domain}: points to {domain}, which has {what}. "
                           "That is an error for every mail that no earlier part lets through")
        return r
    terms = recs[0].split()[1:]
    whom = "every mail that no earlier part lets through" if trail else "every mail"
    for term in terms:
        why = term_error(term)
        if why:
            r["errors"].append(f"{domain}: '{term}' {why}. That makes SPF an error for {whom}")
        elif re.match(r"^(ip4|ip6|include|a|mx|exists|ptr)=", term, re.I):
            r["errors"].append(f"{domain}: '{term}' is ignored by receivers, so it lets nobody send. Write it with ':'")
    for word in ("redirect=", "exp="):
        if sum(t.lower().startswith(word) for t in terms) > 1:
            r["errors"].append(f"{domain}: '{word}' is there twice. That makes SPF an error for {whom}")
    redirect = None

    def deeper(target, term):
        """Follow an include or redirect -> its result, or None."""
        if target in trail + (domain,):
            r["errors"].append(f"{domain}: '{term}' goes in a circle, which is an error")
            return None
        try:
            s = walk_spf(dns, target, trail + (domain,), work)
        except NoAnswer as e:
            r["missed"].append(str(e))
            return None
        for k in ("lookups", "void", "errors", "notes", "missed"):
            r[k] += s[k]
        r["stopped"] = r["stopped"] or s["stopped"]
        return s

    for term in terms:
        m = MECH.match(term)
        if term_error(term):
            continue
        if not m:
            if term.lower().startswith("redirect="):
                redirect = term[9:].lower().rstrip(".")
            continue
        sign, kind = m.group(1) or "+", m.group(2).lower()
        if kind == "all":
            r["all"] = sign + "all"
            break  # receivers never look at what follows
        if kind in ("ip4", "ip6"):
            continue
        if work["n"] >= STOP:
            r["stopped"] = True
            return r
        target = (m.group(4).split("/")[0] if m.group(3) == ":" else domain).lower().rstrip(".")
        before = r["lookups"]
        r["lookups"] += 1
        work["n"] += 1
        if kind == "ptr":
            r["notes"].append(f"{domain}: 'ptr' should not be used any more")
        elif "%" in target:
            r["notes"].append(f"{domain}: '{term}' depends on the sender, counted as 1 lookup")
        elif kind == "include":
            if deeper(target, term) and not dns.get("TXT", target)[0]:
                r["void"] += 1
        else:
            try:
                got = dns.get("MX" if kind == "mx" else "A", target)[0]
                if not got and kind == "a":
                    got = dns.get("AAAA", target)[0]
                if not got:
                    r["void"] += 1
                    r["notes"].append(f"{domain}: '{term}' finds nothing")
            except NoAnswer as e:
                r["missed"].append(str(e))
        r["by"][term] = r["by"].get(term, 0) + r["lookups"] - before
    if redirect is not None and r["all"] is None:
        if work["n"] >= STOP:
            r["stopped"] = True
            return r
        before = r["lookups"]
        r["lookups"] += 1
        work["n"] += 1
        if "%" in redirect:
            r["notes"].append(f"{domain}: 'redirect={redirect}' depends on the sender, counted as 1 lookup")
            r["all"] = "redirect"
        else:
            s = deeper(redirect, "redirect=" + redirect)
            r["all"] = s["all"] if s else "redirect"
        r["by"]["redirect=" + redirect] = r["lookups"] - before
    return r


def tags(text):
    out = {}
    for part in text.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out.setdefault(k.strip().lower(), v.strip())
    return out


def dmarc_at(dns, name):
    recs = [t for t in dns.get("TXT", "_dmarc." + name)[0] if re.match(r"v\s*=\s*DMARC1\s*(;|$)", t)]
    return recs


def dmarc_walk(dns, domain, lost=None):
    """RFC 9989 tree walk -> [(name, tags, record)], longest name first. Two records at one name count as none.
    With a list in `lost`, names that got no answer are put there and the walk goes on."""
    found, labels = [], domain.split(".")
    while labels:
        name = ".".join(labels)
        try:
            recs = dmarc_at(dns, name)
        except NoAnswer as e:
            if lost is None:
                raise
            lost.append(str(e))
            recs = []
        if len(recs) == 1:
            t = {k: v if k in ("rua", "ruf") else v.lower() for k, v in tags(recs[0]).items()}
            found.append((name, t, recs[0]))
            if t.get("psd") in ("n", "y") and not (t["psd"] == "y" and name == domain):
                break
        labels = labels[-7:] if len(labels) > 8 else labels[1:]
    return found


def org_domain(dns, domain):
    found = dmarc_walk(dns, domain)
    for name, t, _ in found:
        if t.get("psd") == "n":
            return name
        if t.get("psd") == "y" and name != domain:
            return ".".join(domain.split(".")[-(name.count(".") + 2):])
    return found[-1][0] if found else domain


def rsa_bits(p):
    """Length of an RSA public key in DER form, read by hand so no extra package is needed."""
    raw = base64.b64decode(re.sub(r"\s", "", p), validate=True)

    def item(b, i):
        tag, n, i = b[i], b[i + 1], i + 2
        if n & 0x80:
            c = n & 0x7F
            n, i = int.from_bytes(b[i:i + c], "big"), i + c
        return tag, i, n
    tag, i, n = item(raw, 0)
    if i + n > len(raw):
        raise ValueError(f"cut short: {len(raw)} of {i + n} bytes are there")
    t2, j, m = item(raw, i)
    if t2 == 0x30:  # wrapped: algorithm name, then a bit string that holds the key
        t3, j, m = item(raw, j + m)
        _, i, n = item(raw, j + 1)
        t2, j, m = item(raw, i)
    if t2 != 2 or j + m > len(raw):
        raise ValueError("no key number inside")
    return int.from_bytes(raw[j:j + m], "big").bit_length()


def report_host(uri):
    """Domain of a mailto: report address, or None when the address is not valid."""
    m = re.match(r"mailto:[^@\s]+@([^!\s]+)", uri, re.I)
    dest = m.group(1).lower().rstrip(".") if m else ""
    return dest if NAME.match(dest) else None


def check_dmarc(dns, domain, facts, bad, warn, info, missed):
    here, lost = dmarc_at(dns, domain), []
    walk = dmarc_walk(dns, domain, lost)
    for x in lost:
        missed(x, len(here) != 1)  # with a record of its own, the parent only settles side questions
    if len(here) > 1:
        bad.append(f"DMARC: {len(here)} records at _dmarc.{domain}, so none of them counts")
    if lost and len(here) != 1:
        facts["dmarc"] = "not checked"
        return
    if not walk:
        bad.append("DMARC: no record")
        facts["dmarc"] = None
        return
    org = "not checked" if lost else org_domain(dns, domain)
    name, t, rec = walk[0] if walk[0][0] == domain else next((w for w in walk if w[0] == org), walk[-1])
    policy = t.get("p", "")
    if name != domain:
        policy = t.get("sp") or policy
        info.append(f"DMARC: no record of its own, the one of {name} applies")
    wrong = [f"'{k}={t[k]}' is not valid" for k in ("p", "sp", "np") if k in t and t[k] not in POLICIES]
    if "p" not in t:
        wrong.insert(0, "p= is missing")
    uris = [u.strip() for u in t.get("rua", "").split(",") if u.strip()]
    if wrong:
        usable = any(report_host(u) for u in uris)
        counts = "The record counts as p=none, because there is a valid report address" if usable else "So the record does not count"
        bad.append(f"DMARC: {', '.join(wrong)}. {counts}")
        policy = "none" if usable else "no valid policy"
    elif policy == "none":
        warn.append("DMARC: p=none only watches, false senders still get through")
    facts["dmarc"] = {"found_at": name, "record": rec, "policy_here": policy, "org_domain": org}
    if t.get("t") == "y":
        warn.append("DMARC: t=y, test mode: receivers act one step softer than the policy says")
    old = [k for k in ("pct", "rf", "ri") if k in t]
    if old:
        warn.append(f"DMARC: {', '.join(old)} no longer counts since RFC 9989 (May 2026); t=y replaces pct=0")
    if name == domain and org in (domain, "not checked") and policy in ("quarantine", "reject"):
        if t.get("sp") == "none":
            warn.append("DMARC: sp=none leaves every subdomain open")
        if t.get("np") == "none":
            warn.append("DMARC: np=none leaves every made-up subdomain open")
    if not t.get("rua"):
        warn.append("DMARC: no rua address, so nobody gets the reports that show who sends as you")
    for uri in uris:
        dest = report_host(uri)
        if not dest:
            bad.append(f"DMARC: report address '{uri[:60]}' is not valid")
            continue
        try:
            if dest == domain or org_domain(dns, dest) == org:
                continue
            ok = any(re.match(r"v\s*=\s*DMARC1", x) for x in dns.get("TXT", f"{name}._report._dmarc.{dest}")[0])
        except NoAnswer as e:
            missed(e)
            continue
        if not ok and lost:
            missed(f"whether {dest} may get the reports")
        elif not ok:
            bad.append(f"DMARC: reports go to {dest}, which has not published its permission "
                       f"({name}._report._dmarc.{dest}); receivers then do not send them")


def check(dns, domain, selectors):
    bad, warn, info, facts = [], [], [], {"domain": domain, "not_checked": [], "complete": True}

    def missed(what, main=False):
        if str(what) not in facts["not_checked"]:
            facts["not_checked"].append(str(what))
        facts["complete"] = facts["complete"] and not main

    try:
        mx, exists = dns.get("MX", domain)
    except NoAnswer as e:
        dns.get("TXT", domain)  # no answer here either: the DNS service is away, so stop at once
        mx, exists = None, True
        missed(e, True)
    if not exists:
        return {**facts, "mx": [], "dkim": [], "dmarc": None, "MTA-STS": False, "TLS reports": False}, [
            "This domain name does not exist in DNS. Check the spelling, or whether the registration ran out"], [], []
    hosts = [x.split()[-1].rstrip(".") for x in mx or []]
    facts["mx"] = mx
    sends_none = hosts == [""]
    if sends_none:
        info.append("MX: the domain says it receives no mail (null MX)")
    elif mx == []:
        info.append("MX: none, so the domain cannot receive mail the normal way")

    try:
        recs = spf_of(dns, domain)
    except NoAnswer as e:
        recs = None
        missed(e, True)
    facts["spf"] = recs
    if recs == []:
        bad.append("SPF: no record")
    elif recs and len(recs) > 1:
        bad.append(f"SPF: {len(recs)} records. Only one is allowed; with two, SPF is an error for every mail")
    for rec in (recs or [])[:3]:
        if len(recs) == 1:
            s = walk_spf(dns, domain)
        else:  # count each one as if it stood alone
            keep = dns.seen[("TXT", domain)]
            dns.seen[("TXT", domain)] = ([rec], True)
            s = walk_spf(dns, domain)
            dns.seen[("TXT", domain)] = keep
        facts.setdefault("spf_count", []).append({"record": rec, "lookups": s["lookups"], "void": s["void"], "per_part": s["by"], "end": s["all"], "stopped": s["stopped"]})
        label = "SPF" if len(recs) == 1 else "SPF (" + rec[:48] + "...)"
        for e in dict.fromkeys(s["missed"]):
            missed(f"{e} (part of SPF, so the count can be too low)", True)
        bad += [f"SPF: {e}" for e in dict.fromkeys(s["errors"])]
        if s["lookups"] > 10:
            many = f"more than {STOP}" if s["stopped"] else s["lookups"]
            bad.append(f"{label}: {many} DNS lookups, the limit is 10. Receivers treat this as an error")
        elif s["lookups"] >= 9:
            warn.append(f"{label}: {s['lookups']} of 10 DNS lookups used, one more service can break it")
        if s["void"] > 2:
            bad.append(f"{label}: {s['void']} lookups find nothing, more than 2 can be an error")
        if s["all"] == "+all":
            bad.append(f"{label}: ends in +all, so everybody may send as this domain")
        elif s["all"] in (None, "?all"):
            warn.append(f"{label}: ends in {s['all'] or 'no all'}, so it says nothing about other senders")
        warn += [f"SPF: {n}" for n in dict.fromkeys(s["notes"])]

    facts["dkim"], gone, silent = [], [], 0
    for sel in dict.fromkeys(list(selectors) + USUAL):
        given = sel in selectors
        if silent >= 3 and not given:
            missed("the rest of the usual DKIM names")
            break
        try:
            txt = [x for x in map(tags, dns.get("TXT", f"{sel}._domainkey.{domain}")[0])
                   if "p" in x and x.get("v", "DKIM1") == "DKIM1"]
        except NoAnswer as e:
            silent += 1
            missed(e, given)
            continue
        if not txt:
            if given:
                bad.append(f"DKIM: no key at selector '{sel}'")
            continue
        t = txt[0]
        if not t.get("p"):
            if given:
                bad.append(f"DKIM: key '{sel}' is withdrawn (empty p=)")
            else:
                gone.append(sel)
            continue
        kind, bits = t.get("k", "rsa").lower(), None
        if kind == "rsa":
            try:
                bits = rsa_bits(t["p"])
            except (ValueError, IndexError, binascii.Error) as why:
                bad.append(f"DKIM: key '{sel}' cannot be read ({why}), check for a cut or doubled value")
        if bits and bits < 1024:
            bad.append(f"DKIM: key '{sel}' has {bits} bits, too short, receivers ignore it")
        elif bits and bits < 2048:
            warn.append(f"DKIM: key '{sel}' has {bits} bits, 2048 is today's normal length")
        if "y" in t.get("t", "").split(":"):
            warn.append(f"DKIM: key '{sel}' is in test mode (t=y)")
        facts["dkim"].append({"selector": sel, "type": kind, "bits": bits})
    if len(gone) > 12:
        info.append("DKIM: every name is answered with a withdrawn key, so the domain says it signs nothing")
    elif gone:
        info.append(f"DKIM: withdrawn keys (empty p=): {', '.join(gone)}")
    if not facts["dkim"] and not selectors and len(gone) <= 12:
        info.append("DKIM: no key under the usual names. This does NOT mean there is none: read s= and d= in the "
                    "DKIM-Signature of a mail that was really sent, and run again with --selector")

    try:
        check_dmarc(dns, domain, facts, bad, warn, info, missed)
    except NoAnswer as e:
        facts["dmarc"] = "not checked"
        missed(e, True)
    if sends_none or (mx == [] and not facts["dkim"]):
        info.append("If this domain never sends mail: SPF 'v=spf1 -all' and DMARC p=reject are safe and close it")
    for label, where, start in (("MTA-STS", "_mta-sts.", "v=STSv1"), ("TLS reports", "_smtp._tls.", "v=TLSRPTv1")):
        try:
            facts[label] = any(x.startswith(start) for x in dns.get("TXT", where + domain)[0])
        except NoAnswer as e:
            facts[label] = None
            missed(e)
    return facts, bad, warn, info


def check_headers(dns, path, asked):
    with open(path, "rb") as f:
        raw = f.read(2_000_000)
    msg = email.message_from_string(raw.decode("utf-8-sig", "replace"), policy=email.policy.compat32)
    froms = getaddresses([str(x) for x in msg.get_all("From", [])])
    if len(froms) != 1 or "@" not in froms[0][1]:
        return {"from": None}, [f"Mail: {len(froms)} From addresses, exactly one is expected"], []
    dom = ascii_name(froms[0][1].rsplit("@", 1)[1].strip("> "))
    if not dom:
        return {"from": None}, ["Mail: the From address holds no domain name that this script can judge"], []
    blocks = msg.get_all("Authentication-Results", [])
    if not blocks:
        return {"from": dom}, ["Mail: no Authentication-Results header. Save the mail as the receiver got it, not the sent copy"], []
    first = re.sub(r"\([^()]*\)", " ", re.sub(r"\s+", " ", str(blocks[0])))
    parts = first.split(";")
    named = not re.match(r"\s*(spf|dkim|dmarc)\s*=", parts[0], re.I)  # Microsoft 365 leaves the server name out
    out = {"from": dom, "judged_by": parts.pop(0).strip() if named else "not named", "results": []}
    bad, warn = [], []
    if dom != asked:
        warn.append(f"Mail: it comes from {dom}, the records above are those of {asked}")
    walk = dmarc_walk(dns, dom)
    org = org_domain(dns, dom)
    t = (walk[0] if walk and walk[0][0] == dom else next((w for w in walk if w[0] == org), (None, {}, None)))[1]
    ok = False
    for part in parts:
        m = re.match(r"\s*(spf|dkim|dmarc)\s*=\s*(\w+)(.*)", part, re.I)
        if not m:
            continue
        kind, res, rest = m.group(1).lower(), m.group(2).lower(), m.group(3)
        if kind == "dmarc":
            out["dmarc_said"] = res
            continue
        prop = re.search(r"smtp\.mailfrom\s*=\s*\"?([^\s;\"]+)" if kind == "spf" else r"header\.(?:d|i)\s*=\s*\"?([^\s;\"]+)", rest, re.I)
        d = prop.group(1).rsplit("@", 1)[-1].lower().strip("<>") if prop else None
        d, line = d and ascii_name(d) or d, None
        if d and NAME.match(d):
            strict = t.get("aspf" if kind == "spf" else "adkim", "r").lower() == "s"
            line = d == dom if strict else d == dom or org_domain(dns, d) == org
        out["results"].append({"check": kind, "result": res, "domain": d, "lines_up_with_from": line})
        ok = ok or (res == "pass" and bool(line))
    out["dmarc_by_these_rules"] = "pass" if ok else "fail"
    if not ok:
        bad.append(f"Mail: neither SPF nor DKIM passes for {dom} itself. 'pass' for the domain of the mail service does not count")
    if len(blocks) > 1:
        warn.append("Mail: more than one Authentication-Results header. Only the top one, from your own receiver, was used; the others can be forged")
    if out.get("dmarc_said") and out["dmarc_said"] not in ("none", out["dmarc_by_these_rules"]):
        warn.append(f"Mail: the receiver wrote dmarc={out['dmarc_said']}, records may have changed since")
    return out, bad, warn


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("domain")
    ap.add_argument("--selector", action="append", default=[])
    ap.add_argument("--headers")
    ap.add_argument("--records")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    domain = ascii_name(a.domain)
    if not domain:
        print("Give one domain name, such as example.com (no address, no https://). Special letters: use the xn-- form", file=sys.stderr)
        return 2
    if any(not re.match(r"^(?=.{1,120}$)[a-z0-9_][a-z0-9_-]{0,62}(\.[a-z0-9_-]{1,63})*$", s, re.I) for s in a.selector):
        print("A selector is the short name after s= in the DKIM-Signature header", file=sys.stderr)
        return 2
    try:
        records = json.load(open(a.records)) if a.records else None
        dns = DNS(records)
        facts, bad, warn, info = check(dns, domain, a.selector)
        if a.headers:
            try:
                facts["mail"], b, w = check_headers(dns, a.headers, domain)
                bad, warn = bad + b, warn + w
            except NoAnswer as e:
                facts["not_checked"].append(f"{e} (needed to judge the mail headers)")
                facts["complete"] = False
    except NoAnswer as e:
        print(f"DNS gave no answer for: {show(e)}. Nothing is known yet; this is not 'no record'. Try again later.", file=sys.stderr)
        return 3
    except (OSError, ValueError) as e:
        print(f"Cannot read the file: {show(e)}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"facts": facts, "problems": bad, "weak": warn, "notes": info}, indent=1))
    else:
        print(f"Domain: {domain}")
        for r in facts.get("spf_count", []):
            print("SPF:", show(r["record"]))
            print(f"  lookups {'more than ' + str(STOP) if r['stopped'] else r['lookups']} of 10, empty {r['void']} of 2:", show(", ".join(f"{k} {v}" for k, v in r["per_part"].items()) or "none"))
        print("DKIM keys found:", show(", ".join(f"{k['selector']} ({k['type']} {k['bits'] or 'unreadable' if k['type'] == 'rsa' else 'key'})" for k in facts["dkim"]) or "none under the names tried"))
        if isinstance(facts["dmarc"], dict):
            print(f"DMARC at {facts['dmarc']['found_at']}:", show(facts["dmarc"]["record"]))
        mx = "not checked" if facts["mx"] is None else show(", ".join(facts["mx"]) or "none")
        print(f"MX: {mx} | MTA-STS: {facts['MTA-STS']} | TLS reports: {facts['TLS reports']}")
        if "mail" in facts:
            print("Mail:", show(json.dumps(facts["mail"])))
        for title, rows in (("PROBLEMS", bad), ("WEAK", warn), ("NOTES", info), ("NOT CHECKED (DNS gave no answer, this is not 'no record')", facts["not_checked"])):
            if rows:
                print(title)
                for x in rows:
                    print(" -", show(x))
        if not facts["complete"]:
            print("The result is NOT complete. Run it again later.")
        elif not bad:
            print("No problem found in what was checked. That is not a promise that mail reaches the inbox.")
    return 1 if bad else 0 if facts["complete"] else 3


if __name__ == "__main__":
    sys.exit(main())

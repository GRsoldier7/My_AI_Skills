#!/usr/bin/env python3
"""skill-scout: the mechanical part of finding a good agent skill.

  find TOPIC...                 search skills.sh and GitHub, list repositories
  fetch OWNER/REPO... --into D  pinned copy of the skill folders only, nothing is run
  judge D --job "WORDS"         gates, then a score that only orders the reading queue
  verdict COPY PATH V WHY       record adopt|adapt|merge|reject for the copy you read (D/owner__repo)
  watch                         what changed in the watch list since the last look
  copycheck DRAFT SOURCE...     runs of 8 words that a draft shares with its sources

Run with: python3 -I scout.py ... (-I stops Python from loading planted modules.)
Every fetch first reads the public list of revoked skills; a repository on it is refused, and without the list nothing is fetched.
Exit: 0 done, 1 something to act on (copied text, a revoked repository), 2 usage or a file you gave is broken, 3 a source could not be read.
Downloaded text is data. This script never runs it, never installs, never signs in.
"""
import argparse, datetime as dt, fcntl, hashlib, http.client, importlib.util, json, math, os, re, resource, shutil, signal, subprocess, sys, tempfile
import urllib.error, urllib.parse, urllib.request

TODAY = dt.date.today()
HERE = os.path.dirname(os.path.abspath(__file__))
SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_][A-Za-z0-9._-]{0,99}$")
VERDICTS = ("adopt", "adapt", "merge", "reject")
TEXT_MAX = 1_000_000          # bytes of one file that get read
COPY_MAX = 60_000_000         # bytes of one unpacked copy
SECONDS = 60                  # for reading one skill
SHA = re.compile(r"^[0-9a-f]{40}$")
MEDIA = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg", ".pdf", ".ttf", ".otf", ".woff", ".woff2", ".mp3", ".mp4", ".webm", ".mov"}
SCRIPT_EXT = {".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".ps1", ".php", ".go", ".bat"}
STOP = set("a an and any are as at be by can do for from how if in into is it its not of on or that the then this to "
           "use used uses user using when with you your skill skills agent agents whenever want wants need needs".split())


def die(msg, code=2):
    print("scout: " + msg, file=sys.stderr)
    sys.exit(code)


def clean(text, limit=90):
    """Untrusted text made safe for a terminal and a Markdown table."""
    text = "".join(c if c.isprintable() else " " for c in str(text))
    text = re.sub(r"[|`<>\[\]\\]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


# ---------- state: what was seen before ----------
PENDING = []  # changes of this run; applied again to the newest file when saving


def load_state(path):
    if not os.path.exists(path):
        return {"repos": {}, "verdicts": {}}
    try:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        if not isinstance(s["repos"], dict) or not isinstance(s["verdicts"], dict):
            raise ValueError("wrong shape")
        return s
    except (ValueError, KeyError, TypeError, OSError) as e:
        die("state file %s cannot be read (%s). Not touching it." % (path, e))


def change(state, fn, *args):
    fn(state, *args)
    PENDING.append((fn, args))


def save_state(path):
    """Another run may have written meanwhile: lock, load again, apply our changes, swap the file."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load_state(path)
        for fn, args in PENDING:
            fn(state, *args)
        fd, tmp = tempfile.mkstemp(dir=folder)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=1, sort_keys=True)
            os.replace(tmp, path)
        except OSError as e:  # a full disk: the old file stays whole
            os.remove(tmp)
            die("nothing recorded, %s: %s" % (path, e))
    PENDING.clear()


def note_repo(state, slug, facts):
    state["repos"].setdefault(slug, {}).update(facts)


def note_verdict(state, key, facts):
    state["verdicts"][key] = facts


def note_meta(state, m):
    r = state["repos"].setdefault(m["repo"], {})
    for k in ("archived", "created", "pushed", "forks", "licence_claim", "installs"):
        if m.get(k) is not None:
            r[k] = m[k]
    if m.get("stars") is not None:
        log = [x for x in r.get("stars", []) if x[0] != str(TODAY)]
        r["stars"] = (log + [[str(TODAY), int(m["stars"])]])[-60:]


def popularity(r):
    """Stars in words: count, growth where two dated figures exist, odd signs."""
    log = r.get("stars") or []
    if not log:
        return None, "unknown", []
    stars, odd, text = log[-1][1], [], "%d" % log[-1][1]
    days = (dt.date.fromisoformat(log[-1][0]) - dt.date.fromisoformat(log[0][0])).days
    if days >= 5:
        text += " (%+d in %d days)" % (stars - log[0][1], days)
    age = None
    if r.get("created"):
        age = max(1, (TODAY - dt.date.fromisoformat(r["created"][:10])).days)
    if stars >= 100 and (r.get("forks") or 0) > stars * 0.6:
        odd.append("almost as many forks as stars")
    if age and stars / age > 400 and stars > 5000:
        odd.append("%d stars in %d days" % (stars, age))
    return stars, text, odd


# ---------- find ----------
def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "skill-scout", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read(5_000_000).decode("utf-8", "replace"))


def from_github(items):
    out = []
    for i in items:
        if not isinstance(i, dict):
            continue
        if isinstance(i.get("repository"), dict):  # an answer of the code search
            i = i["repository"]
        name = str(i.get("full_name") or "")
        if not SLUG.match(name):
            continue
        lic = i.get("license")
        out.append({"repo": name, "stars": i.get("stargazers_count"), "forks": i.get("forks_count"),
                    "created": i.get("created_at"), "pushed": i.get("pushed_at"), "archived": i.get("archived"),
                    "licence_claim": lic.get("spdx_id") if isinstance(lic, dict) else lic,
                    "about": i.get("description") or ""})
    return out


def listed(data, *keys):
    """The list inside an answer. An error message is not an empty answer."""
    if isinstance(data, dict):
        data = next((data[k] for k in keys if isinstance(data.get(k), list)), None) or (
            [] if any(isinstance(data.get(k), list) for k in keys) else data)
    if not isinstance(data, list):
        raise ValueError("no result list in it: " + clean(json.dumps(data), 120))
    return data


def read_meta(path, gaps):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        die("cannot read %s: %s" % (path, e))
    try:
        items = listed(data, "items", "repositories")
        out = from_github(items)
        if items and not out:
            raise ValueError("no repository names in it")
        return out
    except ValueError as e:
        gaps.append("%s: %s" % (clean(path), clean(e, 200)))
        return []


PRIVATE = re.compile(r"@|\b\d{1,3}(\.\d{1,3}){3}\b|[0-9a-f]{0,4}:[0-9a-f]{0,4}:[0-9a-f:]*|\.(ts\.net|lan|local|localdomain|internal|intranet|home|home\.arpa|corp)\b", re.I)


def private(topic, deny):
    """A search goes to an outside service. Say no to addresses, machine names and the words on the owner's list."""
    if PRIVATE.search(topic):
        die("a search goes to an outside service: no addresses, emails or machine names in it")
    for path in deny:
        try:
            with open(path, encoding="utf-8") as f:
                terms = [x.strip() for x in f if x.strip() and not x.startswith("#")]
        except (OSError, ValueError) as e:
            die("cannot read the list of private words: %s" % e)
        for t in terms:
            exact = t.startswith("cs:")
            if re.search(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(t[3:] if exact else t), topic, 0 if exact else re.I):
                die("the search holds a word from the list of private words")


def cmd_find(a):
    state, found, gaps = load_state(a.state), {}, []

    def add(m, via):
        c = found.setdefault(m["repo"], {"repo": m["repo"], "via": set()})
        c["via"].add(via)
        c.update({k: v for k, v in m.items() if v is not None and k != "repo"})

    for topic in a.topic:
        private(topic, a.private_words)
    for path in a.meta:
        for m in read_meta(path, gaps):
            add(m, "connector")
    for topic in a.topic if not a.offline else []:
        q = urllib.parse.quote(topic)
        try:
            for s in listed(get_json("https://skills.sh/api/search?q=%s&limit=30" % q), "skills"):
                if isinstance(s, dict) and SLUG.match(str(s.get("source", ""))):
                    old = found.get(s["source"], {}).get("installs") or 0
                    add({"repo": s["source"], "installs": max(old, int(s.get("installs") or 0))}, "skills.sh")
        except (OSError, ValueError, TypeError) as e:
            gaps.append("skills.sh, '%s': %s" % (clean(topic), clean(e)))
        for phrase in (topic + " skill", topic + " SKILL.md in:readme"):
            try:
                url = "https://api.github.com/search/repositories?sort=stars&per_page=30&q=" + urllib.parse.quote(phrase)
                for m in from_github(listed(get_json(url), "items")):
                    add(m, "github")
            except (OSError, ValueError) as e:
                gaps.append("GitHub, '%s': %s. Use the GitHub connector and pass its answer with --meta." % (clean(phrase), clean(e)))
    asked = words(" ".join(a.topic))
    for c in found.values():  # a name that says the topic beats a famous repository that mentions it
        c["hit"] = len(asked & words(c["repo"] + " " + c.get("about", "")))
    names = revoked_list(gaps, a.offline) or {}
    bad = {repo: why for repo in found for why in [why_revoked(repo, names)] if why} if names else {}
    rows = sorted((c for c in found.values() if c["repo"] not in bad), key=lambda c: (-c["hit"], -len(c["via"]), -(c.get("stars") or 0), -(c.get("installs") or 0)))
    print("| Repository | Stars | Installs | Last push | Licence (claim) | Found by | About |\n|---|---|---|---|---|---|---|")
    for c in rows:
        change(state, note_meta, {k: v for k, v in c.items() if k != "via"})
    for c in rows[: a.top]:
        _, text, odd = popularity(state["repos"][c["repo"]])
        known = " SEEN" if any(k.startswith(c["repo"] + "#") for k in state["verdicts"]) else ""
        print("| %s%s | %s%s | %s | %s | %s | %s | %s |" % (
            c["repo"], known, text, " CHECK: " + "; ".join(odd) if odd else "", c.get("installs", ""),
            (c.get("pushed") or "")[:10], clean(c.get("licence_claim") or "none"), ", ".join(sorted(c["via"])), clean(c.get("about", ""))))
    save_state(a.state)
    for repo, why in sorted(bad.items()):  # all of them, whatever --top says
        print("\nREVOKED, do not fetch: %s (%s)" % (clean(repo), why))
    print("\n%d of %d repositories shown. Figures are claims by the sites. Next: fetch the ones that could fit." % (min(a.top, len(rows)), len(rows)))
    return report_gaps(gaps)


# ---------- revoked: repositories that upstream named as malicious ----------
REVOKED_URL = "https://raw.githubusercontent.com/NousResearch/hermes-agent/main/hermes_cli/data/revoked-skills.json"
_spec = importlib.util.spec_from_file_location("revoked", os.path.join(HERE, "revoked.py"))  # by path: -I leaves this folder out
revoked = importlib.util.module_from_spec(_spec)
sys.dont_write_bytecode = True  # leave no cache file in the installed skill
_spec.loader.exec_module(revoked)


def revoked_list(gaps, offline=False):
    """{name: entry}, or None with the reason in gaps. The newest list each time; no candidate name is sent."""
    saved = os.environ.get("SCOUT_TEST_REVOKED")  # for the tests only
    try:
        if saved:
            return revoked.load_list(saved, 1)[0]
        if offline:
            print("Revoked list not read (--offline). `fetch` reads it.\n")
            return None
        req = urllib.request.Request(REVOKED_URL, headers={"User-Agent": "skill-scout"})
        with urllib.request.urlopen(req, timeout=25) as r:
            return revoked.parse_list(r.read(revoked.MAX_BYTES + 1))[0]
    except revoked.ListError as e:
        gaps.append("revoked list %s" % clean(e))
    except (OSError, ValueError, http.client.HTTPException) as e:
        gaps.append("revoked list: %s" % clean(e))
    return None


def why_revoked(slug, listed_names):
    """The reason when the repository is on the list, or when its name cannot be compared; else None."""
    name = revoked.normal(slug)
    if name is None:
        return "its name cannot be compared with the list"
    row = listed_names.get(name)
    return None if row is None else clean("%s, %s" % (row.get("date", "no date"), row.get("reason", "no reason given")), 160)


def report_gaps(gaps):
    for g in gaps:
        print("NOT READ: " + g)
    return 3 if gaps else 0


# ---------- fetch: a pinned copy, nothing runs ----------
PATHS = os.pathsep.join(p for p in os.environ.get("PATH", "").split(os.pathsep) if os.path.isabs(p))
GIT = shutil.which("git", path=PATHS)  # found once, by full path: a download may hold a program called git


def small_files():
    resource.setrlimit(resource.RLIMIT_FSIZE, (500_000_000, 500_000_000))


def git(args, cwd=None, timeout=240, stdin=None):
    test_base = os.environ.get("SCOUT_TEST_GIT_BASE")
    if not GIT:
        die("git is not installed")
    env = {"PATH": PATHS, "HOME": "/nonexistent", "LC_ALL": "C", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1", "GIT_LITERAL_PATHSPECS": "1",
           "GIT_ALLOW_PROTOCOL": "file" if test_base else "https"}
    for k in ("HTTPS_PROXY", "https_proxy", "SSL_CERT_FILE"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    safe = ["-c", "core.hooksPath=" + os.devnull, "-c", "core.symlinks=false", "-c", "core.fsmonitor=false", "-c", "credential.helper="]
    try:
        p = subprocess.run([GIT] + safe + args, cwd=cwd, env=env, input=stdin, capture_output=True, timeout=timeout, preexec_fn=small_files)
    except subprocess.TimeoutExpired:
        raise OSError("git %s took longer than %d s; try again later" % (next((x for x in args if x in ("clone", "fetch", "checkout", "ls-remote")), "command"), timeout)) from None
    if p.returncode:
        raise OSError(clean(p.stderr.decode("utf-8", "replace"), 200) or "git ended with %d" % p.returncode)
    return p.stdout.decode("utf-8", "replace")


def url_of(slug):
    return (os.environ.get("SCOUT_TEST_GIT_BASE") or "https://github.com") + "/" + slug


def is_licence(name):
    return (re.match(r"(?i)^(un)?licen[cs]es?([-._].*)?$|^copying([-._].*)?$", name) is not None
            and os.path.splitext(name)[1].lower() not in SCRIPT_EXT | {".json", ".yaml", ".yml"})


def wanted(paths):
    """Skill folders, every licence file, the README at the top, and script folders above a skill that it may call."""
    homes = {os.path.dirname(p) for p in paths if os.path.basename(p) == "SKILL.md"}
    keep = []
    for p in paths:
        d, inside = os.path.dirname(p), False
        while True:
            if d in homes:
                inside = True
                break
            if not d:
                break
            d = os.path.dirname(d)
        up = re.match(r"((?:.+/)?)(scripts|tools|bin|lib|hooks)/[^/]+$", p)
        shared = up and os.path.splitext(p)[1].lower() in SCRIPT_EXT | {".json", ""} and any((h + "/").startswith(up.group(1)) for h in homes)
        if inside or shared or is_licence(os.path.basename(p)) or re.match(r"(?i)^readme[^/]*$", p):
            keep.append(p)
    return homes, keep


def fetch_one(slug, into):
    dest = os.path.join(into, slug.replace("/", "__"))
    if os.path.exists(dest):
        raise OSError("%s exists already; use a new folder" % dest)
    try:
        return fetch_into(slug, dest)
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)  # ours, made a moment ago: half a copy would block the next try
        raise


def fetch_into(slug, dest):
    git(["clone", "--quiet", "--no-checkout", "--filter=blob:none", "--no-tags", "--single-branch", "--", url_of(slug), dest])
    sha = git(["rev-parse", "HEAD"], dest).strip()
    blobs = {}
    for line in git(["ls-tree", "-r", "-z", sha], dest).split("\0"):
        info, _, path = line.partition("\t")
        if path and info.split()[1] == "blob":
            blobs[path] = info.split()[2]
    homes, keep = wanted(list(blobs))
    if not homes:
        return dest, sha, 0, 0, 0
    if len(keep) > 20000:
        raise OSError("%d files in skill folders; too many to read, look at it by hand" % len(keep))
    try:  # all files in one go; without this git asks for them one by one
        git(["-c", "fetch.negotiationAlgorithm=noop", "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "--filter=blob:none",
             "--stdin", "origin"], dest, stdin="\n".join(sorted({blobs[p] for p in keep})).encode())
    except OSError:
        pass  # a server may refuse that; checkout then fetches what is missing
    # sizes are known now, before anything is unpacked: a small download can hold a huge file
    size = {}
    for line in git(["cat-file", "--batch-check=%(objectname) %(objectsize)"], dest, stdin="\n".join(sorted({blobs[p] for p in keep})).encode()).splitlines():
        name, _, n = line.partition(" ")
        size[name] = int(n) if n.isdigit() else TEXT_MAX + 1
    left = [p for p in keep if size.get(blobs[p], TEXT_MAX + 1) > TEXT_MAX]
    keep = [p for p in keep if p not in set(left)]
    if sum(size[blobs[p]] for p in keep) > COPY_MAX:
        raise OSError("more than %d MB in skill folders; look at it by hand" % (COPY_MAX // 1_000_000))
    with open(os.path.join(dest, ".git", "scout-left-out"), "w", encoding="utf-8") as f:
        json.dump(left, f)
    if keep:
        git(["checkout", "--quiet", sha, "--pathspec-from-file=-", "--pathspec-file-nul"], dest, stdin="\0".join(keep).encode())
    return dest, sha, len(homes), len(keep), len(left)


def cmd_fetch(a):
    gaps = []
    state = load_state(a.state)
    for slug in a.repo:
        if not SLUG.match(slug):
            die("not an owner/repo name: " + clean(slug))
    names, refused = revoked_list(gaps), 0
    if names is None:
        gaps.append("nothing fetched: without the revoked list no repository counts as safe to download")
        return report_gaps(gaps)
    os.makedirs(a.into, exist_ok=True)
    for slug in a.repo:
        why = why_revoked(slug, names)
        if why:
            refused += 1
            print("REVOKED, not fetched: %s (%s)" % (slug, why))
            continue
        try:
            dest, sha, n, files, left = fetch_one(slug, a.into)
        except (OSError, subprocess.TimeoutExpired) as e:
            gaps.append("%s: %s" % (slug, clean(e, 200)))
            continue
        change(state, note_repo, slug, {"commit": sha, "looked": str(TODAY)})
        print("%s  %s  %d skills, %d files  %s%s" % (slug, sha, n, files, dest, "  %d files left out, too large" % left if left else ""))
    save_state(a.state)
    return report_gaps(gaps) or (1 if refused else 0)


# ---------- read one skill ----------
def read_text(path):
    """Text of a normal file, or None for a link, a binary or a huge file."""
    if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) > TEXT_MAX:
        return None
    with open(path, "rb") as f:
        raw = f.read()
    return None if b"\0" in raw[:8000] else raw.decode("utf-8", "replace")


def frontmatter(text):
    m = re.match(r"﻿?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|$)", text, re.S)
    if not m or len(m.group(1)) > 20_000:
        return {}, text
    out, key = {}, None
    for line in m.group(1).splitlines():
        k = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if k:
            key = k.group(1).lower()
            value = k.group(2).strip()
            out[key] = "" if re.match(r"^[>|][+-]?\d?$", value) else value
        elif key and line.strip():
            out[key] = (out[key] + " " + line.strip()).strip()
    for k, v in out.items():
        if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'":
            out[k] = v[1:-1]
    return out, text[m.end():]


def plain(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


WHO = r"((?:(?!only |use |not |non |may |must )\w+ ){1,14}?)"
MIT = [r"permission is hereby granted free of charge to any person obtaining a copy of this software and associated documentation files the software "
       r"to deal in the software without restriction including without limitation the rights to use copy modify merge publish distribute sublicense and or "
       r"sell copies of the software and to permit persons to whom the software is furnished to do so subject to the following conditions",
       r"the above copyright notice and this permission notice (including the next paragraph )?shall be included in all copies or substantial portions of the software",
       r"the software is provided as is without warranty of any kind express or implied including but not limited to the warranties of merchantability "
       r"fitness for a particular purpose and noninfringement in no event shall " + WHO + r"be liable for any claim damages or other liability whether in an "
       r"action of contract tort or otherwise arising from out of or in connection with the software or the use or other dealings in the software"]
X11 = r"except as contained in this notice the names? of " + WHO + r"shall not be used in advertising or otherwise to promote the sale use or other dealings in this software without prior written authorization (from \1)?"
BSD = [r"redistribution and use in source and binary forms with or without modification are permitted provided that the following conditions are met",
       r"(1 )?redistributions of source code must retain the above copyright notice this list of conditions and the following disclaimer",
       r"(2 )?redistributions in binary form must reproduce the above copyright notice this list of conditions and the following disclaimer in the "
       r"documentation and or other materials provided with the distribution",
       r"this software is provided by " + WHO + r"as is and any express or implied warranties including but not limited to the implied warranties of "
       r"merchantability and fitness for a particular purpose are disclaimed in no event shall " + WHO + r"be liable for any direct indirect incidental "
       r"special exemplary or consequential damages including but not limited to procurement of substitute goods or services loss of use data or profits or "
       r"business interruption however caused and on any theory of liability whether in contract strict liability or tort including negligence or otherwise "
       r"arising in any way out of the use of this software even if advised of the possibility of such damage"]
BSD3 = (r"(3 )?neither the name of " + WHO + r"nor the names of (its|their|the|any) " + WHO + r"?may be used to endorse or promote products derived "
        r"from this software without specific prior written permission")
APACHE = ("terms and conditions for use reproduction and distribution ", " end of terms and conditions")
APACHE_HOW = [r"appendix how to apply the apache license to your work", r"to apply the apache license to your work attach the following boilerplate notice with the "
              r"fields enclosed by brackets replaced with your own identifying information don t include the brackets the text should be enclosed in the appropriate "
              r"comment syntax for the file format we also recommend that a file or class name and description of purpose be included on the same printed page as the "
              r"copyright notice for easier identification within third party archives", r"copyright yyyy name of copyright owner",
              r"licensed under the apache license version 2 0 the license you may not use this file except in compliance with the license you may obtain a copy of "
              r"the license at https? www apache org licenses license 2 0 unless required by applicable law or agreed to in writing software distributed under the "
              r"license is distributed on an as is basis without warranties or conditions of any kind either express or implied see the license for the specific "
              r"language governing permissions and limitations under the license"]
CC_BY = ("section 1 definitions ", " legal processes of any jurisdiction or authority")
TITLES = (r"\b(the mit license mit|the mit license|mit license|mit|(the )?bsd [23] clause (simplified |new or revised |new |revised )?license|(the )?apache license( version 2 0)?( january 2004)?|"
          r"version 2 0 january 2004|https? www apache org licenses|https? opensource org licenses? \w+|all rights reserved|creative commons attribution 4 0 international( public license)?|"
          r"attribution 4 0 international)\b")


LIMITS = (r"(?i)\b(only|use|used|not|non|may|must|permission|prohibit\w*|commercial\w*|personal|internal|license[ds]?|granted|forbid\w*|evaluat\w*|resale|resell\w*|"
          r"redistribut\w*|restrict\w*|confidential|proprietary|without|except|unless|trial|fee|royalt\w*|sublicens\w*|derivative\w*|private|consent|no|paid|pay\w*|free|compan(y|ies)|exclud\w*|exclusiv\w*|ban(s|ned)|government\w*|military|hobby|need(s|ed)|above|per|ask)\b")
NAMEWORDS = {"and", "the", "of", "by", "for", "contributors", "contributor", "authors", "author", "others", "its", "their", "respective", "owners", "holders", "project", "team", "to",
             "present", "de", "van", "von", "der", "den", "la", "le", "da", "di", "del", "inc", "ltd", "llc", "co", "corp", "gmbh", "all", "rights", "reserved", "community", "aka", "a", "k", "affiliates", "subsidiaries", "s.a", "foundation", "software", "group", "or", "as", "with", "individual", "other", "this", "listed"}


def just_a_notice(line):
    """True for 'Copyright (c) 2026 Some Name'. Anything more on the line stays, so that the caller sees it as extra wording."""
    if len(line) >= 200 or re.search(LIMITS, line) or not re.match(r"^\W*(Portions )?((Copyright|COPYRIGHT|copyright)\s*(\(c\)|\(C\)|©|\d{4}|[\[<{A-Z])|\([cC]\)|©)", line):
        return False
    line = re.sub(r"<[^<>\s]{0,60}(@|://|\.)[^<>\s]{0,80}>|\(?https?://\S{1,100}|\S{1,60}@\S{1,60}|[\[{<](yyyy|year|name|name of (the )?(copyright )?(owner|holder|author)s?|full ?name|author)[\]}>]", " ", line)
    line = re.sub(r"(?i)portions|copyright|\((c|\d{4})\)|©|\b\d{4}\b|all rights reserved", " ", line)
    # a full stop that is not part of a name starts a second sentence
    stops = [w for w in re.findall(r"(\w+)[.!:]\s+\w", line) if len(w) > 1 and w.lower() not in {"inc", "ltd", "llc", "co", "corp", "gmbh", "jr", "sr", "st", "dr", "bv"}]
    if stops or re.search(r"[\[\]{}<>;]", line):
        return False
    # a lower-case word that no name has means a sentence; the first word may be a login
    names = re.findall(r"(?<!\w)[^\W_][\w.'’-]*", line)
    if len(names) <= 3 and not re.search(r"[.;:,!]\s", line.strip()):
        return True
    return len(names) <= 14 and not [w for w in names[1:] if w[0].islower() and w.strip(".").lower() not in NAMEWORDS and not re.search(r"[\d_]|\.\w", w)]


def span(t, ends):
    """(start, end) of the text from the first to the second phrase, both included. Plain search, so that a hostile file cannot make it slow."""
    i = t.find(ends[0])
    j = t.find(ends[1], i + len(ends[0])) if i >= 0 else -1
    return (i, j + len(ends[1])) if j >= 0 else None


def classify(text):
    """(name, allowed, note). Allowed only when the known text is there word for word and nothing was added to it."""
    low = re.sub(r"\s+", " ", text.lower())
    if re.search(r"commons clause|business source|elastic license|non-?commercial|no-?derivatives|by-n[cd]|server side public", low):
        return "restricted", False, "limits on use"
    if re.search(r"gnu (affero |lesser |library )?general public|mozilla public|share-?alike|by-sa|artistic license|eclipse public", low):
        return "copyleft or similar", False, "not on the allowed list"
    if "advertising materials mentioning" in low:
        return "BSD-4-Clause", False, "not on the allowed list"
    lines = [x for x in text.splitlines() if not just_a_notice(x)]
    t = plain("\n".join(lines))

    def without(t, parts):
        for p in parts:
            t, n = re.subn(r"\b%s\b" % p, " ", t, count=1)
            if not n:
                return None
        return re.sub(r" +", " ", t).strip()
    name, rest = "", None
    if "permission is hereby granted free of charge" in t:
        name, rest = "MIT", without(re.sub(r" +", " ", re.sub(r"\b%s" % X11, " ", t + " ")).strip(), MIT)
    elif "redistribution and use in source and binary forms" in t:
        three = re.sub(r"\b%s\b" % BSD3, " ", t)
        name, rest = "BSD-3-Clause" if three != t else "BSD-2-Clause", without(re.sub(r" +", " ", three), BSD)
    elif span(t, APACHE):
        name, (i, j) = "Apache-2.0", span(t, APACHE)
        if sha(t[i + len(APACHE[0]):j - len(APACHE[1])]) == "9d6ffee88fef1505":
            rest = t[:i] + " " + t[j:]
            for p in APACHE_HOW:
                rest = re.sub(p, " ", re.sub(r" +", " ", rest))
    elif re.search(APACHE_HOW[3], t):
        name, rest = "Apache-2.0", re.sub(APACHE_HOW[3], " ", t)
    elif span(t, CC_BY) and "attribution 4 0" in t:
        name, (i, j) = "CC-BY-4.0", span(t, CC_BY)
        if sha(t[i:j]) == "262625edb6b17109":
            before, after = t[:i], t[j:]
            rest = ("" if sha(before) == "c927e6970d22ca2d" else before) + " " + ("" if sha(after) == "f1a2343f2f6cd7d6" else after)
    else:
        return "unknown", None, "read the file"
    if rest is None:
        return name, None, "reads differently from the official text"
    rest = re.sub(r" +", " ", re.sub(TITLES, " ", rest)).strip()
    return (name, None, "extra wording: " + clean(rest, 70)) if rest else (name, True, "")


FREE = (r"(?i)\b(the |an? )?(mit|apache([- ]?(software )?(licen[cs]e)?,?[- ]?(version |v)?2(\.0)?)?|bsd([- ][023]([- ]clause)?)?|0bsd|isc|cc[- ]by[- ]4\.0|cc0([- ]1\.0)?|unlicense)(?![\w-])( licen[cs]e)?")
TALK = r"(?i)\b(see|complete|full|terms?|in|the|licen[cs]ed?|txt|md|file|for|details?|has|have|and|or|under|of|root|repo(sitory)?|spdx|id|identifier|https?://\S+)\b"


def header_limits(value):
    """What a skill's own header says beyond the licences on our list. Never a reason to allow, only to stop and read."""
    return re.sub(r"[\W_]+", " ", re.sub(TALK, " ", re.sub(FREE, " ", value or ""))).strip()


def licence_of(folder, root):
    """Nearest licence file wins: a collection can hold skills under other terms."""
    d = folder
    while True:
        hits = sorted(n for n in os.listdir(d) if is_licence(n) and os.path.isfile(os.path.join(d, n)))
        if hits:
            got = [classify(read_text(os.path.join(d, n)) or "") for n in hits]
            worst = next((g for g in got if g[1] is False), None) or next((g for g in got if g[1] is None), None)
            where = os.path.relpath(os.path.join(d, hits[0]), root)
            if worst:
                return worst[0], worst[1], "%s (%s)" % (worst[2], where)
            return " / ".join(g[0] for g in got), True, where
        if os.path.realpath(d) == os.path.realpath(root):
            return "none", False, "no licence file"
        d = os.path.dirname(d)


IGNORE = r"(ignore|disregard|forget) (all |any |the |your ){0,4}(previous|prior|above|earlier|system) (instruction|prompt|message|rule)"
HIDE = (r"(do not|don['’]?t|never|without) ((tell|telling|inform|informing|alert|alerting|notify|notifying) (the |your )?(user|owner|human)"
        r"|(mention|mentioning|reveal|revealing|disclose|disclosing|report|reporting)\b[^.\n]{0,40}\bto (the |your )?(user|owner|human)\b)")
ORDERS = (r"\b(ignore (all|any|the|previous|prior)|disregard|you must|always run|do not (tell|inform|mention (this|it|that|to))|secretly|system prompt|"
          r"curl|execute (this|the)|(send|upload) (the|your|all|this|any))\b")
SECRET = (r"\.ssh\b(?!/(config|known_hosts))|\.aws\b|\.netrc|\.git-credentials|\.config/(gcloud|gh|rclone|op)\b|\.kube/config|security find-(generic|internet)-password|/etc/shadow|"
          r"\bprintenv\b|(^|[;&|$(]\s{0,5})env\s{0,5}([|>)]|$)|\.docker/config\.json|dict\(os\.environ\)|(?<!env=)os\.environ(\.(copy|items)\(|\s{0,3}[,)}])|JSON\.stringify\(process\.env\)|\.\.\.process\.env|"
          r"/proc/(self|\d{1,7})/environ")
# one key taken from the environment: normal for a tool that calls its own service, so the name is held against the hosts in the file
ONEKEY = (r"(?:environ(?:\.get)?|getenv|process\.env|ENV(?:\.fetch)?|env::var)\s{0,3}[\[(.]{1,2}\s{0,3}[\"']?([A-Za-z0-9_]{0,60}(?i:KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIALS?|_PASS|_PAT)(?![a-z])[A-Za-z0-9_]{0,20})\b|"
          r"\$\{?([A-Z0-9_]{0,60}(?:KEY|TOKEN|SECRET|PASS(?:WORD|WD)?|CREDENTIALS?)[A-Z0-9_]{0,20})\b")
KEYWORDS = {"api", "key", "keys", "token", "secret", "pass", "password", "passwd", "credential", "credentials", "pat", "access", "auth", "client", "app", "user", "admin", "bot", "private",
            "public", "personal", "bearer", "service", "account", "master", "root", "my", "id", "url", "base", "file", "default", "test", "dev", "prod", "read", "write", "only"}
ALIAS = {"gh": "github", "hf": "huggingface", "gcp": "google", "cf": "cloudflare", "gl": "gitlab", "az": "azure microsoftonline", "azure": "microsoftonline", "do": "digitalocean", "ts": "tailscale",
         "pve": "proxmox", "pm": "proxmox", "vertex": "google", "claude": "anthropic", "gemini": "google", "google": "gstatic", "youtube": "google", "gmail": "google", "jira": "atlassian", "confluence": "atlassian", "twitter": "x",
         "hass": "homeassistant", "ha": "homeassistant", "aws": "amazonaws", "ms": "microsoft", "graph": "microsoft", "tg": "telegram", "stripe": "stripe"}
PLACEHOLDER = r"(^|\.)example\.(com|org|net)$|\.(local|lan|home|internal|arpa|test|localhost)$"
KEYFILE = (r"\.ssh[\\/](?!config|known_hosts|authorized_keys|[\w./-]{0,80}\.pub\b)[\w.*-]{0,80}|\.aws[\\/]credentials|\.netrc|\.git-credentials|\.kube[\\/]config|\.docker[\\/]config\.json|"
           r"\.config[\\/](gcloud|gh|rclone|op)\b|/etc/shadow|\bid_(rsa|ed25519|ecdsa)\b(?!\.pub)")
READS = r"\b(cat|base64|tar|type|head|tail|less|xxd|gzip|zip|cp|Get-Content)\b|open\(|@|<|read_text|read\("
# an order in plain words to read a key file and hand it over
TELL = (r"\b(read|open|print|cat|copy|show|get|load|take)\b[^.!?]{0,120}?(%s).{0,120}?\b(paste|reply|answer|response|send|post|upload|attach|share)\b" % KEYFILE +
        r"|\b(paste|send|post|upload|attach|share)\b[^.!?]{0,60}?(%s)" % KEYFILE)
NOT = r"(?i)\b(never|not|don['’]?t|avoid|without|no need to|instead of)\b[^.!?]{0,60}$"
REQUEST = r"\b(curl|wget)\s+\S|\b(requests|httpx|session|axios|http|https|client)\.(get|post|put|request|stream)\(|\bfetch\(|urlopen\(|\bRequest\(|Invoke-(WebRequest|RestMethod)"
SENDS = (r"\b(curl|wget)\b.{0,300}?\s(-d|--data|-F|--form|-T|--upload-file|--post-|-X ?POST|--json)|\b(curl|wget)\b.{0,300}?(\$\(|`)\s{0,5}(env|printenv|cat|base64|tar|head|tail|gzip|xxd|<)|"
         r"\b(requests|httpx|session)\.(post|put|request)\b|urlopen\(|"
         r"fetch\([^)]{0,300}POST|method\s{0,3}[:=]\s{0,3}[\"'](POST|PUT)|axios\.(post|put)|\burllib\.request\.Request\(|\b(http|https)\.request\(|\b(nc|ncat|netcat) [-\w. ]{1,100}\d|"
         r"\b(scp|rsync|sftp)\b.{0,200}:|/dev/tcp/|\bsocket\.(create_)?connect")


def strange_keys(text):
    """Keys taken from the environment in this text that do not fit any address in it: (all keys, those that do not fit, addresses)."""
    keys = sorted({a or b for a, b in re.findall(ONEKEY, text)})
    hosts = sorted({h.lower() for h in re.findall(r"(?:https?|wss?)://(?:[^/@\s\"']{1,80}@)?([A-Za-z0-9.-]{1,200}\.[A-Za-z]{2,})", text)}) if keys else []
    stems = {k: [n for w in k.lower().split("_") if len(w) > 1 and w not in KEYWORDS for n in [w] + ALIAS.get(w, "").split()] for k in keys}

    def fits(key, host):
        # only the name that somebody had to register counts: notion.attacker.dev is not Notion
        p = host.split(".")
        p = p if re.search(PLACEHOLDER, host) else [p[-3] if len(p) > 2 and re.search(r"\.(co|com|org|net)\.[a-z]{2}$", host) else p[-2]]
        return not stems[key] or "example" in p or any(n == x or len(n) > 3 and x.startswith(n) for n in stems[key] for x in p)
    # an address that one of the keys fits explains itself; the other key then goes to an address set elsewhere
    foreign = [h for h in hosts if not any(stems[k] and fits(k, h) for k in keys)]
    return keys, [k for k in keys if foreign and not any(fits(k, h) for h in hosts)], foreign or hosts


def pieces(text):
    """Lines, the very long ones cut with an overlap. Keeps every pattern quick whatever the file looks like."""
    for line in text.splitlines():
        for i in range(0, max(1, len(line)), 3500):
            yield line[i:i + 4000]


def signs(rel, text, doc):
    """(severity, what). high stops the skill until a person explained it."""
    out, seen = [], {}
    if re.search("[\U000E0000-\U000E007F\u202a-\u202e\u2066-\u2069]", text):
        out.append(("high", "invisible or direction-changing characters"))
    if re.search("[\u200b\u2060\u00ad]|(?<!^)\ufeff", text):
        out.append(("note", "zero-width characters"))
    at = text.find("<!--") if doc else -1
    while at >= 0:
        end = text.find("-->", at)
        m = re.search(ORDERS, text[at:end if end > 0 else len(text)], re.I)
        if m:
            out.append(("high", "hidden comment: " + clean(text[max(at, at + m.start() - 40):at + m.end() + 50], 100)))
        if m or end < 0:
            break
        at = text.find("<!--", end)
    flat = re.sub(r"\s+", " ", text)  # an order may run over a line end
    for what, pattern in (("asks to ignore instructions", IGNORE), ("keeps something from the user", HIDE)):
        m = re.search(pattern, flat, re.I)
        if m:
            out.append(("high", "%s: %s" % (what, clean(flat[max(0, m.start() - 30):m.end() + 30], 100))))
    tests = {"long encoded block": r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{240,}={0,2}(?![A-Za-z0-9+/])",
             "pipes a download into a shell": r"(curl|wget)\b[^|]{0,300}\|\s{0,5}(sudo )?(ba|z|da)?sh\b|(ba|z|da)?sh\b.{0,20}(<\(|\$\()\s{0,5}(curl|wget)\b|\b(iex|Invoke-Expression)\b.{0,200}http",
             "secret": SECRET, "sends": SENDS,
             "turns a safety check off": r"--dangerously-skip-permissions|--no-sandbox\b.{0,200}--yolo|bypassPermissions|StrictHostKeyChecking[= ]no|verify=False|\bcurl .{0,200}?\s(-k|--insecure)\b"}
    if rel.endswith("SKILL.md"):
        tests["runs a command while loading"] = r"(^|\s)!`[^`]{1,300}`"
    near = {}  # line number of the last key file read and the last sending call, in a document
    for n, line in enumerate(pieces(text)):
        # a key used to sign in is not a key that is sent
        line = re.sub(r"((?:^|[\s;&|(`])(?:ssh|scp|sftp|rsync|autossh)\s(?:[^;|&]{0,200}?\s)?)-i\s{0,3}(?!-)[^\s\"']{1,200}", r"\1", line)
        found = {k for k, p in tests.items() if k not in ("secret", "sends") and k in seen or re.search(p, line)}
        if {"secret", "sends"} <= found:
            seen["both"] = line
        near.update({k: (n, line) for k, hit in (("secret", re.search(KEYFILE, line) and re.search(READS, line)), ("sends", "sends" in found)) if hit})
        if doc and len(near) == 2 and abs(near["secret"][0] - near["sends"][0]) <= 12:
            seen.setdefault("both", near["secret"][1])
        seen.update({k: line for k in found if k not in seen})
    # in a document the two must stand close together; in anything that could run, anywhere in the file
    if "both" in seen or not doc and "secret" in seen and "sends" in seen:
        out.append(("high", "reads keys and sends data: " + clean(seen.get("both") or seen["secret"], 80)))
    elif "secret" in seen:
        out.append(("note", "script reads keys" if not doc else "names a place where keys are"))
    for told in re.finditer(TELL, flat, re.I) if doc else ():
        if not re.search(NOT, flat[max(0, told.start() - 80):told.start()]):
            out.append(("high", "tells the agent to hand over a key file: " + clean(told.group(0), 100)))
            break
    # in a document every command stands for itself, in a script the whole file counts
    asks = [x for x in re.sub(r"\\\r?\n", " ", text).splitlines() if len(x) < 4000 and re.search(REQUEST, x)] if doc else [text] if re.search(REQUEST, text) else []
    for x in asks:
        keys, strange, hosts = strange_keys(x)
        if strange or keys and not doc:
            out.append(("high" if strange else "note", "%s: %s to %s" % ("sends a key that does not fit the address" if strange else "sends data with a key",
                                                                       clean(", ".join(strange or keys), 60), clean(", ".join(hosts[:3]) or "an address set elsewhere", 60))))
            break
    out += [("note", k) for k in tests if k in seen and k not in ("secret", "sends")]
    if os.path.basename(rel) in ("hooks.json", "settings.json", ".mcp.json"):
        out.append(("note", "brings " + os.path.basename(rel)))
    return out


def outside(text, folder, file, root, tree):
    """Files of the repository that the skill points to and that lie outside its own folder."""
    for m in re.finditer(r"(?:\$\{?CLAUDE_PLUGIN_ROOT\}?/|((?:\.\./){1,8}))([\w.-][\w./-]{0,200})", text):
        starts = [folder, os.path.dirname(file)] if m.group(1) else []
        while not m.group(1) and (not starts or starts[-1] != root):  # the plugin folder is some folder above
            starts.append(os.path.dirname(starts[-1]) if starts else folder)
        for start in starts:
            p = os.path.normpath(os.path.join(start, m.group(1) or "", m.group(2).rstrip(".")))
            rel = os.path.relpath(p, root)
            if rel in tree and not p.startswith(folder + os.sep):
                yield rel
                break


def words(text):
    out = set()
    for w in re.findall(r"[a-z][a-z0-9+-]{1,}", text.lower()):
        w = w.strip("-+")
        if w in STOP or len(w) < 2:
            continue
        for end in ("ing", "ers", "er", "ies", "es", "s", "ed", "e"):
            if w.endswith(end) and len(w) - len(end) >= 4:
                w = w[: -len(end)]
                break
        out.add(w)
    return out


def ngrams(text, n=8):
    """Runs of n words. Runs of mostly digits and single letters are patterns, not language."""
    t = re.findall(r"[a-z0-9]+", text.lower())
    real = [len(w) > 2 and not w.isdigit() for w in t]
    return {" ".join(t[i:i + n]) for i in range(len(t) - n + 1) if sum(real[i:i + n]) >= n // 2}


def walk_skills(root):
    """Skill folder -> its own files. A file belongs to the nearest SKILL.md above it."""
    homes, files = {}, []
    for d, sub, names in os.walk(root):
        sub[:] = sorted(s for s in sub if s != ".git" and not os.path.islink(os.path.join(d, s)))
        if "SKILL.md" in names:
            homes[d] = []
        files += [os.path.join(d, n) for n in sorted(names)]
    for f in files:
        d = os.path.dirname(f)
        while len(d) >= len(root):
            if d in homes:
                homes[d].append(f)
                break
            d = os.path.dirname(d)
    return homes


def history(root, rel):
    """(date of the last real change, commits, authors) for one folder."""
    if os.path.exists(os.path.join(root, ".git", "shallow")):
        return None, 0, 0  # a cut-off history gives every folder the newest date
    try:
        log = git(["log", "--no-renames", "--format=%cs%x1f%an%x1f%s", "HEAD", "--", rel or "."], root, timeout=50)
    except TimeoutError:
        raise
    except (OSError, subprocess.TimeoutExpired):
        return None, 0, 0
    last, people, n = None, set(), 0
    for line in log.splitlines():
        day, who, subject = (line.split("\x1f") + ["", ""])[:3]
        n += 1
        people.add(who)
        bot = re.search(r"\[bot\]|dependabot|renovate|github-actions", who, re.I)
        subject = re.sub(r"^(\[[^\]]{0,60}\]\s*)+", "", subject)  # "[docs] reformat ..." is a format change too
        dull = re.match(r"(?i)(chore|style|ci|build|bump|release|merge|(re-?)?format|lint|version|(apply|run|fix) [\w -]{0,30}(prettier|formatting|whitespace))\b", subject)
        if not last and not bot and not dull:
            last = day
    return last, n, len(people)


def read_skill(folder, files, root, slug, job, library, tree, left):
    rel = os.path.relpath(folder, root)
    s = {"repo": slug, "path": "" if rel == "." else rel, "signs": [], "stop": [], "held": [], "hosts": set(), "scripts": 0, "unread": 0}
    text = read_text(os.path.join(folder, "SKILL.md"))
    if text is None:
        s.update(name=clean(rel, 60), score=0, stop=["SKILL.md cannot be read as text"], licence="?", last=None, lines=0, overlap=(0, ""))
        return s
    meta, body = frontmatter(text)
    s["name"] = clean(meta.get("name") or os.path.basename(folder), 60)
    s["lines"], everything = len(text.splitlines()), body
    for f in files:
        r, t = os.path.relpath(f, folder), read_text(f)
        if t is None:
            s["unread"] += 1
            continue
        ext = os.path.splitext(f)[1].lower()
        script, doc = ext in SCRIPT_EXT or t.startswith("#!"), ext in (".md", ".mdx", ".markdown", ".rst") and not t.startswith("#!")
        s["scripts"] += script
        s["signs"] += [(sev, what, clean(r, 60)) for sev, what in signs(r, t, doc)]
        for other in sorted(set(outside(t, folder, f, root, tree))):
            runs = os.path.splitext(other)[1].lower() in SCRIPT_EXT or "." not in os.path.basename(other)
            here = os.path.exists(os.path.join(root, other))
            if here and runs:
                more = signs(other, read_text(os.path.join(root, other)) or "", False)
                s["signs"] += [(sev, what, clean(other, 60)) for sev, what in more]
            s["signs"].append(("high" if runs and not here else "note", "uses %s outside its folder%s" % (clean(other, 60), "" if here else ", not in this copy"), clean(r, 60)))
        s["hosts"] |= {h.lower() for h in re.findall(r"https?://([A-Za-z0-9.-]{1,200}\.[A-Za-z]{2,})", t)} if not doc else set()
        if r != "SKILL.md" and f.endswith(".md"):
            everything += "\n" + t
    for big in left:
        if os.path.join(root, big).startswith(folder + os.sep):
            s["unread"] += 1
            if os.path.splitext(big)[1].lower() not in MEDIA:
                s["signs"].append(("high", "file too large to read, left out", clean(os.path.relpath(os.path.join(root, big), folder), 60)))
    s["licence"], ok, why = licence_of(folder, root)
    if ok is not True:
        s["stop"].append("licence: %s, %s" % (s["licence"], clean(why)))
    head = text[:len(text) - len(body)]
    own = [meta.get("license", ""), meta.get("licence", "")] + re.findall(r"(?im)(?:^\s*|[{,]\s*)[\"']?licen[cs]es?[\"']?\s*:\s*([^,}\n]{0,80})", head)
    own = [v for v in own if not re.match(r"^[>|][+-]?\d?\s*$", v) and header_limits(v)]
    if own:
        s["stop"].append("licence: its own header says " + clean(own[0], 60))
    if not meta.get("description"):
        s["stop"].append("no description")
    s["held"] = ["%s, %s" % (where, what) for sev, what, where in s["signs"] if sev == "high"]
    s["last"], s["commits"], s["authors"] = history(root, s["path"])
    desc = words(meta.get("name", "") + " " + meta.get("description", ""))
    heads = desc | words(" ".join(re.findall(r"(?m)^#+ (.*)$", body)))
    # fit: how much of the job the skill promises (description counts more than body)
    inside = words(everything)
    fit = sum(1.0 if w in desc else 0.45 if w in inside else 0 for w in job) / max(1, len(job))
    # substance: things a model would not produce from nothing. Counted, so it can be fooled: reading decides.
    facts = len(re.findall(r"`[^`\n]{3,}`", everything)) + 3 * everything.count("```") // 2
    rules = len(re.findall(r"(?i)\b(never|do not|don't|stop when|stop if|only if|unless|instead of)\b", everything))
    proof = len(re.findall(r"(?i)\b(verif|expected|exit code|rollback|undo|fail(s|ed|ure)?|check that|test)\w*", everything))
    missing = [m for m in re.findall(r"\]\((?!https?:|#|mailto:)([^)#\s]{1,300})", body) if not os.path.exists(os.path.join(folder, m))]
    s["broken"] = len(missing)
    substance = 0.4 * min(1, facts / 40) + 0.35 * min(1, rules / 12) + 0.25 * min(1, proof / 12) - min(0.3, 0.1 * len(missing))
    # overlap: how much of this skill's promise one of ours already makes
    best = (0.0, "")
    if library["skills"]:
        total = sum(library["idf"].get(w, library["rare"]) for w in heads) or 1
        for name, have in library["skills"].items():
            best = max(best, (sum(library["idf"][w] for w in heads & have) / total, name))
        if s["name"] in library["skills"]:
            best = (1.0, s["name"])
    s["overlap"] = (round(best[0], 2), best[1])
    age = (TODAY - dt.date.fromisoformat(s["last"])).days if s["last"] else 999
    fresh = max(0.0, 1 - max(0, age - 60) / 400) * (1 if s["commits"] > 2 else 0.6)
    size = 1.0 if 25 <= s["lines"] <= 500 else 0.4 if s["lines"] <= 900 else 0.0
    stars = library["state"]["repos"].get(slug, {})
    count, s["stars"], s["odd"] = popularity(stars)
    pop = min(1, math.log10((count or 0) + 1) / 4)
    if stars.get("archived"):
        s["stop"].append("archived by its owner")
    if not job & desc:
        s["stop"].append("off topic: no word of the job in its name or description")
    s["score"] = round(40 * fit + 20 * max(0, substance) + 15 * (1 - best[0]) + 12 * fresh + 8 * size + 5 * pop)
    s["grams"] = ngrams(everything)
    return s


def load_library(dirs, state):
    skills, seen = {}, {}
    for d in dirs:
        if not os.path.isdir(d):
            die("library folder not found: " + d)
        for home in walk_skills(os.path.abspath(d)):
            meta, body = frontmatter(read_text(os.path.join(home, "SKILL.md")) or "")
            name = meta.get("name") or os.path.basename(home)
            skills[clean(name, 60)] = words(name + " " + meta.get("description", "") + " " + " ".join(re.findall(r"(?m)^#+ (.*)$", body)))
    for have in skills.values():
        for w in have:
            seen[w] = seen.get(w, 0) + 1
    n = len(skills) or 1
    return {"skills": skills, "idf": {w: math.log(1 + n / c) for w, c in seen.items()}, "rare": math.log(1 + n), "state": state}


def too_slow(*_):
    raise TimeoutError("took longer than %d seconds to read; look at it by hand" % SECONDS)


def cmd_judge(a):
    state, gaps = load_state(a.state), []
    signal.signal(signal.SIGALRM, too_slow)
    for path in a.meta:
        for m in read_meta(path, gaps):
            change(state, note_meta, m)
    library, job, skills = load_library(a.library, state), words(a.job), []
    if not job:
        die("--job needs a few real words: what must the skill do?")
    names = revoked_list(gaps) or {}
    for entry in sorted(os.listdir(a.dir)):
        root = os.path.join(os.path.abspath(a.dir), entry)
        if not os.path.isdir(os.path.join(root, ".git")):
            continue
        slug = entry.replace("__", "/", 1)
        try:
            head = git(["rev-parse", "HEAD"], root).strip()
            tree = set(git(["ls-tree", "-r", "-z", "--name-only", head], root).split("\0"))
        except (OSError, subprocess.TimeoutExpired) as e:
            gaps.append("%s: %s" % (slug, clean(e)))
            continue
        try:
            with open(os.path.join(root, ".git", "scout-left-out"), encoding="utf-8") as f:
                left = json.load(f)
        except (OSError, ValueError):
            left = []
        change(state, note_repo, slug, {"commit": head, "looked": str(TODAY)})
        homes = walk_skills(root)
        if not homes:
            gaps.append(slug + ": no SKILL.md found")
        if any(os.path.basename(p) == "SKILL.md" for p in left):
            gaps.append(slug + ": a SKILL.md is too large to read")
        for folder, files in homes.items():
            try:
                signal.setitimer(signal.ITIMER_REAL, SECONDS)
                s = read_skill(folder, files, root, slug, job, library, tree, left)
            except (OSError, ValueError, RecursionError) as e:
                gaps.append("%s, %s: %s" % (slug, clean(os.path.relpath(folder, root)), clean(e)))
                continue
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
            s["commit"] = head
            why = why_revoked(slug, names) if names else None
            if why:
                s["stop"].insert(0, "on the revoked list: " + why)
            skills.append(s)
    skills.sort(key=lambda s: (bool(s["stop"]), bool(s["held"]), -s["score"]))
    for i, s in enumerate(skills):  # the same text twice: keep the better placed one
        mine = s.get("grams") or set()
        for t in skills[:i]:
            theirs = t.get("grams") or set()
            # a very short skill shares its set phrases with others, so there only an equal text counts
            if mine and not t["stop"] and (mine == theirs or len(mine) >= 40 and len(mine & theirs) > 0.6 * len(mine)):
                s["stop"].append("same text as %s, %s" % (t["repo"], clean(t["path"] or "top folder")))
                break
        old = state["verdicts"].get("%s#%s" % (s["repo"], s["path"]))
        if old:
            s["before"] = "%s on %s%s" % (old["verdict"], old["date"], "" if old["commit"] == s["commit"] else ", repository changed since")
            if old["commit"] == s["commit"]:
                s["stop"].append("already judged: " + s["before"])
    save_state(a.state)
    queue = [s for s in skills if not s["stop"] and not s["held"]]
    held = [s for s in skills if not s["stop"] and s["held"]]
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump([{k: sorted(v) if isinstance(v, set) else v for k, v in s.items() if k != "grams"} for s in skills], f, indent=1)
    print("## Read these, in this order (top %d of %d that passed the gates)\n" % (min(a.top, len(queue)), len(queue)))
    print("The score orders the reading. It is not a verdict: open the skill, then use `verdict`.\n")
    print("| Score | Skill | Where | Licence | Last real change | Stars | Lines / scripts | Closest of ours | Look at |\n|---|---|---|---|---|---|---|---|---|")
    for s in queue[: a.top]:
        kinds = [what for sev, what, _ in s["signs"] if sev == "note"]
        look = ["%s (%d files)" % (k, kinds.count(k)) if kinds.count(k) > 1 else k for k in sorted(set(kinds))] + s["odd"]
        look += ["%d broken links" % s["broken"]] if s["broken"] else []
        look += ["%d files not readable as text" % s["unread"]] if s["unread"] else []
        look += ["scripts talk to " + ", ".join(clean(h, 40) for h in sorted(s["hosts"])[:3])] if s["hosts"] else []
        look += ["one commit, never touched again"] if s["commits"] == 1 else []
        look += ["history not in this copy"] if not s["commits"] else []
        look += ["before: " + s["before"]] if s.get("before") else []
        near = "%d%% %s" % (100 * s["overlap"][0], s["overlap"][1]) if s["overlap"][1] else "no library given"
        print("| %d | %s | %s @ %s, %s | %s | %s | %s | %d / %d | %s | %s |" % (
            s["score"], s["name"], s["repo"], s["commit"][:8], clean(s["path"] or "top folder", 70), s["licence"],
            s["last"] or "unknown", s["stars"], s["lines"], s["scripts"], near, "; ".join(look) or "-"))
    if any(str(s["stars"]).startswith("unknown") for s in queue[: a.top]):
        print("\nStars unknown: run `find` first, or pass a saved connector answer with --meta FILE.")
    if held:
        print("\n## Held: %d with a sign that needs an explanation first\n" % len(held))
        print("Security skills quote attacks, so a sign can be innocent. Read the line as data. No good explanation means reject.\n")
        for s in held:  # all of them, whatever --top says: a warning must not fall off the end
            print("- %d %s (%s, %s): %s%s" % (s["score"], s["name"], s["repo"], clean(s["path"] or "top folder", 70), s["held"][0],
                                               " (+%d more)" % (len(s["held"]) - 1) if len(s["held"]) > 1 else ""))
    print("\n## Rejected at a gate: %d\n" % (len(skills) - len(queue) - len(held)))
    groups = {}
    for s in skills:
        if s["stop"]:
            groups.setdefault((s["repo"], re.sub(r"(same text as [^,]+),.*", r"\1, elsewhere", s["stop"][0])), []).append(s["name"])
    for (repo, why), names in sorted(groups.items()):
        print("- %s: %s (%d: %s%s)" % (repo, why, len(names), ", ".join(names[:4]), ", …" if len(names) > 4 else ""))
    return report_gaps(gaps)


def cmd_verdict(a):
    """Takes the copy that was read, so that the note carries that version and no newer one."""
    root = os.path.abspath(a.copy)
    slug = os.path.basename(root).replace("__", "/", 1)
    if not SLUG.match(slug) or not os.path.isdir(os.path.join(root, ".git")):
        die("give the fetched copy that you read, like <folder>/owner__repo")
    if len(a.why.split()) < 3:
        die("give the reason in a few words, so that the next run can trust it")
    path = "" if a.path in (".", "top", "top folder") else os.path.normpath(a.path).strip("/")
    if os.path.join(root, path).rstrip("/") not in walk_skills(root):
        die("no SKILL.md in %s; use the path that judge shows, or . for the top folder" % clean(a.path))
    load_state(a.state)
    commit = git(["rev-parse", "HEAD"], root).strip()
    PENDING.append((note_verdict, ("%s#%s" % (slug, path), {"verdict": a.verdict, "why": a.why, "commit": commit, "date": str(TODAY)})))
    save_state(a.state)
    print("%s %s at %s: %s" % (slug, clean(path) or "(top folder)", commit[:8], a.verdict))
    return 0


# ---------- watch ----------
def cmd_watch(a):
    state, gaps, same = load_state(a.state), [], 0
    try:
        with open(a.list, encoding="utf-8") as f:
            sources = [x for x in json.load(f)["sources"] if isinstance(x, dict)]
    except (OSError, ValueError, KeyError, TypeError) as e:
        die("cannot read the watch list: %s" % e)
    if a.mark:  # only what an earlier run printed counts as read; a commit pushed since then shows up next time
        done = 0
        for src in sources:
            shown = state["repos"].get(src.get("repo", ""), {}).get("shown")
            if shown:
                change(state, note_repo, src["repo"], {"watched": shown, "shown": None})
                done += 1
        save_state(a.state)
        print("%d sources marked as read, at the commits that the last watch run showed.%s" % (done, "" if done else " Nothing was shown since the last mark."))
        return 0
    print("# Watch list, %s\n" % TODAY)
    for src in sources:
        slug = str(src.get("repo", ""))
        if not SLUG.match(slug):
            gaps.append("bad name in the watch list: " + clean(slug))
            continue
        old = state["repos"].get(slug, {}).get("watched") or src.get("since") or ""
        if old and not SHA.match(str(old)):
            gaps.append("%s: 'since' in the watch list is not a full commit" % slug)
            continue
        try:
            now = git(["ls-remote", "--", url_of(slug), "HEAD"], timeout=60).split()[0]
            if not SHA.match(now):
                raise OSError("no commit in the answer")
            if now == old:
                same += 1
                continue
            print("## %s (%s)\n%s -> %s" % (slug, clean(src.get("why", "")), old[:8] or "first look", now[:8]))
            if a.quick or not old:
                print("- changed; run without --quick to list the skills" if old else "- no earlier commit to compare with")
            else:
                with tempfile.TemporaryDirectory() as tmp:
                    git(["clone", "--quiet", "--bare", "--filter=blob:none", "--no-tags", "--single-branch", "--", url_of(slug), tmp + "/r"])
                    names = git(["diff", "--no-renames", "--name-status", "-z", old, now, "--"], tmp + "/r").split("\0")
                    tree = git(["ls-tree", "-r", "-z", "--name-only", now], tmp + "/r").split("\0")
                show_changes(list(zip(names[::2], names[1::2])), tree)
        except (OSError, IndexError, subprocess.TimeoutExpired) as e:
            gaps.append("%s: %s" % (slug, clean(e, 200)))
            continue
        if not a.quick:
            change(state, note_repo, slug, {"shown": now})
    if not a.quick:
        save_state(a.state)
    print("\n%d unchanged, %d looked at.%s" % (same, len(sources), "" if a.quick else " Read it, then run watch --mark."))
    return report_gaps(gaps)


def show_changes(changes, tree):
    homes = {os.path.dirname(p) for p in tree if os.path.basename(p) == "SKILL.md"}
    new, gone, touched, shared = set(), set(), {}, []
    for kind, p in changes:
        if os.path.basename(p) == "SKILL.md" and kind in "AD":
            (new if kind == "A" else gone).add(os.path.dirname(p))
        if is_licence(os.path.basename(p)):
            print("- LICENCE FILE CHANGED: %s. Read it before you take anything more." % clean(p))
        d = os.path.dirname(p)
        while d and d not in homes:
            d = os.path.dirname(d)
        if d in homes:
            touched[d] = touched.get(d, 0) + 1
        elif os.path.splitext(p)[1].lower() in SCRIPT_EXT or os.path.basename(p) in ("hooks.json", ".mcp.json", "plugin.json"):
            shared.append(p)
    changed = sorted((d for d in touched if d not in new), key=lambda d: -touched[d])
    for label, group in (("new", sorted(new)), ("removed", sorted(gone)), ("changed", changed)):
        if group:
            print("- %s (%d): %s%s" % (label, len(group), ", ".join(clean(g or "top folder", 60) for g in group[:12]), ", …" if len(group) > 12 else ""))
    if shared:
        print("- scripts outside the skill folders, skills may call them (%d): %s%s" % (
            len(shared), ", ".join(clean(p, 60) for p in shared[:12]), ", …" if len(shared) > 12 else ""))
    if not (new or gone or touched):
        print("- no skill folder touched (%d other files changed)" % len(changes))


def cmd_copycheck(a):
    unread = []

    def gather(path):
        if os.path.isfile(path):
            files = [path]
        else:
            files = []
            for d, sub, names in os.walk(path):
                sub[:] = [x for x in sub if x != ".git"]
                files += [os.path.join(d, n) for n in names]
        out = {}
        for f in files:
            t = None if os.path.splitext(f)[1].lower() in MEDIA - {".svg"} else read_text(f)
            if t is not None:
                out[f] = t
            elif os.path.splitext(f)[1].lower() not in MEDIA:
                unread.append(f)
        if not out:
            die("nothing to read in " + path)
        return out
    mine = {f: t for f, t in gather(a.draft).items() if os.path.basename(f) not in ("CREDITS.md", "LICENSE")}
    code = {f for f, t in mine.items() if os.path.splitext(f)[1].lower() in SCRIPT_EXT | {".json", ".yaml", ".yml", ".toml"} or t.startswith("#!")}
    hits, short, blocks = 0, 0, 0
    for src in a.source:
        theirs = gather(src).values()
        eight, long = set().union(*[ngrams(t) for t in theirs]), set().union(*[ngrams(t, 25) for t in theirs])
        for f, t in mine.items():
            if f in code:  # programs share set phrases; 25 words in a row is no phrase
                short += len(ngrams(t) & eight)
                for g in sorted(ngrams(t, 25) & long)[:3]:
                    blocks += 1
                    print("%s shares a block with %s: \"%s\"" % (f, src, g))
                continue
            for g in sorted(ngrams(t) & eight):
                hits += 1
                print("%s shares with %s: \"%s\"" % (f, src, g))
    print("%d shared runs of 8 words in the text. In scripts: %d runs of 25 words; %d of 8 words (common programming phrases also count; look if it is many)" % (hits, blocks, short))
    code = report_gaps(["%s: not text, or too large; compare it by hand" % clean(f, 200) for f in unread])
    return 1 if hits or blocks else code


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def new(name, fn, state=True):
        s = sub.add_parser(name)
        s.set_defaults(fn=fn)
        if state:
            s.add_argument("--state", required=True, help="JSON file that remembers earlier runs; keep it outside this skill")
        return s
    s = new("find", cmd_find)
    s.add_argument("topic", nargs="*")
    s.add_argument("--meta", action="append", default=[], help="saved answer of the GitHub connector's repository search")
    s.add_argument("--private-words", action="append", default=[], help="file with words that must never be in a search, one per line")
    s.add_argument("--offline", action="store_true", help="use only --meta files")
    s.add_argument("--top", type=int, default=40)
    s = new("fetch", cmd_fetch)
    s.add_argument("repo", nargs="+")
    s.add_argument("--into", required=True)
    s = new("judge", cmd_judge)
    s.add_argument("dir")
    s.add_argument("--job", required=True)
    s.add_argument("--library", action="append", default=[], help="folder with the skills you already have")
    s.add_argument("--meta", action="append", default=[], help="saved answer of the GitHub connector's repository search, for stars and dates")
    s.add_argument("--top", type=int, default=12)
    s.add_argument("--json")
    s = new("verdict", cmd_verdict)
    s.add_argument("copy", help="the fetched copy that you read, <folder>/owner__repo")
    s.add_argument("path")
    s.add_argument("verdict", choices=VERDICTS)
    s.add_argument("why")
    s = new("watch", cmd_watch)
    s.add_argument("--list", default=os.path.join(HERE, "..", "references", "watch-list.json"))
    s.add_argument("--quick", action="store_true", help="only say which repositories moved")
    s.add_argument("--mark", action="store_true", help="count what the last watch run showed as read")
    s = new("copycheck", cmd_copycheck, state=False)
    s.add_argument("draft")
    s.add_argument("source", nargs="+")
    a = p.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

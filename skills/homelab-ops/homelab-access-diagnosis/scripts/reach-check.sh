#!/usr/bin/env bash
# reach-check.sh: why can this box not reach HOST on PORT?
# Read-only. Never logs in, never changes a setting, never prints a key.
#
#   reach-check.sh HOST PORT [--http] [--socket PATH] [--cli PATH] [--timeout SECONDS]
#
#   --http     send one "HEAD / HTTP/1.0" request when the port stays silent
#   --socket   tailscaled socket, for a userspace daemon with its own socket
#   --cli      tailscale program, when it is not on PATH
#   --timeout  seconds per check, 2 to 30 (default 6)
#
# Exit: 0 reachable, 1 a cause was found, 2 bad usage, 3 cannot tell.
# One subshell: a half-copied file does nothing, and "exit" cannot close a pasted-in shell.
main() (
set -u
export LC_ALL=C

usage() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
die() { printf 'reach-check: %s\n' "$1" >&2; exit 2; }

HOST='' PORT='' HTTP=0 SOCK='' CLI='' T=6
while [ $# -gt 0 ]; do
  case "$1" in
    --http) HTTP=1 ;;
    --socket) [ $# -ge 2 ] || usage; SOCK=$2; shift ;;
    --cli) [ $# -ge 2 ] || usage; CLI=$2; shift ;;
    --timeout) [ $# -ge 2 ] || usage; T=$2; shift ;;
    -h|--help) usage ;;
    -*) die "unknown option" ;;
    *) if [ -z "$HOST" ]; then HOST=$1; elif [ -z "$PORT" ]; then PORT=$1; else usage; fi ;;
  esac
  shift
done
[ -n "$HOST" ] && [ -n "$PORT" ] || usage
[[ $HOST =~ ^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?$ || $HOST =~ ^[0-9A-Fa-f:]*:[0-9A-Fa-f:]+$ ]] \
  || die "HOST must be a plain name or address, without user@, http:// or :port"
[[ $PORT =~ ^[1-9][0-9]{0,4}$ ]] && [ "$PORT" -le 65535 ] || die "PORT must be 1 to 65535"
[[ $T =~ ^[0-9]{1,2}$ ]] && [ "$((10#$T))" -ge 2 ] && [ "$((10#$T))" -le 30 ] || die "--timeout must be 2 to 30"
T=$((10#$T))
[ -z "$CLI" ] || [ -x "$CLI" ] || die "--cli is not a program"

clean() { tr -cd '[:print:]\n' | cut -c1-200; }
# grab SECONDS COMMAND...: sets OUT and RC (124 = too late). It stops waiting even
# when the command cannot be killed or left a child that holds the pipe open.
grab() {
  local s=$1 fd; shift; OUT='' RC=''
  exec {fd}< <("$@" </dev/null; printf '\0%s\n' $?)
  if IFS= read -r -d '' -t "$s" -u "$fd" OUT; then read -r -t 2 -u "$fd" RC; else RC=124; fi
  exec {fd}<&-
  RC=${RC:-124}
}
say() { printf '%-16s %s\n' "$1" "$2"; }
verdict() { # code, layer, text, next step
  printf '\nVERDICT  %s\nLAYER    %s\nNEXT     %s\n' "$3" "$2" "$4"
  exit "$1"
}

# ---- this box ----------------------------------------------------------
box=host
if [ -e /.dockerenv ] || [ -e /run/.containerenv ] || grep -qE 'docker|containerd|lxc' /proc/1/cgroup 2>/dev/null; then box=container; fi
[ "$(systemd-detect-virt -c 2>/dev/null || true)" = lxc ] && box=container
say "This box" "$box"

# ---- what kind of address ----------------------------------------------
kind=public
if [[ $HOST =~ ^100\.([0-9]+)\. ]] && [ "$((10#${BASH_REMATCH[1]}))" -ge 64 ] && [ "$((10#${BASH_REMATCH[1]}))" -le 127 ]; then kind=tailnet
elif [[ ${HOST,,} == *.ts.net || ${HOST,,} == fd7a:115c:a1e0:* ]]; then kind=tailnet
elif [[ $HOST =~ ^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.) ]]; then kind=private
elif [[ ! $HOST =~ [.:] ]]; then kind=shortname
fi
isip=0; [[ $HOST =~ ^[0-9]+(\.[0-9]+){3}$ || $HOST == *:* ]] && isip=1

# ---- tailscale client --------------------------------------------------
[ -n "$CLI" ] || CLI=$(command -v tailscale || true)
TS=("$CLI"); [ -z "$SOCK" ] || TS+=("--socket=$SOCK")

ts_state=no-cli tun=unknown peer=unknown online=unknown expired=unknown route='' routeonline='' name='' health='' tsmsg=''
ts_status() { # standard output as it is; with "err" only the messages
  # shellcheck disable=SC2069
  if [ "${1:-}" = err ]; then timeout -k 2 "$T" "${TS[@]}" status --json 2>&1 >/dev/null
  else timeout -k 2 "$T" "${TS[@]}" status --json 2>/dev/null; fi
}
if [ -n "$CLI" ]; then
  grab $((T + 4)) ts_status; raw=$OUT
  if [ -z "$raw" ]; then
    if [ "$RC" != 124 ] && [ "$RC" != 137 ]; then grab $((T + 4)) ts_status err; tsmsg=$(printf '%s' "$OUT" | clean | grep -v '^Warning:' | head -n 2 | tr '\n' ' '); fi
    low=${tsmsg,,}
    if [ "$RC" = 124 ] || [ "$RC" = 137 ]; then ts_state=slow-daemon
    elif [[ $low == *"permission denied"* || $low == *"access denied"* || $low == *"not permitted"* ]]; then ts_state=refused-by-daemon
    elif [[ $low == *"connect"* || $low == *"running"* || $low == *"no such file"* ]]; then ts_state=no-daemon
    else ts_state=unreadable; fi
  elif ! command -v python3 >/dev/null; then
    ts_state=$(printf '%s' "$raw" | sed -n 's/^ *"BackendState": *"\([A-Za-z]*\)".*/\1/p' | head -n1)
    [ -n "$ts_state" ] || ts_state=unreadable
  else
    parsed=$(printf '%s' "$raw" | python3 -I -c '
import ipaddress, json, sys
want = sys.argv[1].lower().rstrip(".")
try:
    d = json.load(sys.stdin)
    assert isinstance(d, dict)
except Exception:
    print("ts_state=unreadable"); sys.exit()
def out(k, v): print(k + "=" + "".join(c for c in str(v) if c.isprintable())[:200])
def yn(v): return "yes" if v else "no"
out("ts_state", d.get("BackendState") or "unreadable")
if "TUN" in d: out("tun", yn(d["TUN"]))
me = d.get("Self") or {}
peers = list((d.get("Peer") or {}).values())
def names(p):
    n = (p.get("DNSName") or "").lower().rstrip(".")
    return {n, n.split(".")[0]} - {""}
def hit(p): return want in names(p) or want in [a.lower() for a in (p.get("TailscaleIPs") or [])]
found = [p for p in peers if hit(p)]
if hit(me): out("peer", "self")
elif len(found) == 1:
    p = found[0]
    out("peer", "found"); out("name", p.get("DNSName") or p.get("HostName") or "")
    out("online", yn(p.get("Online"))); out("expired", yn(p.get("Expired")))
elif found: out("peer", "ambiguous")
else: out("peer", "missing")
try:
    ip = ipaddress.ip_address(want)
    best = None
    for p in peers:
        for r in p.get("PrimaryRoutes") or []:
            n = ipaddress.ip_network(r, strict=False)
            if n.version == ip.version and n.prefixlen and ip in n and (best is None or n.prefixlen > best[0]):
                best = (n.prefixlen, p)
    if best:
        out("route", best[1].get("DNSName") or "a subnet router"); out("routeonline", yn(best[1].get("Online")))
except ValueError: pass
h = d.get("Health") or []
if h: out("health", h[0])
' "$HOST")
    while IFS='=' read -r k v; do
      case "$k" in ts_state|tun|peer|online|expired|route|routeonline|name|health) printf -v "$k" '%s' "$v" ;; esac
    done <<<"$parsed"
  fi
fi
[ "$kind" = shortname ] && { [ "$peer" = found ] || [ "$peer" = self ]; } && kind=tailnet
[ -n "$route" ] && kind=routed
say "Address kind" "$kind"
say "Tailscale" "$ts_state"
[ "$ts_state" = Running ] && {
  case "$tun" in
    no) say "Mode" "userspace: no tailscale0, so plain curl, ping and ssh do NOT go through Tailscale" ;;
    yes) say "Mode" "kernel interface present" ;;
    *) say "Mode" "unknown" ;;
  esac
  if [ "$kind" = tailnet ]; then say "Peer" "$peer${name:+ ($name)}, online: $online, key expired: $expired"; fi
  [ -n "$route" ] && say "Subnet route" "through $route, online: $routeonline"
  [ -n "$health" ] && say "Client warning" "$health"
}

# ---- name --------------------------------------------------------------
resolved=ip
if [ "$isip" = 0 ]; then
  grab $((T + 4)) timeout -k 2 "$T" getent ahosts "$HOST"
  case "$RC" in
    0) resolved=yes; say "System DNS" "knows the name" ;;
    124|137) resolved=slow; say "System DNS" "gave no answer in ${T}s" ;;
    *) resolved=no; say "System DNS" "does not know the name" ;;
  esac
fi

# ---- plain TCP ---------------------------------------------------------
direct=skipped
if [ "$resolved" = yes ] || [ "$resolved" = ip ]; then
  # shellcheck disable=SC2016
  err=$(timeout -k 2 "$T" bash -c 'exec 3<>"/dev/tcp/$1/$2" && printf "OPEN " && if [ "$2" = 22 ]; then read -r -t "$3" l <&3; printf %s "$l"; fi' _ "$HOST" "$PORT" "$((10#$T - 1))" 2>&1 </dev/null); rc=$?
  case "$err" in
    OPEN*) direct=open ;;
    *refused*) direct=refused ;;
    *"No route"*|*unreachable*) direct=noroute ;;
    *) if [ $rc -eq 124 ] || [ $rc -eq 137 ]; then direct=timeout; else direct=failed; fi ;;
  esac
fi
banner=$(printf '%s' "${err:-}" | clean | sed -n 's/^OPEN *//p')
say "Plain TCP" "$direct${banner:+ ($banner)}"

if [ "$direct" = open ]; then
  if [ "$PORT" = 22 ] && [[ $banner != SSH-* ]]; then
    [ -n "$banner" ] || verdict 3 "service" "Port 22 accepts, but no SSH greeting came in $((10#$T - 1))s. A server under heavy load, a stuck SSH service and a proxy look the same." "Run again with --timeout 20. Still silent: look at the load of that machine and at its SSH service."
    verdict 3 "service" "Something accepts port 22 but does not greet as SSH." "Check what listens there, or whether a proxy sits in between."
  fi
  verdict 0 "none" "Reachable with a plain connection." "If the login or the page still fails, the fault is in the service or the account, not the network."
fi

# ---- through tailscale -------------------------------------------------
if [ "$kind" = tailnet ] || [ "$kind" = routed ]; then
  case "$ts_state" in
    no-cli) verdict 1 "this box" "No tailscale program here, so this box is not on the tailnet." "Give --cli PATH if it is installed elsewhere. Otherwise use another access path; do not install it without a yes." ;;
    slow-daemon) verdict 3 "this box" "The Tailscale daemon here did not answer in ${T}s, so nothing about the tailnet is known." "Run again with a longer --timeout. If it stays silent, look at the load of this box and at the daemon's log." ;;
    refused-by-daemon) verdict 3 "this box" "This user may not talk to the Tailscale daemon: $tsmsg" "That is a question of rights on this box, not of the network. Ask who runs the daemon; do not change the socket's rights yourself." ;;
    no-daemon) verdict 1 "this box" "The tailscale program gets no answer from its daemon." "A container restart stops a userspace tailscaled. Check the socket (--socket PATH), then start it the documented way for this box." ;;
    Running) ;;
    NeedsLogin|NeedsMachineAuth|Stopped|NoState|Starting) verdict 1 "this box" "Tailscale here is in state $ts_state, not Running." "The owner must sign in or approve this device, or the daemon must be brought up. Do not make a new key yourself." ;;
    *) verdict 3 "this box" "The tailscale status could not be read." "Run 'tailscale status' by hand and read the message." ;;
  esac
  [ "$peer" = self ] && verdict 1 "service" "That address is this box itself, and nothing answers on port $PORT." "Check the address, then the local service."
  if [ "$kind" = tailnet ]; then
    [ "$peer" = missing ] && verdict 1 "tailnet policy or name" "This box cannot see that peer." "Use the full MagicDNS name or the tailnet address. If it is right, the policy gives this box no access to it, which can be on purpose: ask the owner, do not work around it."
    [ "$peer" = ambiguous ] && verdict 1 "name" "More than one peer matches that short name." "Use the full MagicDNS name or the address."
    [ "$expired" = yes ] && verdict 1 "peer" "The key of that peer has expired, so it accepts no connections." "The owner signs that machine in again, or tags it."
  else
    [ "$routeonline" = no ] && verdict 1 "subnet router" "The subnet router for that address is offline." "Check the router machine first; every address behind it is affected."
  fi

  ping=unknown
  if [ "$kind" = tailnet ]; then
    ts_ping() { timeout -k 2 "$((T + 2))" "${TS[@]}" ping -c 1 --timeout="${T}s" "$HOST" 2>&1; }
    grab $((T + 6)) ts_ping
    p=$(printf '%s' "$OUT" | grep -v '^Warning:')
    case "$p" in *"pong from"*) ping=pong ;; *) ping=none ;; esac
    say "Tailscale ping" "$(printf '%s' "$p" | clean | head -n1)"
    [ "$online" = no ] && [ "$ping" = none ] && verdict 1 "peer" "That peer is offline for Tailscale and gives no ping reply." "Check the machine itself: powered on, tailscaled running, own internet up."
  fi

  # tailscale nc ends when its input ends, so hold the input open. What the far side
  # sent (standard output) and what the client says about itself (standard error)
  # are kept apart: only the first proves that something answered.
  nc_tagged() { # $1 = text to send, may be empty; lines come back as O:... or E:...
    { { { [ -z "$1" ] || printf '%b' "$1"; sleep "$T"; } 2>/dev/null \
      | timeout -k 2 "$((T + 2))" "${TS[@]}" nc "$HOST" "$PORT" 2>&1 1>&3 3>&- \
      | head -c 2000 | tr -d '\0' | sed 's/^/E:/' >&4; } 3>&1 \
      | head -c 400 | tr '\r\0' '\n\n' | sed 's/^/O:/'; echo; } 4>&1
  }
  probe() {
    grab $((T + 6)) nc_tagged "$1"
    got=$(printf '%s\n' "$OUT" | sed -n 's/^O://p' | clean | sed '/^ *$/d' | head -n 3)
    bytes=0; [[ $'\n'$OUT == *$'\nO:'* ]] && bytes=1
    err=$(printf '%s\n' "$OUT" | sed -n 's/^E://p' | clean | grep -v '^Warning:' | sed '/^ *$/d' | head -n 2 | tr '\n' ' ')
  }
  probe ''
  if [ $bytes = 0 ] && [ -z "$err" ] && [ "$HTTP" = 1 ]; then probe 'HEAD / HTTP/1.0\r\n\r\n'; fi
  if [ $bytes = 1 ]; then say "Tailscale nc" "${got:-answered, but not in plain text}"
  else say "Tailscale nc" "${err:-silent for ${T}s}"; fi
  low=${err,,}
  how="Use 'tailscale nc' as the SSH ProxyCommand, or the daemon's SOCKS5 or HTTP proxy."
  [ "$tun" = yes ] && how="The tailscale path works while the plain one does not: look at the local firewall and at --accept-routes."
  [ $bytes = 1 ] && verdict 0 "none" "Reachable, but only through Tailscale's own path." "$how"
  case "$low" in
    '') ;;
    *dial\(*refused*|*dial\(*reset*) verdict 1 "service" "The machine answers, but nothing listens on port $PORT there (or its firewall rejects it)." "Check the service and its listen address on that machine. A service bound to 127.0.0.1 needs 'tailscale serve' or another bind." ;;
    *) verdict 3 "tailnet path" "Tailscale could not open the connection, and the message does not prove why." "Read the message above, then check the policy for this source, target and port." ;;
  esac
  if [ "$ping" = none ]; then
    verdict 3 "tailnet path" "The peer is listed, yet neither a ping nor port $PORT answers." "Run 'tailscale netcheck' here and look at tailscaled on the peer."
  fi
  more="Compare with the policy for this source, target and port $PORT."
  if [ "$HTTP" = 0 ] && [ "$PORT" != 22 ]; then more="If this is a web port, run again with --http. $more"; fi
  verdict 3 "tailnet policy, remote firewall, or a service that waits" "Port $PORT stayed silent. That is NOT proof that the machine or service is down." "$more"
fi

# ---- everything else ---------------------------------------------------
[ "$resolved" = slow ] && verdict 3 "name" "The name lookup got no answer in time, so nothing is known about the target." "Check the DNS settings of this box, or try the address."
case "$direct" in
  skipped) verdict 1 "name" "This box cannot resolve that name." "Check the spelling, then try the full name or the address. Container DNS often does not know MagicDNS names." ;;
  refused) verdict 1 "service" "The machine answers, but nothing listens on port $PORT (or a firewall rejects it)." "Check the service and its listen address on that machine." ;;
  noroute) verdict 1 "route" "This box has no route to that address." "Use a path that exists (tailnet name, jump host). Private ranges are often blocked for containers on purpose." ;;
esac
note="Check a firewall on the way, and whether the target is up, from a second place."
[ "$kind" = private ] && note="Private ranges are often blocked for containers on purpose. Try the tailnet name instead, or ask the owner to run the read-only script there."
verdict 3 "network" "No answer before the timeout. Blocked and down look the same from here." "$note"
)
main "$@"

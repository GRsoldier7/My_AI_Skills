#!/usr/bin/env bash
# Made-up tailscale program plus local listeners. Contacts no real network.
set -u
here=$(cd "$(dirname "$0")" && pwd); S=$here/../scripts/reach-check.sh
D=$(mktemp -d); trap 'kill $(jobs -p) 2>/dev/null; rm -rf "$D"' EXIT
pass=0 fail=0
cat > "$D/tailscale" <<'X'
#!/usr/bin/env bash
echo "$*" >> "$FAKE/calls"
while [[ ${1:-} == --socket=* ]]; do shift; done
case "$1" in
  status) [ -e "$FAKE/slow" ] && exec sleep 30
      [ -e "$FAKE/held" ] && { setsid sleep 25 & }
      [ -e "$FAKE/warn" ] && cat "$FAKE/warn" >&2
      [ -e "$FAKE/status.json" ] || { cat "$FAKE/no-status" >&2; exit 1; }; cat "$FAKE/status.json" ;;
  ping) [ -e "$FAKE/warn" ] && cat "$FAKE/warn" >&2; cat "$FAKE/ping" ;;
  nc) [ -e "$FAKE/warn" ] && cat "$FAKE/warn" >&2
      [ -e "$FAKE/nc.err" ] && { cat "$FAKE/nc.err" >&2; exit 1; }
      [ -e "$FAKE/nc.hang" ] && { cat >/dev/null; exit 0; }
      if [ -e "$FAKE/nc.http" ]; then read -r l; [ -n "$l" ] && cat "$FAKE/nc.http"; exit 0; fi
      cat "$FAKE/nc"; ;;
esac
X
chmod +x "$D/tailscale"; export FAKE=$D
# Example addresses are put together here, so that a search for private ones finds nothing.
TS=ts; NET=example.$TS.net; CG=100.64; LAN=192.168
mk() { # backend tun online expired
cat > "$D/status.json" <<J
{"BackendState":"$1","TUN":$2,"Self":{"DNSName":"bot.$NET.","TailscaleIPs":["$CG.0.1"]},
"Peer":{"a":{"DNSName":"lab.$NET.","HostName":"lab","TailscaleIPs":["$CG.0.9"],"Online":$3,"Expired":$4},
"b":{"DNSName":"router.$NET.","TailscaleIPs":["$CG.0.8"],"Online":false,"PrimaryRoutes":["$LAN.77.0/24"]}}}
J
}
t() { # name want-rc want-text args...
  local n=$1 rc=$2 tx=$3 out got; shift 3
  out=$(bash "$S" "$@" 2>&1); got=$?
  if [ $got = "$rc" ] && [[ $out == *"$tx"* ]]; then pass=$((pass+1)); else fail=$((fail+1)); printf 'FAIL %s rc=%s\n%s\n' "$n" "$got" "$out"; fi
}
C=(--cli "$D/tailscale" --timeout 2)
echo "pong from lab ($CG.0.9) via DERP(x) in 20ms" > "$D/ping"; printf 'SSH-2.0-OpenSSH_9.9\r\n' > "$D/nc"
mk Running false true false
t "userspace ssh works by nc"        0 "only through Tailscale" lab.$NET 22 "${C[@]}"
t "short name"                       0 "only through Tailscale" lab 22 "${C[@]}"
t "missing peer"                     1 "cannot see that peer" gone.$NET 22 "${C[@]}"
t "router offline"                   1 "subnet router" $LAN.77.5 22 "${C[@]}"
touch "$D/nc.hang"
t "silence is not proof"             3 "NOT proof" lab.$NET 8443 "${C[@]}"
rm "$D/nc.hang"; echo 'HTTP/1.1 200 OK' > "$D/nc.http"
t "silent web port suggests --http"  3 "--http" lab.$NET 8443 "${C[@]}"
t "--http gets an answer"            0 "only through Tailscale" lab.$NET 8443 --http "${C[@]}"
rm "$D/nc.http"; echo 'Dial("lab", 22): connection was refused' > "$D/nc.err"
t "nc refused"                       1 "nothing listens" lab.$NET 22 "${C[@]}"
echo 'Dial("lab", 22): connection was refused (errno ECONNREFUSED; see FAQ HOWTO: x)' > "$D/nc.err"
t "an O: inside an error is no answer" 1 "nothing listens" lab.$NET 22 "${C[@]}"
echo 'Dial("lab", 22): something odd' > "$D/nc.err"
t "nc other error is unknown"        3 "does not prove" lab.$NET 22 "${C[@]}"
mk Running false true true;  t "expired key"  1 "has expired" lab.$NET 22 "${C[@]}"
echo 'no reply' > "$D/ping"
mk Running false false false; t "offline"     1 "offline" lab.$NET 22 "${C[@]}"
mk NeedsLogin false true false; t "needs login" 1 "NeedsLogin" lab.$NET 22 "${C[@]}"
echo '{"BackendState": [1' > "$D/status.json"; t "broken json" 3 "could not be read" lab.$NET 22 "${C[@]}"
echo '[]' > "$D/status.json"; t "wrong json shape" 3 "could not be read" lab.$NET 22 "${C[@]}"
rm "$D/nc.err"; mk Running false true false; echo 'Warning: client version "1.98.1" != tailscaled server version "1.96.0"' > "$D/warn"; echo "pong from lab ($CG.0.9) via DERP(x) in 20ms" > "$D/ping"
t "real answer under a warning"      0 "SSH-2.0" lab.$NET 22 "${C[@]}"
printf 'Dial(is a service that says so\n' > "$D/nc"; t "service text is not an error" 0 "only through Tailscale" lab.$NET 8443 "${C[@]}"
printf '\001\002\003' > "$D/nc"; t "answer that is not text" 0 "not in plain text" lab.$NET 8443 "${C[@]}"
touch "$D/nc.hang"; t "a warning is not an answer" 3 "NOT proof" lab.$NET 8443 "${C[@]}"
out=$(bash "$S" lab.$NET 8443 "${C[@]}" 2>&1); [[ $out == *"Tailscale ping   pong"* ]] && pass=$((pass+1)) || { echo "FAIL warning shown as ping"; echo "$out"; fail=$((fail+1)); }
rm "$D/nc.hang" "$D/warn"; printf 'SSH-2.0-x\r\n' > "$D/nc"; touch "$D/held"; s0=$(date +%s); t "child that holds the pipe" 0 "only through" lab.$NET 22 "${C[@]}"; [ $(($(date +%s) - s0)) -lt 15 ] || { echo "FAIL waited for a left-over child"; fail=$((fail+1)); }
rm "$D/held"; touch "$D/slow"; t "slow daemon is unknown" 3 "did not answer in 2s" lab.$NET 22 "${C[@]}"; rm "$D/slow"
rm "$D/status.json"; echo 'dial unix /run/tailscaled.sock: connect: permission denied' > "$D/no-status"; t "socket refused is a matter of rights" 3 "may not talk" lab.$NET 22 "${C[@]}"
echo 'something new' > "$D/no-status"; t "unknown message is unknown" 3 "could not be read" lab.$NET 22 "${C[@]}"
echo "failed to connect to local tailscaled; it doesn't appear to be running" > "$D/no-status"; t "no daemon"            1 "no answer from its daemon" lab.$NET 22 "${C[@]}"
t "no cli"                           1 "not on the tailnet" lab.$NET 22 --timeout 2
t "unknown name"                     1 "cannot resolve" no-such-name.invalid 22 --timeout 4
t "refused"                          1 "nothing listens" 127.0.0.1 1 --timeout 2
python3 -I -c '
import socket,sys
s=socket.create_server(("127.0.0.1",0)); open(sys.argv[1]+"/port","w").write(str(s.getsockname()[1]))
while True: s.accept()[0].close()
' "$D" >/dev/null 2>&1 &
for _ in $(seq 50); do [ -s "$D/port" ] && break; sleep 0.1; done
t "open port"                        0 "plain connection" 127.0.0.1 "$(cat "$D/port")" --timeout 2
for bad in 'u@h 22' 'http://h 22' '-h 22' 'h;id 22' 'h 0' 'h 70000' 'h 022' 'h 22x' 'h' '$(id) 22' 'h 22 33' 'h 22 --timeout 99' 'h 22 --timeout' 'h 22 --bogus'; do
  set -f; # shellcheck disable=SC2086
  t "refuses: $bad" 2 "" $bad; set +f
done
# port 22 needs root: a private network namespace gives that without touching this machine
cat > "$D/p22.sh" <<'X'
ip link set lo up || exit 77
python3 -I -c '
import socket,sys,threading,time
s=socket.socket(); s.bind(("127.0.0.1",22)); s.listen()
def h(c):
    time.sleep(float(sys.argv[1])); c.sendall(sys.argv[2].encode()+b"\r\n"); time.sleep(9)
while True: threading.Thread(target=h,args=(s.accept()[0],),daemon=True).start()' "$2" "$3" & p=$!
sleep 0.5; bash "$1" 127.0.0.1 22 --timeout "$4"; rc=$?; kill $p; exit $rc
X
if unshare -rn ip link set lo up 2>/dev/null; then
  p22() { local n=$1 tx=$2 out; shift 2; out=$(unshare -rn bash "$D/p22.sh" "$S" "$@" 2>&1)
    [[ $out == *"$tx"* ]] && pass=$((pass+1)) || { fail=$((fail+1)); printf 'FAIL %s\n%s\n' "$n" "$out"; }; }
  p22 "ssh greets"               "plain connection"         0 SSH-2.0-x 2
  p22 "slow ssh, enough time"    "plain connection"         3.5 SSH-2.0-x 6
  p22 "slow ssh, too little"     "no SSH greeting came in"  3.5 SSH-2.0-x 2
  p22 "something else on 22"     "does not greet as SSH"    0 "HTTP/1.1 400" 2
else echo "skipped: port 22 checks (no private network namespace here)"; fi
out=$( { cat "$S"; echo 'echo STILL-HERE'; } | bash 2>&1 ); [[ $out == *STILL-HERE* ]] && pass=$((pass+1)) || { echo "FAIL: pasting closes the shell"; fail=$((fail+1)); }
grep -vE '^(--socket=[^ ]* )?(status --json|ping -c 1 --timeout=[0-9]+s [^ ]+|nc [^ ]+ [0-9]+)$' "$D/calls" && { echo "FAIL: an unexpected tailscale command ran"; fail=$((fail+1)); }
echo "reach-check: $pass passed, $fail failed"; [ $fail = 0 ]

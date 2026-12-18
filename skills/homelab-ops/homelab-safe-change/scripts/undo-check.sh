#!/usr/bin/env bash
# undo-check.sh: before a change to one Proxmox container, is there a way back?
# Read-only. Run the file as root ON the Proxmox host; do not paste it. It prints proposed commands for
# the owner to approve and never runs them.
#
#   undo-check.sh CTID [--storage BACKUP_STORAGE] [--max-age DAYS] [--timeout SECONDS]
#
#   --storage  where a new backup should go (default: the first active backup storage)
#   --max-age  a backup older than this does not count as a way back (default 2)
#   --timeout  seconds per check, 2 to 60 (default 15)
#
# Exit: 0 a way back can be made, 1 stop, 2 bad usage, 3 cannot tell.
# One subshell: a half-copied file does nothing, and "exit" cannot close a pasted-in shell.
main() (
set -u
export LC_ALL=C PATH="${PATH:-/usr/bin}:/usr/sbin:/sbin"

usage() { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
die() { printf 'undo-check: %s\n' "$1" >&2; exit 2; }
CT='' STORE='' MAXAGE=2 T=15
while [ $# -gt 0 ]; do
  case "$1" in
    --storage) [ $# -ge 2 ] || usage; STORE=$2; shift ;;
    --max-age) [ $# -ge 2 ] || usage; MAXAGE=$2; shift ;;
    --timeout) [ $# -ge 2 ] || usage; T=$2; shift ;;
    -h|--help) usage ;;
    -*) die "unknown option" ;;
    *) [ -z "$CT" ] || usage; CT=$1 ;;
  esac
  shift
done
[[ $CT =~ ^[1-9][0-9]{2,8}$ ]] || die "CTID must be a number from 100 up"
[[ -z $STORE || $STORE =~ ^[A-Za-z][A-Za-z0-9._-]*$ ]] || die "--storage is not a storage name"
[[ $MAXAGE =~ ^[1-9][0-9]{0,2}$ ]] || die "--max-age must be 1 to 999"
[[ $T =~ ^[1-9][0-9]?$ ]] && [ "$T" -ge 2 ] && [ "$T" -le 60 ] || die "--timeout must be 2 to 60"
for c in pct pvesh pvesm; do command -v $c >/dev/null || die "no $c here: this is not a Proxmox VE host"; done

OUT='' STOP=() GAPS=() NOTCOVERED=() NOBACKUP=()
clean() { tr -cd '[:print:]\n' | cut -c1-220; }
run() { # label command...; fills OUT; a failure or a late answer becomes a gap
  local label=$1 rc fd part; shift
  exec {fd}< <(timeout -k 2 "$T" "$@" 2>/dev/null </dev/null; printf '\0\001%s\0' $?)
  # Proxmox puts NUL bytes between the values of "env", so the exit code has its own mark.
  OUT='' rc=124
  while IFS= read -r -d '' -t $((T + 4)) -u "$fd" part; do
    if [[ $part =~ ^$'\001'([0-9]+)$ ]]; then rc=${BASH_REMATCH[1]}; break; fi
    OUT+=${OUT:+ }$part
  done
  exec {fd}<&-
  while [[ $OUT == *$'\n' ]]; do OUT=${OUT%$'\n'}; done
  case "$rc" in
    0) return 0 ;;
    124|137) GAPS+=("$label: no answer in ${T}s") ;;
    *) GAPS+=("$label: failed with code $rc") ;;
  esac
  return 1
}
# json ARRAY|HASH FIELDS...: the JSON in OUT as lines "a|b|c"; fails on any other shape.
json() {
  # shellcheck disable=SC2016
  printf '%s' "$OUT" | timeout -k 2 "$T" perl -MJSON::PP -e '
    local $/; my $want = shift; my $d = eval { decode_json(<STDIN>) }; exit 3 if ref $d ne $want;
    for my $r ($want eq "HASH" ? $d : @$d) { print join("|", map { my $v = $r->{$_} // ""; $v =~ s/[|\n]/ /g; $v } @ARGV), "\n" }' "$@"
}
kib() { # 8G, 512M, 1.5T or plain bytes as KiB
  awk -v s="$1" 'BEGIN{u=substr(s,length(s)); n=s+0; m["K"]=1;m["M"]=1024;m["G"]=1048576;m["T"]=1073741824; printf "%d", (u in m)?n*m[u]:n/1024}'
}
over() { [[ $1 =~ ^[0-9]+(\.[0-9]+)?$ ]] && awk -v a="$1" -v b="$2" 'BEGIN{exit !(a+0>=b+0)}'; }
node=$(hostname -s)

printf 'Way back for container %s, %s. Read-only; nothing was changed.\n\n' "$CT" "$(date '+%F %H:%M %Z')"

# ---- is it safe to touch at all? ----------------------------------------
run "container config" pct config "$CT" --current 1 || { echo "Cannot read the config of container $CT. Wrong number, wrong node, or not root."; printf -- '- %s\n' "${GAPS[@]}"; exit 3; }
cfg=$OUT
get() { sed -n "s/^$1: //p" <<<"$cfg" | head -n1; }
rootfs=$(get rootfs)
[ -n "$rootfs" ] || { echo "The config came back without a root disk line, so nothing can be said about it."; exit 3; }
lock=$(get lock)
[ -n "$lock" ] && STOP+=("it has a '$lock' lock: some task holds it, or one died. Find that task first; never unlock on a guess")
[ "$(get template)" = 1 ] && STOP+=("it is a template; clone it and change the clone")
[ "$(get protection)" = 1 ] && echo "Note: protection is on, so disk changes are refused until the owner turns it off."
# Without a filter by number: a backup of several guests carries no number at all.
if run "running tasks" pvesh get "/nodes/$node/tasks" --source active --output-format json; then
  if l=$(json ARRAY id type status); then
    while IFS='|' read -r id ty st; do
      case "$st" in RUNNING|'') ;; *) continue ;; esac
      if [ "$id" = "$CT" ]; then STOP+=("a task ($ty) is running on it now; wait for it to end")
      elif [ "$ty" = vzdump ] && [ -z "$id" ]; then STOP+=("a backup of several guests is running and may include it; wait for it to end"); fi
    done < <([ -n "$l" ] && printf '%s\n' "$l")
  else GAPS+=("running tasks: answer not readable"); fi
fi
live=unknown diskused=0
if run "state" pvesh get "/nodes/$node/lxc/$CT/status/current" --output-format json; then
  if l=$(json HASH status disk); then IFS='|' read -r live diskused <<<"$l"; else GAPS+=("state: answer not readable"); fi
fi
[[ $diskused =~ ^[0-9]+$ ]] || diskused=0
echo "State now: $(clean <<<"${live:-unknown}")"
if run "pending changes" pct pending "$CT"; then
  p=$(awk '($1=="new"||$1=="del")&&$2~/^[a-z][a-z0-9._-]*:?$/{print $2}' <<<"$OUT" | tr -d ':' | sort -u | tr '\n' ' ')
  [ -n "$p" ] && echo "Note: these settings already wait for a restart and will take effect with yours: $(clean <<<"$p")"
fi
ha=no
if command -v ha-manager >/dev/null && run "high availability" ha-manager config; then
  grep -qE "^ct:$CT( |$)" <<<"$OUT" && { ha=yes; echo "Note: high availability manages it and can start it again behind your back."; }
fi

# ---- disks --------------------------------------------------------------
echo "Disks:"
declare -A used=()
sizes=0 parts=0
while IFS= read -r line; do
  if [[ $line =~ ^lxc\.mount[a-z.]*:\ *([^ ]+)\ *([^ ]*) ]]; then
    src=${BASH_REMATCH[1]} where=/${BASH_REMATCH[2]#/}
    case "$line" in lxc.mount.auto:*) continue ;; esac
    case "$src" in /dev/*) kind="host device" ;; /*) kind="host folder" ;; *) continue ;; esac
    NOTCOVERED+=("$where (an lxc.mount line) is a $kind, added by hand; Proxmox does not know it is there")
    printf '  lxc.mount at %s: %s\n' "$where" "$kind" | clean
    continue
  fi
  [[ $line =~ ^(rootfs|mp[0-9]+):\ (.*)$ ]] || continue
  key=${BASH_REMATCH[1]} v=${BASH_REMATCH[2]} vol=${BASH_REMATCH[2]%%,*}
  where=/; [[ ,$v, =~ ,mp=([^,]*), ]] && where=${BASH_REMATCH[1]}
  if [[ $vol == /dev/* ]]; then kind="host device"; NOTCOVERED+=("$where ($key) is a host device")
  elif [[ $vol == /* ]]; then kind="host folder"; NOTCOVERED+=("$where ($key) is a folder of the host, shared with whatever else uses it")
  else
    kind="volume on ${vol%%:*}"; used[${vol%%:*}]=1
    if [ "$key" != rootfs ] && [[ ,$v, != *,backup=1,* ]]; then kind+=", NOT in backups"; NOBACKUP+=("$where ($key) is left out of backups (no backup=1)")
    else
      parts=$((parts + 1)); sz=''; [[ ,$v, =~ ,size=([0-9.]+[KMGT]?), ]] && sz=${BASH_REMATCH[1]}
      if [ -n "$sz" ]; then [ $sizes = unknown ] || sizes=$((sizes + $(kib "$sz"))); else sizes=unknown; fi
    fi
  fi
  printf '  %s at %s: %s\n' "$key" "$where" "$kind" | clean
done <<<"$cfg"

# ---- snapshot possible? ---------------------------------------------------
snap=unknown
if run "snapshot support" pvesh get "/nodes/$node/lxc/$CT/feature" --feature snapshot --output-format json; then
  case "$(tr -d ' \n' <<<"$OUT")" in
    *'"hasFeature":1'*|*'"hasFeature":true'*) snap=yes ;;
    *'"hasFeature":0'*|*'"hasFeature":false'*) snap=no ;;
    *) GAPS+=("snapshot support: answer not readable") ;;
  esac
fi
echo "Snapshot possible: $snap"
if run "snapshots" pct listsnapshot "$CT"; then
  old=$(awk '$1=="`->"&&$2!="current"{print $2" ("$3")"}' <<<"$OUT" | tr '\n' ' ')
  echo "Snapshots there now: $(clean <<<"${old:-none}")"
fi
stores=''
declare -A there=()
if run "storage list" pvesm status; then
  stores=$OUT
  while read -r n ty s _ _ _ pc; do
    [ -n "$n" ] && [ -n "${used[$n]:-}" ] || continue
    there[$n]=1
    [ "$s" = active ] || STOP+=("storage $n, which holds its disks, is $s")
    if over "${pc%\%}" 90; then STOP+=("storage $n is $pc full; a snapshot keeps old blocks and can fill it. Make room first")
    elif over "${pc%\%}" 80; then echo "Note: storage $n is $pc full. Keep a snapshot there for hours, not weeks."; fi
    [ "$ty" = lvmthin ] || continue
    # A thin pool has a second fill level, for its own records. Full means broken.
    run "pool of storage $n" pvesh get "/storage/$n" --output-format json || continue
    if l=$(json HASH vgname thinpool) && [[ $l =~ ^([A-Za-z0-9+_.][A-Za-z0-9+_.-]*)\|([A-Za-z0-9+_.][A-Za-z0-9+_.-]*)$ ]]; then
      if run "fill level of the pool of $n" lvs --noheadings -o metadata_percent "${BASH_REMATCH[1]}/${BASH_REMATCH[2]}"; then
        m=${OUT// /}
        if [[ ! $m =~ ^[0-9]+(\.[0-9]+)?$ ]]; then GAPS+=("fill level of the pool of $n: answer not readable")
        elif over "$m" 85; then STOP+=("the thin pool of storage $n has used $m% of its metadata; a snapshot needs more. Enlarge that first"); fi
      fi
    else GAPS+=("pool of storage $n: answer not readable"); fi
  done < <(tail -n +2 <<<"$stores")
  for n in "${!used[@]}"; do [ -n "${there[$n]:-}" ] || GAPS+=("storage $n holds its disks but is not in the storage list"); done
fi

# ---- backups ---------------------------------------------------------------
newest='' newest_t=0 first='' seen=0
if run "backup storages" pvesm status --content backup; then
  blist=$OUT
  while read -r n _ s _; do
    [ "$s" = active ] || { [ "$s" = disabled ] || GAPS+=("backup storage $n is $s, so its backups are not counted"); continue; }
    [ -n "$first" ] || first=$n
    [ "$n" = "$STORE" ] && seen=1
    run "backups on $n" pvesm list "$n" --content backup --vmid "$CT" || continue
    while read -r volid _ _ size _; do
      # Only a backup of a container with this number counts, not one of a VM that had it once.
      if [[ $volid =~ (^|[:/])vzdump-lxc-"$CT"-([0-9]{4})_([0-9]{2})_([0-9]{2})-([0-9]{2})_([0-9]{2})_([0-9]{2})\. ]]; then
        s="${BASH_REMATCH[2]}-${BASH_REMATCH[3]}-${BASH_REMATCH[4]} ${BASH_REMATCH[5]}:${BASH_REMATCH[6]}:${BASH_REMATCH[7]}"
      elif [[ $volid =~ [:/]ct/"$CT"/([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}Z)$ ]]; then s=${BASH_REMATCH[1]}
      else continue; fi
      [ "${size#\~}" = 0 ] && continue
      e=$(date -d "$s" +%s 2>/dev/null) || continue
      if [ "$e" -gt $(($(date +%s) + 600)) ]; then GAPS+=("a backup on $n is dated in the future, so a clock is wrong; it was not counted"); continue; fi
      [ "$e" -gt "$newest_t" ] && { newest_t=$e; newest=$volid; }
    done < <(tail -n +2 <<<"$OUT")
  done < <(tail -n +2 <<<"$blist")
  if [ -n "$STORE" ] && [ $seen = 0 ]; then STOP+=("storage $STORE is not an active backup storage here"); fi
fi
fresh=no
if [ -n "$newest" ]; then
  h=$((($(date +%s) - newest_t) / 3600))
  echo "Newest backup: $(clean <<<"$newest"), $h hours old. Listed is not tested: only a restore proves it, and a number can have belonged to another container before."
  [ $h -le $((MAXAGE * 24)) ] && fresh=yes
else echo "Newest backup: none found"; fi
[ -n "$STORE" ] || STORE=$first

# ---- answer ------------------------------------------------------------------
[ ${#GAPS[@]} -gt 0 ] && { echo; echo "Unknown, not fine:"; printf -- '- %s\n' "${GAPS[@]}" | clean; }
if [ ${#STOP[@]} -gt 0 ]; then echo; echo "STOP. Do not change container $CT yet:"; printf -- '- %s\n' "${STOP[@]}" | clean; exit 1; fi
tag="pre-$(date +%Y%m%d-%H%M)"
# keep-all: without it vzdump may delete older backups by the storage's clean-up rule.
keep='--prune-backups keep-all=1'
start=''; [ "$live" = running ] && start=' --start 1'
echo
if [ $snap = yes ]; then
  cat <<X
Best way back: a snapshot. Proposed, NOT run:
  before:  pct snapshot $CT $tag
  undo:    pct rollback $CT $tag$start
           It stops the container, throws away everything written since, and brings
           the old settings back too. On ZFS only the newest snapshot can be used.
  after:   pct delsnapshot $CT $tag   (once the change has proved itself)
X
  [ $fresh = yes ] || echo "No backup from the last $MAXAGE day(s). A snapshot sits on the same disks and is not a backup${STORE:+; for a risky change also run: vzdump $CT --storage $STORE --mode snapshot $keep}."
  [ ${#NOBACKUP[@]} -eq 0 ] || { echo "The snapshot holds these, a backup does not:"; printf -- '- %s\n' "${NOBACKUP[@]}" | clean; }
elif [ -n "$STORE" ]; then
  if [ ${#NOBACKUP[@]} -gt 0 ]; then
    echo "STOP. A snapshot is not possible, and a backup would leave data out:"
    printf -- '- %s\n' "${NOBACKUP[@]}" | clean
    echo "First set backup=1 on it (a change, needs a yes) or save that data another way."
    exit 1
  fi
  room=''
  read -r sty avail bp < <(awk -v n="$STORE" '$1==n{print $2,$6,$7}' <<<"$stores")
  if [ "${sty:-}" != pbs ]; then # a backup server stores only what is new
    need=$((diskused / 1024))
    if [[ ! ${avail:-} =~ ^[0-9]+$ ]]; then room="not known"
    elif [ $need -gt "$avail" ]; then echo "STOP. $STORE has $((avail / 1048576)) GB free; the root disk alone holds $((need / 1048576)) GB before compression. Make room or name another with --storage."; exit 1
    elif [ "$sizes" != unknown ] && [ "$avail" -ge "$sizes" ]; then :
    elif [ $parts = 1 ] && [ $need -gt 0 ]; then :
    else room="maybe too small for the disks of this container, whose real use is not known"; fi
    [ -z "$room" ] || { GAPS+=("room on $STORE: $room"); echo "Unknown, not fine:"; echo "- room on $STORE: $room"; }
  fi
  mode=stop; down="the container is down while it runs"
  [ $ha = yes ] && { mode=suspend; down="stop mode is refused under high availability; needs room in the temporary folder"; }
  over "${bp%\%}" 90 && { echo "STOP. Backup storage $STORE is $bp full. Make room or name another with --storage."; exit 1; }
  why="snapshots are not possible here"; [ $snap = unknown ] && why="snapshot support is unknown"
  cat <<X
Best way back: a backup ($why). Proposed, NOT run:
  before:  vzdump $CT --storage $STORE --mode $mode $keep
           ($down)
  check:   the task must end with OK, and: pvesm list $STORE --content backup --vmid $CT
  undo:    restore that file to an UNUSED number first, look at it, then swap.
           A restore over $CT destroys the present container.
X
else
  echo "No way back found: no snapshot and no active backup storage. Do not change it; say so to the owner."
  [ ${#GAPS[@]} -gt 0 ] && exit 3
  exit 1
fi
echo
echo "This undo does NOT cover:"
[ ${#NOTCOVERED[@]} -gt 0 ] && printf -- '- %s\n' "${NOTCOVERED[@]}" | clean
echo "- anything outside the container: DNS, proxy, firewall, tailnet policy, other services, mail or messages already sent"
echo "- data users write between the change and the undo; it is lost"
[ ${#GAPS[@]} -gt 0 ] && exit 3
exit 0
)
main "$@"

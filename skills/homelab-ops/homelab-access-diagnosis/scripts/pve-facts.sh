#!/usr/bin/env bash
# pve-facts.sh: read-only facts about a Proxmox VE host and, if asked, one container.
# Run it as root ON the Proxmox host, or give the owner the file to run there:
# save it, then "bash pve-facts.sh 105". Do not paste the text into a shell.
# It starts, stops, writes and repairs nothing. A check that fails or hangs is
# reported as "unknown", never as healthy.
#
#   pve-facts.sh [CTID] [--inside] [--share] [--timeout SECONDS]
#
#   CTID       also look at this container
#   --inside   also run four fixed read-only commands inside it (needs CTID)
#   --share    hide addresses, names and paths, for a report that leaves this host;
#              read it before sending all the same
#   --timeout  seconds per check, 2 to 60 (default 12)
#
# Exit: 0 nothing flagged, 1 something flagged, 2 bad usage, 3 some checks failed.
# The brackets make this one subshell: a half-copied file does nothing, and
# "exit" cannot close the shell of somebody who pasted it anyway.
main() (
set -u
export LC_ALL=C PATH="${PATH:-/usr/bin}:/usr/sbin:/sbin"

usage() { sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
die() { printf 'pve-facts: %s\n' "$1" >&2; exit 2; }
CT='' INSIDE=0 SHARE=0 T=12 R=${PVE_FACTS_TEST_ROOT:-}
while [ $# -gt 0 ]; do
  case "$1" in
    --inside) INSIDE=1 ;;
    --share) SHARE=1 ;;
    --timeout) [ $# -ge 2 ] || usage; T=$2; shift ;;
    -h|--help) usage ;;
    -*) die "unknown option" ;;
    *) [ -z "$CT" ] || usage; CT=$1 ;;
  esac
  shift
done
[ -z "$CT" ] || [[ $CT =~ ^[1-9][0-9]{2,8}$ ]] || die "CTID must be a number from 100 up"
[ $INSIDE = 0 ] || [ -n "$CT" ] || die "--inside needs a CTID"
[[ $T =~ ^[1-9][0-9]?$ ]] && [ "$T" -ge 2 ] && [ "$T" -le 60 ] || die "--timeout must be 2 to 60"
command -v pveversion >/dev/null || die "no pveversion here: this is not a Proxmox VE host"

FLAGS=() GAPS=() OUT=''
flag() { FLAGS+=("$1"); }
gap() { GAPS+=("$1"); }
head_() { printf '\n== %s\n' "$1"; }
clean() { tr '\t' ' ' | tr -cd '[:print:]\n' | cut -c1-220; }
hide() {
  if [ $SHARE = 1 ]; then
    sed -E 's/([0-9]{1,3}\.){3}[0-9]{1,3}/<ip>/g; s/[0-9A-Za-z:]*::[0-9A-Za-z:.]*(%[0-9A-Za-z._-]+)?/<ip6>/g; s/([0-9A-Fa-f]{1,4}:){2,7}[0-9A-Fa-f]{0,4}(%[0-9A-Za-z._-]+)?/<ip6>/g'
  else cat; fi
}
show() { printf '%s\n' "${1:-(none)}" | clean | hide | sed 's/^/  /'; }
# anon KIND NAME: sets A to the name, or with --share to "<kind 1>", the same each time.
declare -A SEEN=(); SEQ=0 A=''
anon() {
  A=$2
  [ $SHARE = 1 ] || return 0
  case "$2" in local|local-lvm|local-zfs|rpool|pve/data) return 0 ;; esac
  [ -n "${SEEN[$1 $2]:-}" ] || { SEQ=$((SEQ + 1)); SEEN[$1 $2]="<$1 $SEQ>"; }
  A=${SEEN[$1 $2]}
}
# units TEXT: sets U to the unit names in the first column; --share keeps only well-known ones.
units() {
  local u; U=''
  while read -r u _; do
    [ -n "$u" ] || continue
    if [ $SHARE = 1 ] && [[ ! $u =~ ^(ssh|sshd|networking|tailscaled|docker|containerd|cron|postfix|postfix@-|chrony|corosync|lxcfs|qmeventd|pveproxy|pvedaemon|pvestatd|pvescheduler|pve-cluster|pve-daily-update|pve-firewall|pve-guests|pve-ha-crm|pve-ha-lrm|pve-container@[0-9]+|zfs-mount|zfs-import-cache|zfs-import-scan|zfs-zed|systemd-modules-load|systemd-networkd|systemd-networkd-wait-online|systemd-resolved|systemd-timesyncd|logrotate|apt-daily|apt-daily-upgrade|fstrim)\.(service|timer|socket)$ ]]; then
      anon unit "$u"; u=$A
    fi
    U+="$u "
  done <<<"$1"
}
# run LABEL COMMAND...: fills OUT; returns 1 and records a gap when the command fails.
# It stops waiting a little after the time limit, even for a command that cannot be
# killed (a dead network disk) or that left a child behind.
run() {
  local label=$1 rc fd part; shift
  OUT=''
  if ! command -v "$1" >/dev/null; then gap "$label: $1 is not installed"; return 1; fi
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
    124|137) gap "$label: no answer in ${T}s" ;;
    *) gap "$label: failed with code $rc" ;;
  esac
  return 1
}
# json FIELDS...: turns a JSON list in OUT into lines "a|b|c".
json() {
  # shellcheck disable=SC2016
  printf '%s' "$OUT" | timeout -k 2 "$T" perl -MJSON::PP -e '
    local $/; my $d = eval { decode_json(<STDIN>) }; exit 3 if ref $d ne "ARRAY";
    for my $r (@$d) { print join("|", map { my $v = $r->{$_} // ""; $v =~ s/[|\n]/ /g; $v } @ARGV), "\n" }' "$@"
}
num() { [[ $1 =~ ^[0-9]+(\.[0-9]+)?$ ]]; }
over() { num "$1" && awk -v a="$1" -v b="$2" 'BEGIN{exit !(a+0>=b+0)}'; }
psi() { # label file
  local f=$2 k a rest a60
  if [ ! -r "$f" ]; then gap "$1 pressure: not readable"; return; fi
  while read -r k a rest; do
    case "$k" in some|full) ;; *) continue ;; esac
    a60=${rest#avg60=}; a60=${a60%% *}
    printf '  %-22s %s %s, avg60=%s%%\n' "$1" "$k" "$a" "${a60:-?}"
    [ "$k" = some ] && over "${a60:-x}" 20 && flag "$1 pressure: work waited ${a60}% of the last minute"
  done <"$f"
}

printf 'Proxmox facts, %s. Read-only; nothing was changed.\n' "$(date '+%F %H:%M %Z')"

# ---- host --------------------------------------------------------------
head_ "Host"
run "version" pveversion && show "$OUT"
cpus=$(nproc 2>/dev/null || echo '?')
if read -r l1 l5 l15 _ <"$R/proc/loadavg"; then
  printf '  load %s %s %s on %s CPUs\n' "$l1" "$l5" "$l15" "$cpus"
  num "$cpus" && over "$l5" $((cpus * 2)) && flag "load $l5 is at least twice the $cpus CPUs"
else gap "load: not readable"; fi
for x in cpu memory io; do psi "host $x" "$R/proc/pressure/$x"; done
mem=$(awk '/^MemTotal:/{t=$2}/^MemAvailable:/{a=$2}/^SwapTotal:/{s=$2}/^SwapFree:/{f=$2}
  END{if(t)printf "%d %d %d %d %d",t/1024,a/1024,a*100/t,s/1024,(s-f)/1024}' "$R/proc/meminfo" 2>/dev/null)
if [ -n "$mem" ]; then
  read -r mt ma mp st su <<<"$mem"
  printf '  memory %s MB, available %s MB (%s%%); swap %s MB, used %s MB\n' "$mt" "$ma" "$mp" "$st" "$su"
  [ "$mp" -lt 8 ] && flag "only ${mp}% of the host memory is available"
else gap "memory: not readable"; fi
arc=$(awk '$1=="size"{s=$3}$1=="c_max"{m=$3}END{if(m)printf "%d MB of at most %d MB",s/1048576,m/1048576}' "$R/proc/spl/kstat/zfs/arcstats" 2>/dev/null)
[ -n "$arc" ] && printf '  ZFS cache (ARC) %s\n' "$arc"
if run "failed units" systemctl --failed --no-legend --plain --no-pager; then
  units "$OUT"
  printf '  failed units: %s\n' "${U:-none}" | clean
  [ -n "$U" ] && flag "failed system units on the host"
fi

# ---- storage -----------------------------------------------------------
head_ "Local disks (space, then inodes)"
for col in pcent ipcent; do
  # A broken mount makes df end with code 1 and still list the rest: read what came.
  run "df $col" df -l "--output=fstype,$col,target" -x tmpfs -x devtmpfs -x overlay -x squashfs -x efivarfs
  what=''; [ $col = ipcent ] && what=' inodes'
  while read -r type pct mnt; do
    pct=${pct%\%}; num "$pct" || continue
    [ "$mnt" = / ] || { anon path "$mnt"; mnt=$A; }
    { [ $col = pcent ] || [ "$pct" -ge 50 ]; } && printf '  %s%% %s (%s)%s\n' "$pct" "$mnt" "$type" "$what" | clean
    [ "$pct" -ge 85 ] && flag "$mnt is ${pct}% full${what:+ by inodes}"
  done < <(printf '%s\n' "$OUT" | tail -n +2)
done
head_ "Storage"
if run "storage list" pvesm status; then
  while read -r n ty s _ _ _ p; do
    [ -n "$n" ] || continue
    anon storage "$n"; n=$A
    printf '  %s (%s) %s, %s used\n' "$n" "$ty" "$s" "$p" | clean
    p=${p%\%}
    case "$s" in active|disabled) ;; *) flag "storage $n is $s" ;; esac
    over "$p" 85 && flag "storage $n is ${p}% full"
  done < <(printf '%s\n' "$OUT" | tail -n +2)
fi
if command -v lvs >/dev/null && run "LVM thin pools" lvs --noheadings --separator '|' -o vg_name,lv_name,segtype,data_percent,metadata_percent; then
  while IFS='|' read -r vg lv seg d m; do
    [ "$seg" = thin-pool ] || continue
    anon pool "${vg// /}/$lv"; n=$A
    printf '  thin pool %s: data %s%%, metadata %s%%\n' "$n" "$d" "$m"
    if ! num "$d" || ! num "$m"; then gap "thin pool $n: fill level not shown"; fi
    over "$d" 80 && flag "thin pool $n data is ${d}% full; at 100% writes fail"
    over "$m" 70 && flag "thin pool $n metadata is ${m}% full"
  done <<<"$OUT"
fi
if command -v zpool >/dev/null; then
  if run "ZFS pools" zpool list -H -o name,health,capacity,fragmentation; then
    while read -r n h c f; do
      [ -n "$n" ] || continue
      anon pool "$n"; n=$A
      printf '  ZFS pool %s: %s, %s full, %s fragmented\n' "$n" "$h" "$c" "$f"
      [ "$h" = ONLINE ] || flag "ZFS pool $n is $h"
      over "${c%\%}" 80 && flag "ZFS pool $n is $c full"
    done <<<"$OUT"
  fi
  if run "ZFS errors" zpool status -x; then
    case "$OUT" in *"all pools are healthy"*|*"no pools available"*|'') ;; *) flag "zpool status -x reports a problem"; k='pool:|state:|status:|errors:'; [ $SHARE = 1 ] && k='^ *state:|^ *status:|^ *errors: [0-9N]'; show "$(printf '%s\n' "$OUT" | grep -E "$k")" ;; esac
  fi
fi

# ---- guests ------------------------------------------------------------
head_ "Guests"
node=$(hostname -s 2>/dev/null)
declare -A STATE=(); HA=' ' listed=0
if run "high availability" pvesh get /cluster/ha/resources --output-format json; then
  if l=$(json sid state); then
    while IFS='|' read -r sid st; do case "$st" in stopped|disabled|ignored) ;; *) HA+="${sid#*:} " ;; esac; done <<<"$l"
  else gap "high availability: answer not readable"; fi
fi
guest() { # kind id name state config-folder
  local cf=$R/etc/pve/$5/$2.conf boot=unknown lock='' tpl='' nm=$3 ha=no
  [ $SHARE = 1 ] && nm='<name>'
  [[ $HA == *" $2 "* ]] && ha=yes
  if [ -r "$cf" ]; then
    boot=$(awk '/^\[/{exit} $1=="onboot:"{v=$2} END{print (v=="1")?"yes":"no"}' "$cf")
    lock=$(awk '/^\[/{exit} $1=="lock:"{print $2}' "$cf")
    tpl=$(awk '/^\[/{exit} $1=="template:"{print $2}' "$cf")
  else gap "$1 $2: config not readable"; fi
  printf '  %s %s %s %s, starts at boot: %s%s%s\n' "$1" "$2" "$nm" "$4" "$boot" "$([ $ha = yes ] && echo ', high availability')" "${lock:+, LOCKED: $lock}" | clean
  [ "$4" = running ] && [ "$boot" = no ] && [ $ha = no ] && flag "$1 $2 runs now but will stay off after a host reboot"
  [ "$4" = stopped ] && [ "$tpl" != 1 ] && { [ "$boot" = yes ] || [ $ha = yes ]; } && flag "$1 $2 is stopped although it is set to start by itself"
  [ -n "$lock" ] && flag "$1 $2 has a '$lock' lock; check for a running task before anything else"
}
if run "pct list" pct list; then
  listed=1
  while read -r id a b c; do
    [[ $id =~ ^[0-9]+$ ]] || continue
    STATE[$id]=$a; guest pct "$id" "${c:-$b}" "$a" lxc
  done <<<"$OUT"
fi
# Not "qm list": a VM without a name shifts its columns.
if run "VM list" pvesh get "/nodes/$node/qemu" --output-format json; then
  if l=$(json vmid status name); then
    while IFS='|' read -r id a nm; do [ -z "$id" ] || guest qm "$id" "${nm:-(no name)}" "$a" qemu-server; done < <(sort -n <<<"$l")
  else gap "VM list: answer not readable"; fi
fi
head_ "Backup jobs"
if run "backup jobs" pvesh get /cluster/backup --output-format json; then
  if l=$(json id enabled); then
    on=0 off=0
    while IFS='|' read -r id en; do [ -n "$id" ] || continue; if [ "$en" = 0 ]; then off=$((off + 1)); else on=$((on + 1)); fi; done <<<"$l"
    printf '  %s switched on, %s switched off\n' $on $off
    [ $off -gt 0 ] && flag "$off backup job(s) are switched off; a guest that is only in those gets no backup, and Proxmox does not list it as missing"
    [ $on -eq 0 ] && flag "no backup job is switched on"
  else gap "backup jobs: answer not readable"; fi
fi
if run "guests without a backup job" pvesh get /cluster/backup-info/not-backed-up --output-format json; then
  if l=$(json vmid type); then
    l=$(printf '%s' "$l" | tr '\n' ' ')
    printf '  in no backup job: %s\n' "${l:-none}" | clean
    [ -n "$l" ] && flag "guests in no backup job: $(printf '%s' "$l" | clean)"
  else gap "guests without a backup job: answer not readable"; fi
fi
echo "  not looked at: how old the newest backup of each guest is, and whether it restores"
head_ "Failed tasks (last 10 on this node)"
if run "failed tasks" pvesh get "/nodes/$node/tasks" --errors 1 --limit 10 --output-format json; then
  if l=$(json starttime type id status); then
    week=$(($(date +%s) - 604800)); recent=0
    while IFS='|' read -r s ty id st; do
      [[ $s =~ ^[0-9]+$ ]] || continue
      if [ $SHARE = 1 ]; then
        [[ $id =~ ^[0-9]*$ ]] || id='<id>'
        case "$st" in "job errors"|"interrupted by signal"|"unexpected status") ;; *) st='<message hidden>' ;; esac
      fi
      printf '  %s %s %s: %s\n' "$(date -d "@$s" '+%F %H:%M')" "$ty" "$id" "$st" | clean | hide
      [ "$s" -ge "$week" ] && recent=$((recent + 1))
    done <<<"$l"
    [ -n "$l" ] || echo "  (none)"
    [ $recent -gt 0 ] && flag "$recent failed task(s) in the last 7 days"
  else gap "failed tasks: answer not readable"; fi
fi

# ---- one container -----------------------------------------------------
if [ -n "$CT" ]; then
  head_ "Container $CT"
  if run "container $CT config" pct config "$CT" --current 1; then
    cfg=$OUT hidden='' lxcm=0 odd=0
    while IFS= read -r line; do
      # A value can run over several lines; what is not "key: value" is never shown.
      [[ $line =~ ^[a-z][a-z0-9._-]*: ]] || { [ -z "$line" ] || odd=1; continue; }
      k=${line%%:*} v=${line#*: }
      case "$k" in
        arch|cores|cpulimit|cpuunits|memory|swap|onboot|startup|ostype|unprivileged|features|protection|lock|template|rootfs|mp[0-9]*|net[0-9]*|dev[0-9]*)
          v=$(printf '%s' "$v" | sed -E 's/(hwaddr=)[^,]*/\1<mac>/')
          if [ $SHARE = 1 ]; then
            v=$(printf '%s' "$v" | sed -E 's/((ip|ip6|gw|gw6)=)[^,]*/\1<ip>/g; s/((^|,)(name|bridge|mp|path)=)[^,]*/\1<hidden>/g; s/((^|,)(tag|trunks)=)[^,]*/\1<vlan>/g')
            case "$k" in rootfs|mp[0-9]*|dev[0-9]*)
              vol=${v%%,*} rest=''; [[ $v == *,* ]] && rest=,${v#*,}
              if [[ $vol == *:* && $vol != /* ]]; then anon storage "${vol%%:*}"; v="$A:<volume>$rest"
              elif [[ $vol != *'=<hidden>' ]]; then v="<host path>$rest"; fi ;;
            esac
          fi
          printf '  %s: %s\n' "$k" "$v" | clean ;;
        lxc.mount*) lxcm=1; hidden+="$k " ;;
        *) [ -n "$k" ] && hidden+="$k " ;;
      esac
    done <<<"$cfg"
    [ -n "$hidden" ] && printf '  other keys, values not shown: %s\n' "$(printf '%s' "$hidden" | tr ' ' '\n' | sort -u | tr '\n' ' ' | clean)"
    [ $odd = 1 ] && echo "  some lines were not settings and are not shown"
    if ! grep -q '^rootfs: ' <<<"$cfg"; then gap "container $CT config: came back without a root disk line"
    elif ! grep -q '^unprivileged: 1' <<<"$cfg"; then flag "container $CT is privileged: root inside is close to root on the host"; fi
    while IFS= read -r line; do
      [[ $line =~ ^(mp[0-9]+):\ (.*)$ ]] || continue
      [[ ${BASH_REMATCH[2]} == /* ]] && { flag "${BASH_REMATCH[1]} of container $CT is a host path: no snapshot and no backup covers it"; continue; }
      [[ ,${BASH_REMATCH[2]}, == *,backup=1,* ]] || flag "${BASH_REMATCH[1]} of container $CT is left out of backups (no backup=1)"
    done <<<"$cfg"
    [ $lxcm = 1 ] && flag "container $CT has lxc.mount lines, which add host folders or devices by hand: no snapshot and no backup covers them"
  fi
  run "container $CT pending changes" pct pending "$CT" && { p=$(printf '%s\n' "$OUT" | awk '($1=="new"||$1=="del"||$1=="delete")&&$2~/^[a-z][a-z0-9._-]*:?$/{print $2}' | tr -d ':' | tr '\n' ' '); printf '  waiting for a restart: %s\n' "$(printf '%s' "${p:-nothing}" | clean)"; }
  run "container $CT snapshots" pct listsnapshot "$CT" && { n=$(printf '%s\n' "$OUT" | awk '$1=="`->"&&$2!="current"{n++}END{print n+0}'); printf '  snapshots: %s\n' "$n"; }
  if [ "${STATE[$CT]:-}" != running ]; then
    echo "  not seen running, so disk use and live limits were not read"
    if [ $listed = 0 ]; then gap "container $CT: whether it runs"
    elif [ -z "${STATE[$CT]:-}" ]; then gap "container $CT: not in the list of this node"
    else flag "container $CT is ${STATE[$CT]}, not running"; fi
    [ $INSIDE = 1 ] && gap "inside container $CT: nothing was checked, because it was not seen running"
  else
    # Only for a running container: on a stopped one 'pct df' sets a lock and mounts its disks.
    # It may have stopped since the list was made, so look again right before.
    if ! run "container $CT disks" pct status "$CT"; then :
    elif [ "$OUT" != "status: running" ]; then gap "container $CT disks: it is no longer running"
    elif run "container $CT disks" pct df "$CT"; then
      root=0
      while read -r line; do
        [[ $line =~ ^([a-z]+[0-9]*)\ .*\ ([0-9]+)(\.[0-9]+)?%?\ +(/.*)$ ]] || continue
        mp=${BASH_REMATCH[1]} pc=${BASH_REMATCH[2]} path=${BASH_REMATCH[4]}
        [ "$mp" = rootfs ] && root=1
        [ "$path" = / ] || { anon path "$path"; path=$A; }
        printf '  %s: %s%% of %s\n' "$mp" "$pc" "$path" | clean
        [ "$pc" -ge 85 ] && flag "container $CT: $path is ${pc}% full"
      done < <(printf '%s\n' "$OUT" | tail -n +2)
      [ $root = 1 ] || gap "container $CT disks: the answer had no line for its root disk"
    fi
    cg=$R/sys/fs/cgroup/lxc/$CT
    if [ -r "$cg/memory.current" ]; then
      cur=$(<"$cg/memory.current"); max=$(cat "$cg/memory.max" 2>/dev/null)
      printf '  memory now %s MB, limit %s\n' "$((cur / 1048576))" "$([[ $max =~ ^[0-9]+$ ]] && echo "$((max / 1048576)) MB" || echo "${max:-unknown}")"
      oom=$(awk '$1=="oom_kill"{print $2}' "$cg/memory.events" 2>/dev/null)
      printf '  killed for lack of memory since start: %s\n' "${oom:-unknown}"
      num "${oom:-x}" && [ "$oom" -gt 0 ] && flag "container $CT had $oom process(es) killed for lack of memory"
      awk '$1=="nr_periods"{p=$2}$1=="nr_throttled"{t=$2}END{if(p)printf "  held back by its CPU limit in %d%% of periods\n",t*100/p}' "$cg/cpu.stat" 2>/dev/null
      for x in cpu memory io; do psi "container $x" "$cg/$x.pressure"; done
    else gap "container $CT live limits: cgroup not readable"; fi
    if [ $INSIDE = 1 ]; then
      head_ "Inside container $CT"
      # pct hands the caller's environment, with any token in it, to the container.
      IN=(env -i "PATH=$PATH" HOME=/root LC_ALL=C)
      run "inside: system" "${IN[@]}" pct exec "$CT" -- cat /etc/os-release && show "$(printf '%s\n' "$OUT" | sed -n 's/^PRETTY_NAME=//p')"
      if run "inside: failed units" "${IN[@]}" pct exec "$CT" -- systemctl --failed --no-legend --plain --no-pager; then
        units "$OUT"
        printf '  failed units: %s\n' "${U:-none}" | clean; [ -n "$U" ] && flag "failed units inside container $CT"
      fi
      run "inside: inodes" "${IN[@]}" pct exec "$CT" -- df -Pi / && show "$(printf '%s\n' "$OUT" | awk 'NR==2{print "inodes used on /: "$5}')"
      run "inside: listening ports" "${IN[@]}" pct exec "$CT" -- ss -Hlnt && show "$(printf '%s\n' "$OUT" | awk '{print "listens on "$4}' | sort -u | head -n 25)"
    fi
  fi
fi

# ---- summary -----------------------------------------------------------
head_ "Look here first"
if [ ${#FLAGS[@]} -eq 0 ]; then echo "  nothing flagged in the checks that worked"; else printf -- '  - %s\n' "${FLAGS[@]}" | clean | hide; fi
if [ ${#GAPS[@]} -gt 0 ]; then
  head_ "Check incomplete: these are unknown, not healthy"
  printf -- '  - %s\n' "${GAPS[@]}" | clean | hide
fi
[ ${#FLAGS[@]} -gt 0 ] && exit 1
[ ${#GAPS[@]} -gt 0 ] && exit 3
exit 0
)
main "$@"

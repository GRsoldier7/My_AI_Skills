#!/usr/bin/env bash
# Made-up Proxmox host: stub programs and a fake /proc, /sys and /etc/pve.
# Every stub logs its call, and the test fails if a call outside the read-only list ran.
set -u
PV="hun"; PV="${PV}ter2"   # practice value for the hide-the-value tests, built at run time so that no secret-shaped text sits in this file
here=$(cd "$(dirname "$0")" && pwd); S=$here/../scripts/pve-facts.sh
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
B=$D/bin R=$D/root; export CALLS=$D/calls O=$D/out
mkdir -p "$B" "$O" "$R/proc/pressure" "$R/etc/pve/lxc" "$R/etc/pve/qemu-server" "$R/sys/fs/cgroup/lxc/105"
for c in pveversion systemctl df pvesm lvs zpool pct pvesh hostname; do
cat > "$B/$c" <<X
#!/usr/bin/env bash
CALLS=$CALLS O=$O # written in, because the script may clear the environment
echo "$c \$*" >> "\$CALLS"
[ "$c \$1" = "pct exec" ] && [ -n "\${LAB_TOKEN:-}" ] && echo "LEAK into container" >> "\$CALLS"
key=\$(echo "$c \$*" | tr -c 'A-Za-z0-9\n' '_')
[ -e "\$O/\$key.hang" ] && { sleep 30; }
[ -e "\$O/\$key.held" ] && { setsid sleep 25 & cat "\$O/\$key"; exit 0; }
[ -e "\$O/\$key.part" ] && { cat "\$O/\$key"; exit 1; }
[ -e "\$O/\$key.rc" ] && exit "\$(cat "\$O/\$key.rc")"
[ -e "\$O/\$key" ] && { cat "\$O/\$key"; exit 0; }
[ -e "\$O/$c" ] && { cat "\$O/$c"; exit 0; }
exit 0
X
chmod +x "$B/$c"; done
put() { key=$(echo "$1" | tr -c 'A-Za-z0-9\n' '_'); cat > "$O/$key"; }
brk() { key=$(echo "$1" | tr -c 'A-Za-z0-9\n' '_'); echo "$2" > "$O/$key.$3"; }
base() {
  rm -rf "${O:?}"/*; : > "$CALLS"
  echo 'pve-manager/9.3.1/abc (running kernel: 7.0.1-pve)' | put pveversion
  echo lab | put 'hostname -s'
  echo '0.50 0.40 0.30 1/300 999' > "$R/proc/loadavg"
  for x in cpu memory io; do printf 'some avg10=0.00 avg60=1.20 avg300=0.00 total=1\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=1\n' > "$R/proc/pressure/$x"; cp "$R/proc/pressure/$x" "$R/sys/fs/cgroup/lxc/105/$x.pressure"; done
  printf 'MemTotal: 32000000 kB\nMemAvailable: 16000000 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n' > "$R/proc/meminfo"
  printf 'Type Use%% Mounted on\next4 40%% /\n' | put 'df -l --output=fstype,pcent,target -x tmpfs -x devtmpfs -x overlay -x squashfs -x efivarfs'
  printf 'Type IUse%% Mounted on\next4 10%% /\n' | put 'df -l --output=fstype,ipcent,target -x tmpfs -x devtmpfs -x overlay -x squashfs -x efivarfs'
  printf 'Name Type Status Total (KiB) Used (KiB) Available (KiB) %%\nlocal dir active 100 40 60 40.00%%\ntank zfspool active 100 50 50 50.00%%\nold nfs disabled 0 0 0 N/A\n' | put 'pvesm status'
  printf '  pve|data|thin-pool|42.10|3.20\n  pve|root|linear||\n' | put lvs
  printf 'tank\tONLINE\t41%%\t12%%\n' | put 'zpool list -H -o name,health,capacity,fragmentation'
  echo 'all pools are healthy' | put 'zpool status -x'
  printf 'VMID       Status     Lock         Name                \n105        running                 web-app\n106        stopped                 spare\n' | put 'pct list'
  echo '[{"vmid":200,"name":"router vm","status":"running"}]' | put 'pvesh get /nodes/lab/qemu --output-format json'
  echo '[]' | put 'pvesh get /cluster/ha/resources --output-format json'
  echo '[{"id":"backup-1","enabled":1},{"id":"backup-2"}]' | put 'pvesh get /cluster/backup --output-format json'
  printf 'arch: amd64\nonboot: 1\nhostname: web-app\n[pre-x]\nonboot: 0\nlock: backup\n' > "$R/etc/pve/lxc/105.conf"
  printf 'arch: amd64\n' > "$R/etc/pve/lxc/106.conf"; printf 'onboot: 1\n' > "$R/etc/pve/qemu-server/200.conf"
  echo '[]' | put 'pvesh get /cluster/backup-info/not-backed-up --output-format json'
  echo '[]' | put 'pvesh get /nodes/lab/tasks --errors 1 --limit 10 --output-format json'
  cat <<'C' | sed "s/@PV@/$PV/" | put 'pct config 105 --current 1'
arch: amd64
cores: 2
description: password%3A @PV@-in-notes
env: API_KEY=do-not-show
features: keyctl=1,nesting=1
hostname: web-app
memory: 2048
net0: name=eth0,bridge=vmbr0,gw=192.0.2.1,hwaddr=BC:24:11:AA:BB:CC,ip=192.0.2.15/24,type=veth
onboot: 1
rootfs: tank:subvol-105-disk-0,size=8G
unprivileged: 1
lxc.environment: TOKEN=also-hidden
C
  echo 'status: running' | put 'pct status 105'
  printf 'cur memory: 2048\n' | put 'pct pending 105'
  printf '`-> pre-old                2026-11-01 10:00:00     current app version\n `-> current                                             You are here!\n' | put 'pct listsnapshot 105'
  printf 'MP     Volume                  Size Used Avail Use%% Path\nrootfs tank:subvol-105-disk-0  8.0G 2.0G  6.0G 25.0 /\n' | put 'pct df 105'
  echo 900000000 > "$R/sys/fs/cgroup/lxc/105/memory.current"; echo 2147483648 > "$R/sys/fs/cgroup/lxc/105/memory.max"
  printf 'oom 0\noom_kill 0\n' > "$R/sys/fs/cgroup/lxc/105/memory.events"; printf 'nr_periods 100\nnr_throttled 5\n' > "$R/sys/fs/cgroup/lxc/105/cpu.stat"
  echo 'PRETTY_NAME="Debian GNU/Linux 13"' | put 'pct exec 105 -- cat /etc/os-release'
  printf 'LISTEN 0 128 0.0.0.0:80 0.0.0.0:*\n' | put 'pct exec 105 -- ss -Hlnt'
}
pass=0 fail=0 LAST=''
t() { # name rc must-have must-not-have args
  local n=$1 rc=$2 yes=$3 no=$4 got; shift 4
  LAST=$(PATH="$B:$PATH" PVE_FACTS_TEST_ROOT=$R bash "$S" "$@" 2>&1); got=$?
  if [ $got = "$rc" ] && [[ $LAST == *"$yes"* ]] && { [ -z "$no" ] || [[ $LAST != *"$no"* ]]; }; then pass=$((pass+1)); else fail=$((fail+1)); printf 'FAIL %s rc=%s want %s\n%s\n' "$n" "$got" "$rc" "$LAST"; fi
}
base; t "healthy host"            0 "nothing flagged" "unknown"
base; t "healthy container"       0 "snapshots: 1" "$PV" 105
t "env value hidden"              0 "other keys, values not shown: description env hostname lxc.environment" "do-not-show" 105
t "lxc env value hidden"          0 "Container 105" "also-hidden" 105
t "mac always hidden"             0 "hwaddr=<mac>" "BC:24" 105
t "share hides address"           0 "ip=<ip>" "192.0.2" 105 --share
t "share hides guest names"       0 "<name>" "web-app" 105 --share
t "inside"                        0 "Debian GNU/Linux 13" "" 105 --inside
t "inside, shared ports"          0 "listens on <ip>:80" "0.0.0.0" 105 --inside --share
base; t "empty config is unknown"  1 "without a root disk line" "is privileged" 106
base; printf 'unprivileged: 1\nrootfs: tank:a,size=1G\n' | put 'pct config 106 --current 1'; t "stopped is not mounted"  1 "container 106 is stopped, not running" "" 106
grep -q 'pct df' "$CALLS" && { echo "FAIL: pct df ran on a stopped container"; fail=$((fail+1)); }
base; brk 'pvesm status' 1 hang; t "hang is unknown" 3 "storage list: no answer in 2s" "storage list: failed" --timeout 2
base; brk 'zpool status -x' 1 rc; t "failure is unknown" 3 "ZFS errors: failed with code 1" ""
base; brk 'pct list' 1 rc; t "no list, no guess" 3 "not seen running" "" 105
base; echo 'not json' | put 'pvesh get /nodes/lab/tasks --errors 1 --limit 10 --output-format json'; t "bad json" 3 "failed tasks: answer not readable" ""
base; echo '{"a":1}' | put 'pvesh get /nodes/lab/tasks --errors 1 --limit 10 --output-format json'; t "wrong json" 3 "failed tasks: answer not readable" ""
base; printf 'arch: amd64\n' > "$R/etc/pve/lxc/105.conf"; t "onboot missing" 1 "will stay off after a host reboot" ""
base; printf 'onboot: 1\nlock: backup\n' > "$R/etc/pve/lxc/105.conf"; t "lock" 1 "'backup' lock" ""
base; printf '  pve|data|thin-pool|88.10|74.20\n' | put lvs; t "thin pool" 1 "metadata is 74.20% full" ""
base; printf 'tank\tDEGRADED\t91%%\t12%%\n' | put 'zpool list -H -o name,health,capacity,fragmentation'; printf '  pool: tank\n state: DEGRADED\nerrors: No known data errors\n' | put 'zpool status -x'; t "zfs degraded" 1 "tank is DEGRADED" ""
base; printf 'Name Type Status T U A %%\nshare nfs inactive 0 0 0 0.00%%\n' | put 'pvesm status'; t "storage inactive" 1 "storage share is inactive" ""
base; printf 'oom_kill 3\n' > "$R/sys/fs/cgroup/lxc/105/memory.events"; t "memory kills" 1 "had 3 process(es) killed" "" 105
base; printf 'some avg10=40.00 avg60=35.50 avg300=9 total=1\nfull avg10=1 avg60=2.00 avg300=1 total=1\n' > "$R/proc/pressure/io"; t "io pressure" 1 "waited 35.50%" ""
base; echo "[{\"starttime\":$(date +%s),\"type\":\"vzdump\",\"id\":\"105\",\"status\":\"job errors\"}]" | put 'pvesh get /nodes/lab/tasks --errors 1 --limit 10 --output-format json'; t "recent failed task" 1 "1 failed task(s)" ""
base; echo '[{"starttime":1700000000,"type":"vzdump","id":"105","status":"x|y\u001b[31m"}]' | put 'pvesh get /nodes/lab/tasks --errors 1 --limit 10 --output-format json'; t "old failed task shown, not flagged" 0 "vzdump 105: x y" "$(printf '\033')"
base; echo '[{"vmid":106,"type":"lxc","name":"spare"}]' | put 'pvesh get /cluster/backup-info/not-backed-up --output-format json'; t "no backup job" 1 "in no backup job: 106|lxc" ""
base; printf 'unprivileged: 0\nrootfs: tank:x,size=8G\nmp0: /mnt/bindmounts/media,mp=/media\nmp1: tank:y,mp=/data,size=1G\nmp2: tank:z,mp=/db,backup=1,size=1G\n' | put 'pct config 105 --current 1'; t "mounts" 1 "mp1 of container 105 is left out of backups" "mp2 of container" 105
[[ $LAST == *"mp0 of container 105 is a host path"* && $LAST == *"is privileged"* ]] || { echo "FAIL mounts 2"; fail=$((fail+1)); }
t "share hides host path" 1 "mp0: <host path>" "bindmounts" 105 --share
# ---- found by a reviewer who tried to break it ----
DFP='df -l --output=fstype,pcent,target -x tmpfs -x devtmpfs -x overlay -x squashfs -x efivarfs'
QEMU='pvesh get /nodes/lab/qemu --output-format json'; JOBS='pvesh get /cluster/backup --output-format json'; HAR='pvesh get /cluster/ha/resources --output-format json'
base; printf 'rootfs: tank:a,size=1G\nunprivileged: 1\nlxc.mount.entry: /srv/secret-share data none bind 0 0\n' | put 'pct config 105 --current 1'; t "lxc.mount is a host folder" 1 "lxc.mount lines" "secret-share" 105
base; printf 'MP     Volume Size Used Avail Use%% Path\n' | put 'pct df 105'; t "empty disk table is unknown" 3 "no line for its root disk" "nothing flagged in the checks that worked\n\n" 105
base; printf 'MP Volume Size Used Avail Use%% Path\nrootfs tank:a 8G 1G 7G 12.5 /\nmp0 /srv/my files 8G 1G 7G 91.0 /my data\n' | put 'pct df 105'; t "disk path with a space" 1 "/my data is 91% full" "" 105
base; t "inside on a stopped one" 1 "inside container 106: nothing was checked" "" 106 --inside
base; t "container on another node" 3 "not in the list of this node" "" 300
base; printf 'arch: amd64\nonboot: 1\n' > "$R/etc/pve/lxc/106.conf"; t "should run but does not" 1 "pct 106 is stopped although" ""
base; printf 'onboot: 1\ntemplate: 1\n' > "$R/etc/pve/lxc/106.conf"; t "a template may be stopped" 0 "nothing flagged" "although"
base; echo '[{"vmid":200,"status":"stopped"}]' | put "$QEMU"; t "VM without a name" 1 "qm 200 (no name) stopped" "200 runs now"
base; echo 'oops' | put "$QEMU"; t "VM list odd" 3 "VM list: answer not readable" ""
base; echo '[{"sid":"vm:200","state":"started"}]' | put "$HAR"; printf 'cores: 1\n' > "$R/etc/pve/qemu-server/200.conf"; t "HA starts it, no warning" 0 "high availability" "will stay off"
base; echo '[{"id":"a","enabled":0},{"id":"b","enabled":1}]' | put "$JOBS"; t "backup job switched off" 1 "1 backup job(s) are switched off" "no backup job is switched on"
base; echo '[{"id":"a","enabled":false}]' | put "$JOBS"; t "all jobs off" 1 "no backup job is switched on" ""
base; echo '[]' | put "$JOBS"; t "no job at all" 1 "no backup job is switched on" ""
base; t "backup age is not claimed" 0 "not looked at: how old" ""
base; printf 'Type Use%% Mounted on\next4 40%% /\ncifs 97%% /mnt/My Films\n' | put "$DFP"; t "mount point with a space" 1 "/mnt/My Films is 97% full" ""
brk "$DFP" 1 part; t "df with code 1 is still read" 1 "/mnt/My Films is 97% full" ""; [[ $LAST == *"df pcent: failed with code 1"* ]] || { echo "FAIL df gap"; fail=$((fail+1)); }
base; brk 'pvesm status' 1 held; s0=$(date +%s); t "child that holds the pipe" 0 "nothing flagged" "" --timeout 2; [ $(($(date +%s) - s0)) -lt 8 ] || { echo "FAIL: waited for a left-over child"; fail=$((fail+1)); }
base; echo 'status: stopped' | put 'pct status 105'; t "stopped since the list" 3 "no longer running" "% of /" 105
grep -q 'pct df' "$CALLS" && { echo "FAIL: pct df ran on a container that had stopped"; fail=$((fail+1)); }
base; brk 'pct status 105' 1 rc; t "state unknown, disks not read" 3 "container 105 disks: failed with code 1" "" 105
grep -q 'pct df' "$CALLS" && { echo "FAIL: pct df ran on an unknown state"; fail=$((fail+1)); }
base; export LAB_TOKEN=made-up; t "inside with a token in the shell" 0 "Debian GNU/Linux 13" "made-up" 105 --inside; unset LAB_TOKEN
grep -q LEAK "$CALLS" && { echo "FAIL: the container got the token"; fail=$((fail+1)); } || pass=$((pass+1))
# Proxmox parts several env values with NUL bytes, and a value can run over several lines.
ENV='env: TZ=UTC\0DB_PASSWORD='"$PV"'\0PEM=-----BEGIN KEY-----\n'"$PV"'line\nHUNTER: '"$PV"'colon\n'
for a in '105' '105 --share'; do
  base; { printf 'arch: amd64\n'; printf "$ENV"; printf 'rootfs: tank:a,size=8G\nunprivileged: 1\n'; } | put 'pct config 105 --current 1'
  { printf "cur $ENV"; printf "new $ENV"; printf 'new memory: 4096\ncur memory: 2048\n'; } | put 'pct pending 105'
  # shellcheck disable=SC2086
  t "several env values stay hidden ($a)" 0 "other keys, values not shown: env" "${PV#?}" $a
  [[ $LAST == *"waiting for a restart: env memory"* && $LAST == *"rootfs: "* && $LAST != *HUNTER* ]] && pass=$((pass+1)) || { echo "FAIL: env with NUL, rest of the report"; echo "$LAST"; fail=$((fail+1)); }
done
base; { printf "$ENV"; } | put 'pct config 105 --current 1'; brk 'pct config 105 --current 1' 1 part; t "env values and a failure" 3 "container 105 config: failed with code 1" "${PV#?}" 105
# --share: nothing that identifies the place
base; X=secretnas; V6=fd00::5; L6=fe80::1; IP=198.51.100.7
printf 'Type Use%% Mounted on\next4 40%% /\nnfs 91%% /mnt/pve/%s\n' $X | put "$DFP"
printf 'mnt-%s.mount loaded failed failed x\nssh.service loaded failed failed x\npve-container@%s loaded failed failed x\nbackup-%s@%s.service loaded failed\n' $X 105.service $X $X | put 'systemctl --failed --no-legend --plain --no-pager'
printf 'Name Type Status T U A %%\n%s nfs inactive 0 0 0 0.00%%\nlocal dir active 1 1 1 3.00%%\n' $X | put 'pvesm status'
printf '  %s|thin|thin-pool|88.10|74.20\n' $X | put lvs
printf '%s\tDEGRADED\t91%%\t12%%\n' $X | put 'zpool list -H -o name,health,capacity,fragmentation'
printf '  pool: %s\n state: DEGRADED\nstatus: One or more devices\nerrors: Permanent errors in %s/a\n' $X $X | put 'zpool status -x'
echo "[{\"starttime\":$(date +%s),\"type\":\"aptupdate\",\"id\":\"$X\",\"status\":\"cannot reach $X.example $V6 $L6%eth0\"},{\"starttime\":$(date +%s),\"type\":\"vzdump\",\"id\":\"105\",\"status\":\"job errors\"}]" | put 'pvesh get /nodes/lab/tasks --errors 1 --limit 10 --output-format json'
echo "[{\"vmid\":200,\"name\":\"$X\",\"status\":\"running\"}]" | put "$QEMU"
printf 'hostname: %s\nrootfs: %s:subvol-%s,size=8G\nunprivileged: 1\nnet0: name=%s0,bridge=%sbr,gw6=%s,ip=%s/24,tag=77\nmp0: /srv/%s\nmp1: %s:vol,mp=/%s,backup=1\ndev0: /dev/%s\ndev1: path=/dev/%s,mode=0660\nlxc.mount.entry: /srv/%s x none bind\n' $X $X $X $X $X $V6 $IP $X $X $X $X $X $X | put 'pct config 105 --current 1'
printf 'MP Volume Size Used Avail Use%% Path\nrootfs %s:a 8G 1G 7G 12.5 /\nmp1 %s:b 8G 1G 7G 92.5 /%s\n' $X $X $X | put 'pct df 105'
printf 'app-%s.service loaded failed failed\n' $X | put 'pct exec 105 -- systemctl --failed --no-legend --plain --no-pager'
printf 'LISTEN 0 128 [%s]:80 *:*\nLISTEN 0 1 [%s%%eth0]:81 *:*\nLISTEN 0 1 [::1]:82 *:*\n' $V6 $L6 | put 'pct exec 105 -- ss -Hlnt'
t "share hides every name" 1 "<storage " "$X" 105 --inside --share
for w in "$V6" "$L6" "$IP" '::1' 77; do [[ $LAST == *"$w"* ]] && { echo "FAIL: --share showed $w"; echo "$LAST" | grep -F "$w"; fail=$((fail+1)); } || pass=$((pass+1)); done
for w in 'ssh.service' 'pve-container@'105.service 'local (dir)' 'job errors' 'rootfs: <storage '; do [[ $LAST == *"$w"* ]] && pass=$((pass+1)) || { echo "FAIL: --share lost $w"; echo "$LAST"; fail=$((fail+1)); }; done
t "without --share the names are there" 1 "storage $X is inactive" "<storage" 105 --inside
base; LAST=$( { echo 'export PVE_FACTS_TEST_ROOT='"$R"; cat "$S"; echo 'echo STILL-HERE'; } | PATH="$B:$PATH" bash 2>&1); [[ $LAST == *"nothing flagged"*STILL-HERE* ]] && pass=$((pass+1)) || { echo "FAIL: pasting closes the shell"; echo "$LAST" | tail -5; fail=$((fail+1)); }
LAST=$(head -n 200 "$S" | PATH="$B:$PATH" bash 2>&1); [[ $LAST != *"Proxmox facts"* ]] && pass=$((pass+1)) || { echo "FAIL: a half file ran"; fail=$((fail+1)); }
for bad in '99' '0105' 'abc' '105;id' '--inside' '105 106' '--bogus' '105 --timeout 0' '105 --timeout'; do set -f; # shellcheck disable=SC2086
  t "refuses: $bad" 2 "" "" $bad; set +f; done
LAST=$(PATH=/usr/bin:/bin bash "$S" 2>&1); [ $? = 2 ] && [[ $LAST == *"not a Proxmox"* ]] && pass=$((pass+1)) || { echo "FAIL: not a Proxmox host"; fail=$((fail+1)); }
base; for a in '' '105 --inside' '106 --inside' '105 --share'; do # shellcheck disable=SC2086
  PATH="$B:$PATH" PVE_FACTS_TEST_ROOT=$R bash "$S" $a >/dev/null 2>&1; done
if grep -vE '^(pveversion |hostname -s|systemctl --failed|df -l --output=fstype,i?pcent,target |pvesm status$|lvs --noheadings|zpool (list -H|status -x)|pct list$|pvesh get |pct config [0-9]+ --current 1$|pct (pending|listsnapshot|df|status) [0-9]+$|pct exec 105 -- (cat /etc/os-release|systemctl --failed .*|df -Pi /|ss -Hlnt)$)' "$CALLS"; then echo "FAIL: a call outside the read-only list"; fail=$((fail+1)); else pass=$((pass+1)); fi
echo "pve-facts: $pass passed, $fail failed"; [ $fail = 0 ]

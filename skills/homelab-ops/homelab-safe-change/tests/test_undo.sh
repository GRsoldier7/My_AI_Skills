#!/usr/bin/env bash
# Made-up Proxmox host. Fails if any call outside the read-only list runs.
set -u
PV="hun"; PV="${PV}ter2"   # practice value for the hide-the-value tests, built at run time so that no secret-shaped text sits in this file
here=$(cd "$(dirname "$0")" && pwd); S=$here/../scripts/undo-check.sh
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
B=$D/bin; export CALLS=$D/calls O=$D/out; mkdir -p "$B" "$O"
for c in pvesm pct pvesh hostname ha-manager lvs; do
cat > "$B/$c" <<X
#!/usr/bin/env bash
echo "$c \$*" >> "\$CALLS"
key=\$(echo "$c \$*" | tr -c 'A-Za-z0-9\n' '_')
[ -e "\$O/\$key.hang" ] && sleep 30
[ -e "\$O/\$key.held" ] && { setsid sleep 25 & cat "\$O/\$key"; exit 0; }
[ -e "\$O/\$key.part" ] && { cat "\$O/\$key"; exit 1; }
[ -e "\$O/\$key.rc" ] && exit "\$(cat "\$O/\$key.rc")"
[ -e "\$O/\$key" ] && cat "\$O/\$key"
exit 0
X
chmod +x "$B/$c"; done
k() { echo "$1" | tr -c 'A-Za-z0-9\n' '_'; }
put() { cat > "$O/$(k "$1")"; }
FEAT='pvesh get /nodes/lab/lxc/105/feature --feature snapshot --output-format json'
ACT='pvesh get /nodes/lab/tasks --source active --output-format json'
CUR='pvesh get /nodes/lab/lxc/105/status/current --output-format json'
H='Name Type Status Total (KiB) Used (KiB) Available (KiB) %'
base() {
  rm -rf "${O:?}"/*; echo lab | put 'hostname -s'
  printf 'rootfs: tank:subvol-105-disk-0,size=8G\nunprivileged: 1\n' | put 'pct config 105 --current 1'
  printf 'cur memory: 1\n' | put 'pct pending 105'; echo '[]' | put "$ACT"; echo '{"hasFeature":1}' | put "$FEAT"
  echo '{"status":"running","disk":2147483648,"maxdisk":8589934592}' | put "$CUR"
  printf '`-> current                                             You are here!\n' | put 'pct listsnapshot 105'
  printf '%s\ntank zfspool active 100 50 50 50.00%%\nbak dir active 90000000 1 80000000 50.00%%\n' "$H" | put 'pvesm status'
  printf '%s\nbak dir active 100 50 50 50.00%%\n' "$H" | put 'pvesm status --content backup'
  bk "$(date -d '5 hours ago' +%Y_%m_%d-%H_%M_%S)" 12345
}
bk() { printf 'Volid Format Type Size VMID\nbak:backup/vzdump-lxc-105-%s.tar.zst tar.zst backup %s 105\n' "$1" "$2" | put 'pvesm list bak --content backup --vmid 105'; }
pass=0 fail=0
t() { local n=$1 rc=$2 yes=$3 no=$4 got o; shift 4
  o=$(PATH="$B:$PATH" bash "$S" "$@" 2>&1); got=$?
  if [ $got = "$rc" ] && [[ $o == *"$yes"* ]] && { [ -z "$no" ] || [[ $o != *"$no"* ]]; }; then pass=$((pass+1)); else fail=$((fail+1)); printf 'FAIL %s rc=%s want %s\n%s\n\n' "$n" "$got" "$rc" "$o"; fi; }
: > "$CALLS"
base; t "snapshot path"             0 "pct snapshot 105 pre-" "No backup from" 105
base; bk 2020_01_01-00_00_00 5; t "old backup"    0 "No backup from the last 2" "" 105
base; bk "$(date +%Y_%m_%d-%H_%M_%S)" 0; t "empty backup file does not count" 0 "none found" "" 105
base; printf 'Volid Format Type Size VMID\nbak:backup/ct/105/%s pbs-ct backup ~500 105\n' "$(date -u -d '3 hours ago' +%FT%TZ)" | put 'pvesm list bak --content backup --vmid 105'; t "backup server name" 0 "3 hours old" "" 105
base; printf 'lock: backup\nrootfs: tank:a\n' | put 'pct config 105 --current 1'; t "lock" 1 "never unlock on a guess" "Proposed" 105
base; printf 'template: 1\nrootfs: tank:a\n' | put 'pct config 105 --current 1'; t "template" 1 "template" "Proposed" 105
base; echo '[{"upid":"x","id":"105","type":"vzsnapshot","status":"RUNNING"}]' | put "$ACT"; t "task running" 1 "a task (vzsnapshot) is running" "Proposed" 105
base; echo 'oops' | put "$ACT"; t "task answer odd" 3 "running tasks: answer not readable" "" 105
base; echo '{"hasFeature":0}' | put "$FEAT"; printf 'rootfs: tank:a\nmp0: /mnt/bindmounts/m,mp=/media\nmp1: tank:b,mp=/data\nmp2: tank:c,mp=/db,backup=1\n' | put 'pct config 105 --current 1'
t "unbacked volume stops a backup"   1 "/data (mp1) is left out" "Proposed" 105
printf 'rootfs: tank:a,size=2G\nmp0: /mnt/bindmounts/m,mp=/media\nmp2: tank:c,mp=/db,backup=1,size=512M\n' | put 'pct config 105 --current 1'
t "host folder named"                0 "/media (mp0) is a folder of the host" "/db (mp2)" 105
base; printf 'rootfs: tank:a\nmp1: tank:b,mp=/data\n' | put 'pct config 105 --current 1'; t "snapshot covers unbacked volume" 0 "The snapshot holds these, a backup does not" "STOP" 105
base; echo 1 > "$O/$(k "$FEAT").rc"; t "feature unknown, backup instead" 3 "snapshot support is unknown" "pct snapshot 105" 105
base; touch "$O/$(k "$FEAT").hang"; t "feature hangs" 3 "no answer in 2s" "" 105 --timeout 2
base; printf '%s\ntank zfspool active 100 95 5 95.00%%\nbak dir active 1 1 1 5.00%%\n' "$H" | put 'pvesm status'; t "storage nearly full" 1 "can fill it" "Proposed" 105
base; printf '%s\ntank zfspool inactive 0 0 0 0.00%%\n' "$H" | put 'pvesm status'; t "storage gone" 1 "is inactive" "Proposed" 105
base; echo '{"hasFeature":0}' | put "$FEAT"; echo "$H" | put 'pvesm status --content backup'; t "no way back" 1 "No way back found" "Proposed" 105
base; echo '{"hasFeature":0}' | put "$FEAT"; printf '%s\ntank zfspool active 1 1 1 5.00%%\nbak dir active 1 1 80000000 95.00%%\n' "$H" | put 'pvesm status'; t "backup storage full" 1 "Backup storage bak is 95.00% full" "Proposed" 105
base; t "unknown storage name" 1 "not an active backup storage" "Proposed" 105 --storage other
base; echo 2 > "$O/$(k 'pct config 105 --current 1').rc"; t "no config" 3 "Wrong number" "Proposed" 105
base; : | put 'pct config 105 --current 1'; t "empty config" 3 "without a root disk line" "Proposed" 105
base; printf 'ct:105\n\tstate started\n' | put 'ha-manager config'; t "high availability" 0 "behind your back" "" 105
base; printf 'ct:1055\n' | put 'ha-manager config'; t "other guest under HA" 0 "" "behind your back" 105
base; printf 'new memory: 4096\ncur memory: 2048\n' | put 'pct pending 105'; t "pending change" 0 "already wait for a restart" "" 105
# ---- found by a reviewer who tried to break it ----
no() { echo '{"hasFeature":0}' | put "$FEAT"; }
CFG='pct config 105 --current 1'; LIST='pvesm list bak --content backup --vmid 105'
base; bk 2020_01_01-00_00_00 5; t "same, in the extra advice" 0 "vzdump 105 --storage bak --mode snapshot --prune-backups keep-all=1" "" 105
base; no; t "same, as the way back" 0 "vzdump 105 --storage bak --mode stop --prune-backups keep-all=1" "" 105
base; printf 'rootfs: tank:a,size=8G\nlxc.mount.entry: /srv/films media none bind 0 0\nlxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file\nlxc.mount.entry: tmpfs run/x tmpfs rw 0 0\nlxc.mount.auto: proc sys\n' | put "$CFG"
t "lxc.mount folder named" 0 "/media (an lxc.mount line) is a host folder" "/run/x" 105; t "lxc.mount device named" 0 "/dev/net/tun (an lxc.mount line) is a host device" "" 105
base; echo '[{"id":"","type":"vzdump","status":"RUNNING"}]' | put "$ACT"; t "backup of several guests" 1 "may include it" "Proposed" 105
base; echo '[{"id":"106","type":"vzdump","status":"RUNNING"},{"id":"105","type":"vzstart","status":"OK"}]' | put "$ACT"; t "other guest, and a task that ended" 0 "Proposed" "" 105
base; no; echo '{"status":"running","disk":99999999999999}' | put "$CUR"; t "backup does not fit" 1 "before compression" "Proposed" 105
base; no; echo '{"status":"stopped","disk":0}' | put "$CUR"; printf 'rootfs: tank:a,size=900G\n' | put "$CFG"; t "use not known, may not fit" 3 "room on bak: maybe too small" "" 105
base; no; echo '{"status":"stopped","disk":0}' | put "$CUR"; t "stopped, whole disk fits" 0 "Proposed" "" 105
base; no; printf '%s\ntank zfspool active 100 50 50 50.00%%\nbak pbs active 100 50 50 50.00%%\n' "$H" | put 'pvesm status'; t "backup server: only what is new" 0 "Proposed" "before compression" 105
base; echo '{"status":"stopped","disk":0}' | put "$CUR"; t "was stopped, stays stopped" 0 "pct rollback 105 pre-" "--start 1" 105
base; t "was running, starts again" 0 "--start 1" "" 105
N=$(date -d '2 hours ago' +%Y_%m_%d-%H_%M_%S)
base; printf 'Volid Format Type Size VMID\nbak:backup/vzdump-qemu-105-%s.vma.zst vma.zst backup 5 105\n' "$N" | put "$LIST"; t "backup of a VM with that number" 0 "Newest backup: none found" "" 105
base; bk "$(date -d '3 days' +%Y_%m_%d-%H_%M_%S)" 5; t "backup from the future" 3 "dated in the future" "hours old" 105
base; printf '%s\nbak dir active 1 1 1 5.00%%\n' "$H" | put 'pvesm status'; t "disk storage not listed" 3 "storage tank holds its disks but is not" "" 105
base; printf '%s\ntank lvmthin active 100 50 50 50.00%%\nbak dir active 90000000 1 80000000 5.00%%\n' "$H" | put 'pvesm status'; echo '{"vgname":"pve","thinpool":"data"}' | put 'pvesh get /storage/tank --output-format json'
echo '  91.20' | put 'lvs --noheadings -o metadata_percent pve/data'; t "thin pool metadata" 1 "91.20% of its metadata" "Proposed" 105
echo '  11.20' | put 'lvs --noheadings -o metadata_percent pve/data'; t "thin pool fine" 0 "Proposed" "metadata" 105
echo '{"vgname":"-x","thinpool":"data"}' | put 'pvesh get /storage/tank --output-format json'; t "odd pool name is not passed on" 3 "pool of storage tank: answer not readable" "" 105
base; no; printf 'ct:105\n\tstate started\n' | put 'ha-manager config'; t "no stop mode under HA" 0 "--mode suspend" "--mode stop" 105
base; touch "$O/$(k 'pct pending 105').held"; s0=$(date +%s); t "child that holds the pipe" 0 "Proposed" "" 105 --timeout 2; [ $(($(date +%s) - s0)) -lt 8 ] || { echo "FAIL: waited for a left-over child"; fail=$((fail+1)); }
# Proxmox parts several env values with NUL bytes, and a value can run over several lines.
ENV='env: TZ=UTC\0DB_PASSWORD='"$PV"'\0PEM=-----BEGIN KEY-----\n'"$PV"'line\nHUNTER: '"$PV"'colon\n'
base; { printf "$ENV"; printf 'rootfs: tank:a,size=8G\nunprivileged: 1\n'; } | put "$CFG"; { printf "cur $ENV"; printf "new $ENV"; } | put 'pct pending 105'
t "several env values stay hidden" 0 "wait for a restart and will take effect with yours: env" "${PV#?}" 105; t "and the way back is found" 0 "pct snapshot 105 pre-" "HUNTER" 105
base; { printf "$ENV"; } | put "$CFG"; echo 1 > "$O/$(k "$CFG").part"; t "env values and a failure" 3 "failed with code 1" "${PV#?}" 105
base; o=$( { cat "$S"; echo 'echo STILL-HERE'; } | PATH="$B:$PATH" bash 2>&1 ); [[ $o == *"CTID must be"*STILL-HERE* ]] && pass=$((pass+1)) || { echo "FAIL: pasting closes the shell"; fail=$((fail+1)); }
for bad in '' '99' '105;reboot' '105 --storage ../x' '105 --storage -x' '105 106' '105 --max-age 0' '105 --yes'; do set -f; # shellcheck disable=SC2086
  t "refuses: $bad" 2 "" "Proposed" $bad; set +f; done
if grep -vE '^(hostname -s|ha-manager config|pct (config 105 --current 1|(pending|listsnapshot) 105)|lvs --noheadings -o metadata_percent pve/data|pvesm status( --content backup)?|pvesm list bak --content backup --vmid 105|pvesh get .*)$' "$CALLS"; then echo "FAIL: a call outside the read-only list"; fail=$((fail+1)); else pass=$((pass+1)); fi
echo "undo-check: $pass passed, $fail failed"; [ $fail = 0 ]

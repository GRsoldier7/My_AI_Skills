# Access paths

Setting up any of these is a change and needs the owner's yes. This page says what to ask for and how to use what exists. Names and addresses are examples. Checked against official documentation on 2026-12-16 (Proxmox VE 9.3).

## Contents
- A. Read-only Proxmox API token
- B. Forced-command SSH account
- C. Script that the owner runs
- Tailscale from a container
- Tailscale layers, in order
- What to ask the owner for

## A. Read-only Proxmox API token

A token is a user name, a token name and a secret that is shown once. With privilege separation on (the default) it holds at most what both the user and the token were given. The role `PVEAuditor` can look and not change.

Commands for the owner:

```
pveum user add facts@pve
pveum acl modify / --users facts@pve --roles PVEAuditor
pveum user token add facts@pve readonly --privsep 1 --expire <epoch seconds>
pveum acl modify / --tokens 'facts@pve!readonly' --roles PVEAuditor
pveum user token permissions facts@pve readonly
```

- Both the user and the token need the role. A separated token without its own role sees nothing.
- Narrow it when one container is enough: use `/vms/105` in place of `/`.
- Never use a token of `root@pam`.

Use it without putting the secret on the command line, where other users can see it. Keep the whole header line in a file with mode 600:

```
curl -sS --max-time 15 --cacert <ca-file> -H @<header-file> https://<host>:8006/api2/json/nodes/<node>/status
```

The header reads `Authorization: PVEAPIToken=USER@REALM!TOKENNAME=SECRET`. Use GET only.

| Question | GET path |
|---|---|
| All guests and storages at a glance | `/cluster/resources` |
| Node health | `/nodes/<node>/status` |
| One container's settings | `/nodes/<node>/lxc/<id>/config` |
| Changes that wait for a restart | `/nodes/<node>/lxc/<id>/pending` |
| Can it be snapshotted? | `/nodes/<node>/lxc/<id>/feature?feature=snapshot` |
| Failed tasks | `/nodes/<node>/tasks?errors=1` |
| Guests in no backup job (counts a switched-off job as a job) | `/cluster/backup-info/not-backed-up` |
| Backup jobs, and whether they are switched on (`enabled`) | `/cluster/backup` |

The list of waiting package updates (`/nodes/<node>/apt/update`) needs a right to modify the system, so an auditor token is refused there. That is expected. Do not ask for more rights to get it: use path C.

The settings of a container can hold notes and environment values with secrets. Read named keys, do not dump the answer.

`pvesh` on the host is the same API, but it runs as root only and can write. For diagnosis use only `pvesh get`, `pvesh ls` and `pvesh usage`.

## B. Forced-command SSH account

The target's `authorized_keys` line fixes one program and switches the rest off:

```
restrict,command="/usr/local/bin/lab-report" ssh-ed25519 AAAA... bot-readonly
```

`restrict` turns off forwarding, agent, X11 and the terminal. What the client asked for arrives in `SSH_ORIGINAL_COMMAND`. The program must compare it with a fixed list of words, never pass it to a shell, and refuse the rest with a clear message.

As the caller:
- Ask for the list of verbs first. A refused verb is the fence at work. Do not try to reword it.
- "PTY allocation request failed" is normal. Use `ssh -T`.
- If a needed check is missing, propose one new read-only verb with its exact command, instead of a shell.

## C. Script that the owner runs

For a host that no bot can reach. Give the owner the file, its checksum, what it reads, and one line to run it: `bash pve-facts.sh 105 --share`. A file, not text to paste: pasted lines run one by one, even when half of them are missing. Ask for the output. Say which lines to look at before they send it back. One script that answers all questions beats five rounds of single commands.

## Tailscale from a container

Two ways to run the client in an LXC container:

1. **Kernel mode:** the container gets the TUN device. On the host: `pct set <id> --dev0 /dev/net/tun`, then a full stop and start. Normal tools work.
2. **Userspace mode:** no device and no root needed: `tailscaled --tun=userspace-networking`, with `--socks5-server=localhost:1055` and `--outbound-http-proxy-listen=localhost:1055` when programs need it. Incoming connections work. Outgoing ones work only through `tailscale nc`, `tailscale ssh` or that proxy.

SSH through a userspace client, in `~/.ssh/config`:

```
Host lab
  HostName lab.<tailnet>.ts.net
  ProxyCommand tailscale --socket=<socket> nc %h %p
```

Web requests: `curl --proxy socks5h://localhost:1055 http://lab.<tailnet>.ts.net:8080/`. The `h` matters: the daemon then looks up the name, which container DNS cannot.

Use full MagicDNS names. Short names depend on search domains that containers often lack.

## Tailscale layers, in order

`reach-check.sh` follows this order. By hand:

1. `tailscale status`: is the client up and signed in? Is the peer listed? A peer that is missing is either misspelt or hidden by policy.
2. Peer offline or key expired? Keys expire after 180 days by default. Tagged devices do not expire by default.
3. `tailscale ping <peer>` tests the encrypted path only. It can work while every port is blocked.
4. `tailscale ping --icmp <peer>` goes one step further: the peer's own system has to answer, so its firewall or the policy can stop it.
5. `tailscale nc <peer> <port>` tests the real port.
6. `tailscale netcheck` is for slow or relayed connections.

`ping` works and the port is silent: look at the policy, then the peer's firewall, then whether the service listens on the tailnet address. "Refused" means it does not listen there.

**Tailscale SSH** is a separate thing from SSH over Tailscale. It answers port 22 on the tailnet address and needs two entries in the policy: network access to port 22, and an `ssh` rule with `src`, `dst` and `users`. With `check` the user signs in again in a browser, which a bot cannot do, and a tagged source cannot use a `check` rule at all.

**A tailnet list is not an inventory.** Machines without the client, and peers hidden by policy, do not show.

## What to ask the owner for

One sentence, with the narrowest thing: "Read-only access from `<bot box>` to `<host>` port `<n>` for `<check>`, until `<date>`. It cannot change anything because `<reason>`." Offer the script that the owner runs as the choice without new access.

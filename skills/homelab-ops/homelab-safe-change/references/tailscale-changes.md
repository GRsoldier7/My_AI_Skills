# Tailscale changes

Policy, tags and routes are shared by the whole tailnet, so one wrong line can open or close everything. Examples use made-up names. Checked against official documentation on 2026-12-16.

## Contents
- Do not lock yourself out
- Policy
- Tags and keys
- Tailscale SSH
- Serve and Funnel
- Subnet routes

## Do not lock yourself out

- Never change Tailscale through the only Tailscale connection you have. Open a second way first (console, local network) and test it.
- `tailscale down`, `logout` and turning on `--ssh` can cut your session. The client asks for `--accept-risk=lose-ssh`. That flag is not an answer to the question.
- For one setting use `tailscale set --<setting>`. `tailscale up` works on the full set: whatever you leave out goes back to its default or is refused. Never add `--reset` to make it go through. Tags are not a `set` matter, see below.

## Policy

1. Save the present policy file next to the new one, with the date. That copy is the undo.
2. Write `grants` for new rules. Old `acls` keep working, and both may stand in one file. Nothing is allowed until a rule allows it, so adding a narrow rule does not close the wide old one. Check whether a default "all to all" rule is still there.
3. Narrow means: one source tag, one target tag, the exact ports.
   ```
   "grants": [
     { "src": ["tag:bot"], "dst": ["tag:metrics"], "ip": ["tcp:9090"] }
   ]
   ```
4. Add `tests` for what must work AND for what must stay closed (`accept` and `deny`). The editor refuses to save a policy whose tests fail, so the rule cannot rot later.
5. The owner saves it. Then check from the bot's machine with `reach-check.sh`, both the open port and one that must stay closed.

## Tags and keys

- Tag machines that belong to nobody's desk. A tagged machine loses the rights of the user who signed it in, so rules for that user stop applying to it.
- A tag must stand in the policy file (`tagOwners`) first.
- Set it in the admin console: Machines, the menu of that machine, Edit tags. Or on the machine, with a new sign-in: `sudo tailscale up --advertise-tags=tag:server --force-reauth`, plus the other settings it already has. That cuts the connection for a moment, so have the second way in open.
- The last tag cannot be taken off in the console. Going back to a user's machine needs a new sign-in there: write that down as the undo.
- A tagged machine can use Tailscale SSH only towards other tagged machines.
- Keys run out after 180 days by default. Tagging a machine turns that off by default. With expiry off, a stolen machine stays in until it is removed: keep its rules narrow.
- Sign-in keys are secrets. Use one-time keys with an end date. They go from the owner to the machine, never through a chat or a log.

## Tailscale SSH

Needs network access to port 22 AND an `ssh` rule. `accept` lets in, `check` asks for a new sign-in (12 hours by default). A tagged source cannot use `check`. When the target is a tag, name the allowed users. `autogroup:nonroot` would let the source in as every normal user there.

It replaces the system's SSH server on the tailnet address only. The old one still answers on the local network, so lock that one down too.

For a bot, a forced-command account on ordinary SSH is narrower than a Tailscale SSH login, which gives a shell.

## Serve and Funnel

- `tailscale serve` shows a local port to the tailnet, still under the policy. The service can stay on 127.0.0.1.
- `tailscale funnel` shows it to the whole internet. Never as a shortcut. It needs its own yes, with the word "public" in the question.
- The same port cannot do both. The last command wins, so `serve status` before and after.
- Undo: `tailscale serve reset` clears everything, not one entry. Note the old state first.

## Subnet routes

Needs forwarding in the kernel, the route offered by the router, the route approved, a policy rule, and on Linux clients `tailscale set --accept-routes`. Accepting routes can change how a client reaches its own local network. Test it on one client.

# Credits

Ideas were taken from these sources and written again in our own words, after checking them against the official documentation. No text or code was copied (8-word copy check on 2026-12-16).

| Source | Commit | Licence | What we took |
|---|---|---|---|
| [Enzojol/claude-homelab-skills](https://github.com/Enzojol/claude-homelab-skills) | 1d32a01e626f69cd0d802399be11a8dbc6694384 | MIT | order of checks on a host, container traps |
| [wauputr4/agent-proxmox](https://github.com/wauputr4/agent-proxmox) | b39950e792b34ca15157df893b5deffc11dcafc5 | MIT | read first, small set of API calls |
| [tomekness/agent-ssh-access](https://github.com/tomekness/agent-ssh-access) | c86bf337db650ccfd26fb905db85672d3e37ab13 | MIT | choose the narrowest access |
| [joogy06/agent-foundry](https://github.com/joogy06/agent-foundry) | b825407ff39eeb42881f063300e356f8612d6d42 | MIT | memory and pressure checks |
| [xobotyi/cc-foundry](https://github.com/xobotyi/cc-foundry) | fc5db634e383ba97320ac6ee56a98b54adf703be | MIT | facts to check about containers |
| [3shn/skill-proxmox](https://github.com/3shn/skill-proxmox) | 17187d05c68e52f90ba76a9fa30f23208d6715b1 | MIT | a read-only look before anything else |
| [paltaio/pve-agent](https://github.com/paltaio/pve-agent) | c67f7871e90b1e6e401f2416afc327fdec4995f5 | Apache-2.0 | which API reads need which right |
| [tailscale/tailscale-skill](https://github.com/tailscale/tailscale-skill) | 4f05d353efc56962546aa26ccc59bb08ca699ad1 | BSD-3-Clause | separate name, route, policy and service |

Facts: Proxmox VE documentation and source (9.x), Tailscale documentation, Debian, OpenSSH and Linux kernel documentation, read on 2026-12-16.

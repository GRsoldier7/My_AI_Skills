# Notification mail: where to turn it down

Read from the makers' own pages in December 2026. Menus move: when a name is not there, search the maker's help page, do not guess. You propose the setting. The owner, or the bot that runs that service, changes it.

| Service | Where | What to choose | Leave on |
| --- | --- | --- | --- |
| GitHub, job results | `github.com/settings/notifications`, System, Actions | Only notify for failed workflows | Dependabot and secret alerts |
| GitHub, repositories | In the repository: Watch, Custom, or stop watching | Participating and @mentions, plus the events that matter. You automatically watch what you create | |
| GitHub, security alerts | Same settings page | "Email weekly digest" covers up to 10 repositories | |
| Vercel, account | Settings, Account, My Notifications | Per type: web, email or push. Success mails off, failures on | Usage limits and failed payment cannot be switched off completely |
| Vercel, comments on pull requests | Project, Settings, Git, Connected Git Repository | Switch comments off. Each one makes a GitHub mail too | |
| Vercel, page comments | Toolbar menu, Preferences, Notifications | Replies and Mentions, or Never | |
| n8n | Node settings: Retry On Fail. Workflow settings: Error workflow | Retry in the node, one error workflow for all. It must start with the Error Trigger and be published. It does not run on a manual test | Failures of jobs that touch money or customers |
| Activepieces | Project Settings, Alert Emails | Mails the first failure of each flow per day, the rest in one daily mail. That is already quiet: many mails mean many broken flows | |
| Uptime Kuma | In the monitor | Retries before "down", and how often it repeats while down | The first "down" mail |
| UptimeRobot | Edit the monitor | Wait some minutes before the alert (paid plans only) | Certificate and domain expiry |
| Stripe | Personal details, Communication preferences | Per person. Successful payments off | Disputes, failed webhooks, risk warnings |
| Cloudflare | Observability, Alerts (older name: Notifications) | Alerts are opt-in: remove what nobody uses | Certificate alerts |
| Proxmox VE | Datacenter, Notifications | A matcher on severity: warning and error to mail, info elsewhere. A matcher without rules matches everything | Failed backup |
| Google Calendar | Settings for my calendars, the calendar, Other notifications | None, per kind of event | |
| Slack | Preferences, Notifications | Mails for mentions and direct messages: bundled, every 15 minutes or once an hour | |
| LinkedIn | Settings & Privacy, Notifications | Per category | Sign-in and security |

## GitHub mail that must stay: sort by header, not by subject

- `List-Id` holds the repository and its owner.
- The second `Cc` address names the reason: `mention@`, `review_requested@`, `assign@`, `security_alert@`, `ci_activity@`, `subscribed@` and others, all at `noreply.github.com`.
- `X-GitHub-Severity` is on Dependabot mail: low, moderate, high, critical.

Good split: `mention`, `assign`, `review_requested` and `security_alert` stay in the inbox, `ci_activity` and `subscribed` go to a label.

## One event, three mails

One failed build can arrive from GitHub, from the host and from the workflow tool. Pick the one that says most, and switch off the others at their source. Before that, check that the one you keep also arrives when its own system is down: a server cannot mail that it is off.

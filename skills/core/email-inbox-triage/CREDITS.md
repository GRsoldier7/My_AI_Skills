# Credits

Adapted from `skills/email/email-inbox-triage` (version 0.2.0) in [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) at commit `1eb1c8f2a3cec6c36792f89a80dffb2ffc00492e`. MIT License, Copyright (c) 2025 Nous Research. Full text in `LICENSE`.

## What we changed

- Drafts only. Sending, deleting, rules and unsubscribing each need a yes for that exact action.
- Style matching from sent mail is off until the owner turns it on.
- No mail text is stored anywhere.
- Added: suspicious mail, instructions inside mail, hand-over to other bots, rule proposals with a trial time, and a fixed "Not covered" line.

# Credits

Adapted from `skills/email/email-inbox-triage` (version 0.2.0) in [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) at commit `1eb1c8f2a3cec6c36792f89a80dffb2ffc00492e`. MIT License, Copyright (c) 2025 Nous Research. Full text in `LICENSE`.

## What we changed

- Drafts only. Sending, deleting, rules and unsubscribing each need a yes for that exact action.
- Style matching from sent mail is off until the owner turns it on.
- No mail text is stored anywhere.
- Added: suspicious mail, instructions inside mail, hand-over to other bots, rule proposals with a trial time, and a fixed "Not covered" line.

## Version 2 (December 2026)

Ideas in our own words from these MIT sources:

| Source | Commit | Idea |
| --- | --- | --- |
| [eugenelim/inkwell](https://github.com/eugenelim/inkwell), `mail-follow-up` | `2d10e3277368b38c2bef10a35bce79e1357f46c9` | When a reminder is due and when not |
| [incredible-one/business-agent-skills](https://github.com/incredible-one/business-agent-skills), `follow-up-tracker` | `eca4fe23ed26e36a10e94df6dd28a37cb6af4c5c` | Stop after a fixed number of reminders |
| [readdle/spark-cli-skills](https://github.com/readdle/spark-cli-skills) | `674efbd62158f8544209a00c01a43d7b78cdfb8c` | A known brand in the name with an unrelated domain |

For the outline of the owner's style we also read a writing-style skill in `asgeirtj/system_prompts_leaks`. The rights to its text are unclear, so we took ideas only (sort samples by reader, a blind test, no personal data in the profile) and no words.

The test "must a person act now, and can it not wait" for a ping follows the idea of the paging test in Google's Site Reliability Engineering book.

Changed: a report of half a page, reminder rules, one mail for one matter, ping or digest, more kinds of suspicious mail, and an outline for the owner's style that stays off until the owner turns it on. Labels, filters and newsletters moved to `mailbox-cleanup`.

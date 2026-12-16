# Credits

Adapted from `skills/qa-testing` in [rampstackco/claude-skills](https://github.com/rampstackco/claude-skills) at commit `9d281db6e7a5c4a0084ba89c91633a07f5f7e42b`. MIT License, Copyright (c) 2026 RampStack Co. Full text in `LICENSE`.

## What we changed

- Console snippets to paste by hand became one script for what the server sends and one for what a visitor sees.
- Added: a saved "before" and a comparison, preview mode, loading the share image, filler text, test links, jump links, sideways scroll, contrast for the whole page.
- robots.txt is read rule by rule for each checked page, for everyone and for Google.
- A refused link is "unknown", not broken. Title and description lengths are warnings, not failures.
- Left out: the `noopener` check (current browsers do this on their own) and fixed time promises.

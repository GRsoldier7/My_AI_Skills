# Credits

- **Scripts and most reference text:** `skills/productivity/pdf` from [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) at commit `1eb1c8f2a3cec6c36792f89a80dffb2ffc00492e`. MIT License, Copyright (c) 2026 Nous Research. Full text in `LICENSE`.
- **Form and page check guidance (reworded):** `skills/pdf` from [anthropics/skills](https://github.com/anthropics/skills) at commit `c82f95bc9d46711013adb11f692bcd915f559ce0`. Apache License 2.0. Full text in `LICENSE-APACHE-2.0.txt`. No scripts were taken.

## What we changed

- Scripts never replace an input or an existing file unless `--overwrite` is given.
- Passwords come from a file or the environment, never from the command line.
- Signed files, owner limits and Adobe XFA forms stop the script with a clear message.
- A wrong field name or option writes nothing. Flattening shows the new dropdown choice (the original showed the old one).
- Text in a created PDF is always plain text, so `&` and `<` print as typed. Long table cells wrap. Pages show "Page 1 of 3".
- Stamps land in the right place on turned pages.
- Title, author and the password lock of the input stay on the result (the original dropped them without a word).
- Attached files, bookmarks, form fields and answers survive every whole-file change (the original dropped them). Splitting names the attached files it leaves out.
- Form answers wrap, shrink or stop instead of being cut off, and other alphabets print as typed (the original printed question marks). Character limits are respected.
- New forms have no hidden limit of 100 characters, and can have boxes for several lines.
- A choice field accepts `Yes` and `/Yes`. Errors are one plain line.
- Letter is the default page size.
- Left out: the AGPL text recognition script, the natural-language PDF editor, and automatic package installs.

## Dec 31, 2026

- `requirements.txt` asks for pypdf 7.2.0 (was 6.21.4). Reason: GitHub advisory GHSA-vxwm-8m4v-3m2w, published Dec 22, 2026: a crafted PDF can make older pypdf use a great deal of memory. The original made the same step at commit a9942c1.
- Blank pages that share one empty content entry no longer stop a stamp with an error (the watermark uses the same helper; the test covers the stamp).
- Added: `tests/test_shared_content.py`, after the original's new tests for pages that share content.

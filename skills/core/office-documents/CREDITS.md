# Credits

- **Scripts and most reference text:** `skills/productivity/microsoft-office` from [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) at commit `1eb1c8f2a3cec6c36792f89a80dffb2ffc00492e`. MIT License, Copyright (c) 2026 Nous Research. Full text in `LICENSE`.
- **Spreadsheet and slide quality guidance (reworded):** `skills/xlsx`, `skills/docx` and `skills/pptx` from [anthropics/skills](https://github.com/anthropics/skills) at commit `c82f95bc9d46711013adb11f692bcd915f559ce0`. Apache License 2.0. Full text in `LICENSE-APACHE-2.0.txt`. No scripts were taken.

## What we changed

- Scripts never replace an existing file unless `--overwrite` is given, and keep the first version as `.bak` when input and output are the same file.
- Replace works when the new text contains the old text (the original never finished), covers link text, and reports when nothing was found.
- Word reading, replacing and template fill reach content controls, tracked insertions, text boxes and notes (the original skipped them without a word). Old text that stays in a chart, a link or deleted text is reported.
- Tracked moves, format changes, paragraph marks and table rows are resolved. What cannot be resolved is reported.
- PowerPoint replace keeps links, fonts and line breaks of the words around it.
- Adding a row to an Excel table never writes over the row below. Links and array formulas move with their cells.
- CSV import keeps leading zeros and long codes as text and never turns text into a formula.
- Excel saves stop when a chart, picture, shape, pivot table, macro or other unsupported part would be lost.
- Inserting and deleting rows or columns also moves rule formulas, sheet-local names, print areas and table columns, and stops when it would break a table or a rule.
- Renaming a sheet updates what points to it. Copying a sheet keeps its rules and print settings.
- Template fills with `--strict` write nothing when a value is missing.
- Comments need an author name.
- Added: `office_check.py`, `_safe.py`, tests.
- Left out: page drawing and recalculation (both need LibreOffice), automatic package installs.

## Dec 31, 2026

- `requirements.txt` asks for pypdf 7.2.0 (was 6.21.4). Reason: GitHub advisory GHSA-vxwm-8m4v-3m2w, published Dec 22, 2026: a crafted PDF can make older pypdf use a great deal of memory. The original made the same step at commit a9942c1. No script changed.

# Cited report: Markdown to Word

Use this when a finished Markdown report has numbered sources and the reader wants a Word file.

```bash
"$PY" scripts/report_export.py report.md --out-dir out/ --formats md,docx
```

- In the text, cite as `[1]`. List each source once under a `Sources` heading, as `[1] https://example.com/page - Title`: address first. Footnotes like `[^1]: https://example.com/page - Title` work too.
- Citations become small raised links to the matching source. Links stay clickable. Tables stay tables.
- Pictures: `![chart](charts/plot.png)`, PNG, JPEG, GIF or BMP, inside the report's own folder. No web pictures and no `../` paths.
- `--plan` lists what would be written. `--preflight` checks what this computer can write. PDF needs LibreOffice, which is not installed here.
- If the output folder exists, the script makes a new one beside it. Use the `out_dir` it prints.
- A citation with no source stops the export (exit code 2). Fix the report. Do not delete the citation to make it pass.
- The script proves that the links survived. It does not prove that the source says what the report claims. Check that before you export.

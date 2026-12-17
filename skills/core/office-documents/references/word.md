# Word (.docx)

Every command prints JSON. Anything that writes needs a new output path: `-o` for the edit, comment and tracked-change scripts, the second path for `docx_create.py` and `docx_template.py`.

| Task | Command |
| --- | --- |
| Create from a JSON plan | `docx_create.py plan.json out.docx` |
| All text, with tables, headers, footers, and `other` (content controls, text boxes, notes) | `docx_read.py f.docx --text` |
| Headings and table sizes | `docx_read.py f.docx --structure` |
| Styles in use | `docx_read.py f.docx --styles` |
| Save the pictures | `docx_read.py f.docx --images outdir/` |
| Any tracked changes or comments? | `docx_read.py f.docx --revisions` |
| Replace text, keep formatting | `docx_edit.py replace f.docx --find A --replace B -o out.docx` |
| Set a table cell | `docx_edit.py set-cell f.docx --table 0 --row 1 --col 2 --text X -o out.docx` |
| Insert a paragraph before N | `docx_edit.py insert f.docx --index N --text X --style Normal -o out.docx` |
| Delete paragraph N | `docx_edit.py delete f.docx --index N -o out.docx` |
| Apply a style to paragraph N | `docx_edit.py style f.docx --index N --style "Heading 1" -o out.docx` |
| Join text that Word split up | `docx_edit.py normalize f.docx -o out.docx` |
| Table of contents before N | `docx_edit.py toc f.docx --index N -o out.docx` |
| "Page X of Y" in the footer | `docx_edit.py page-numbers f.docx -o out.docx` |
| Fill `{{tokens}}` | `docx_template.py tpl.docx values.json out.docx --strict` |
| List, accept, reject changes | `docx_revisions.py list f.docx`, `accept-all`, `reject-all`, `accept --id 3` |
| List, add, delete comments | `docx_comments.py list f.docx`, `add --target "phrase" --text "note" --author "Contracts bot"`, `delete --id 0` |
| Health check | `docx_validate.py f.docx` |

## Plan for a new document

The full format is at the top of `scripts/docx_create.py`. US Letter is 216 x 279 mm; A4 is 210 x 297 mm. Set it on purpose: US clients expect Letter.

```json
{
  "page": {"width_mm": 216, "height_mm": 279,
           "margins_mm": {"top": 25, "bottom": 25, "left": 25, "right": 25}},
  "header": "Example Client: website proposal",
  "footer_page_numbers": true,
  "blocks": [
    {"type": "heading", "text": "Proposal", "level": 1},
    {"type": "paragraph", "text": "One clear opening paragraph."},
    {"type": "table", "header": ["Phase", "Price"], "rows": [["Build", "$4,000"]], "style": "Table Grid"},
    {"type": "bullet_list", "items": ["First", "Second"]}
  ]
}
```

## Good documents

- Use real heading styles in order (1, then 2, then 3). The table of contents and screen readers depend on them.
- Lists come from list styles. Never type a bullet character.
- One body font, one heading font. Body 10.5 to 12 pt.
- Put the answer, the price or the request on page one.
- A table needs a header row and short cells. Put long text under the table.

## Watch out

- Word splits a sentence into pieces. `replace` joins them, and the new text takes the format of the first piece. It reaches tables, content controls, text boxes, tracked insertions, headers, footers and notes. `--body-only` leaves headers, footers and notes alone.
- Deleting the last paragraph of a section would remove its page settings, so `delete` stops there (exit code 3) and writes nothing. Empty its text with `replace` if you must.
- `{{tokens}}` can contain spaces and accents, such as `{{client name}}`.
- `set-cell` writes plain text. It drops bold or color inside that cell.
- Table of contents and page numbers are fields. Word fills them when someone opens the file and updates fields.
- Separate numbered lists can continue counting (4, 5, 6). Check this by eye, or type the numbers as plain text.
- A style must exist in the file. Add your own under `styles` in the plan.
- `docx_validate.py` checks the package, pictures and styles. It is not a full check of the format.

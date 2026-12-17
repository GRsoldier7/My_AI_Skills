# Reference-aware restructuring (xlsx_restructure.py)

`scripts/xlsx_restructure.py` performs one row/column insert or delete
and rewrites everything that references the moved cells. This document
gives the exact rewrite rules and honest limits.

## What gets rewritten

| Artifact | Scope | Behavior |
|---|---|---|
| Formula references | ALL sheets | A1 refs into the edited sheet are shifted; refs into a fully deleted region become `#REF!` |
| Merged-cell ranges | edited sheet | shifted; expanded when they span the insertion point; dropped (reported `to: null`) when fully deleted |
| Autofilter ref | edited sheet | shifted/expanded like a range |
| Freeze panes | edited sheet | anchor cell shifted (never below row/col of the pane's own minimum) |
| Data validations | edited sheet | each range in the sqref shifted; deleted ranges removed |
| Conditional formats | edited sheet | applied range (sqref) and the formulas inside each rule shifted |
| Native tables | edited sheet | table `ref` shifted/expanded; column list rebuilt when a column is added or removed; table filter follows |
| Defined names | workbook scope and sheet-local | refs into the edited sheet rewritten |
| Print area, print titles | edited sheet | shifted |
| Row heights / column widths | edited sheet | dimension keys re-indexed |

## Reference grammar handled

- Relative and absolute coordinates in any mix: `B2`, `$B2`, `B$2`,
  `$B$2` — the `$` flags are preserved through the shift.
- Ranges `B2:D9`, including partial-absolute endpoints.
- Cross-sheet refs: `Data!B2`, `'My Sheet'!$A$1:$C$9` (quoted names may
  contain doubled quotes `''`). Only refs whose sheet qualifier matches
  the edited sheet are touched; unqualified refs are interpreted
  relative to the formula's own sheet.
- String literals inside formulas (`"See B2"`) are never rewritten.
- Function names that look like cells (`LOG10(...)`) are not touched
  (a reference is never followed by `(`).
- Whole-row/column refs (`B:B`, `2:2`) are shifted for operations on
  their own axis and pass through unchanged for the other axis. A span
  grows when an insertion lands inside it and becomes `#REF!` when a
  deletion removes it completely.

## Shift semantics

Insert of N at index i: every coordinate >= i moves +N; range endpoints
move independently, so a range spanning i grows by N.

Delete of N at index i: coordinates before i are unchanged; coordinates
past the deleted block move -N; a single cell inside the block becomes
`#REF!`; a RANGE partially covering the block is clamped (Excel does the
same); a range entirely inside the block becomes `#REF!` (formulas) or
is removed (merges/validations).

## What it CANNOT shift (honest limits)

- **Chart anchors and plotted ranges** — openpyxl chart objects are not
  reliably round-tripped; anchors stay where they were. Re-create
  charts after restructuring if their data moved.
- **Images / drawings** — same reason.
- **Text that only becomes an address later** — `INDIRECT("B2")` keeps
  its text. Formulas with it are listed. Check each one by hand.
- **References to another workbook** (`[Book2.xlsx]Data!B2`) and across a
  run of sheets (`Jan:Mar!B2`) are left alone and listed.
- **Names in R1C1 style** pass through untouched.
- **Structured table references** in formulas (`Table1[Sales]`) don't
  need shifting (they follow the table), and are left alone.

## When it stops and writes nothing (exit code 3)

- The edit would delete a table's heading row or total row, all its data
  rows, or a column that a formula names as `Table1[Column]`.
- A conditional format or a validation rule would turn into `#REF!`.
- A range has an unusual shape that cannot be shifted safely, such as
  `B2:Data!C3`.
- Saving would lose a chart, picture, pivot table, macro or another item
  that openpyxl cannot keep.

An index or count below 1 is wrong input. Nothing is written.

Every run prints a JSON report listing exactly which formulas, merges,
tables, names, and ranges were changed, plus a `not_shifted` list of what
was left alone. Read it after every structural edit.

## One op per invocation

The CLI takes exactly one of `--insert-rows/--delete-rows/
--insert-cols/--delete-cols` (as `IDX[:N]`; columns accept letters).
For multiple operations run it repeatedly — ordering compound shifts in
one pass is where spreadsheet tools historically corrupt references.

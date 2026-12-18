# Excel (.xlsx) and CSV

| Task | Command |
| --- | --- |
| Create from a JSON plan | `xlsx_create.py plan.json out.xlsx` |
| Sheets, sizes, charts, tables | `xlsx_read.py f.xlsx --sheets` |
| Data as JSON or CSV | `xlsx_read.py f.xlsx --json --sheet S`, `--csv --out d.csv` |
| Formulas with saved results | `xlsx_read.py f.xlsx --formulas` |
| Notes, named ranges | `xlsx_read.py f.xlsx --notes`, `--names` |
| Set a cell or formula | `xlsx_edit.py f.xlsx --sheet S --set "B2=42" --set "C1==SUM(A:A)" --recalc --out new.xlsx` |
| Add a row | `--append '[1,"x",true]'` |
| Excel tables | `--add-table Sales:A1:C9`, `--table-append 'Sales=["West",5]'`, `--list-tables` |
| Named range | `--define-name 'Rates=Data!$B$2:$B$9'` (single quotes, or the shell eats `$B`) |
| Link, note | `--hyperlink "A1=https://example.com|Docs"`, `--note "B2=Check this|Sales bot"` |
| Copy or rename a sheet | `--copy-sheet Src:New`, `--rename-sheet Old:New` |
| Insert or delete rows, columns | `xlsx_restructure.py f.xlsx --sheet S --insert-rows 3:2 --out new.xlsx` |
| CSV to workbook | `csv_to_xlsx.py in.csv out.xlsx` (`--no-infer` keeps everything as text) |
| Workbook to CSV | `xlsx_to_csv.py f.xlsx out.csv --sheet S` |

The plan format is at the top of `scripts/xlsx_create.py`.

## Good workbooks

- **Formulas, not pasted results.** A total is `=SUM(B2:B9)`. It must change when an input changes.
- **Each assumption in its own labeled cell.** Write `=B5*(1+$B$2)`, never `=B5*1.05`. Note the source beside it.
- **Same formula across a row.** One different cell in the middle is the most common silent mistake.
- **Guard division** where the bottom can be zero: `=IF(B4=0,"",B5/B4)`.
- **Follow the request literally.** Exact tab names, headers and formulas when the user gave them.
- **In an existing file, copy its habits.** Find the input cells (often colored) and write only there.
- Usual finance colors when nothing else is set: blue text for typed inputs, black for formulas, green for links to another sheet, yellow fill for cells to fill in.
- Store 15% as `0.15` with format `0.0%`. Put the unit in the header: `Price ($)`.
- Freeze the header row, set column widths, and turn on filters for any list over about 20 rows.
- A workbook someone must fill in needs a short legend and one example row.

## Formulas that work everywhere

Use `SUMIFS`, `COUNTIFS`, `INDEX` with `MATCH`, `IFERROR`, `SUMPRODUCT`. Avoid `XLOOKUP`, `FILTER`, `SORT`, `UNIQUE`, `LET` in files made here: written by this library they can show `#NAME?` or only one cell. Sort and filter the data before you write it. A sheet name with a space needs quotes: `='Price List'!B5`.

## Watch out

- The library never calculates. A new formula has no saved result until Excel opens the file. Add `"full_calc_on_load": true` to the plan or `--recalc` to an edit. `office_check.py` lists these formulas: that is a note, not an error, when you just made the file. Say it to the user if they will preview it on a phone.
- A formula that works is not a formula that is right. Check two or three by hand.
- Codes with leading zeros (ZIP codes, part numbers) and long card-like numbers stay text on import. Keep it that way.
- European CSV files use `;` and decimal commas. Pass `--delimiter ';'`. Values like `12,5` stay text.
- Some things are lost when this library saves: charts, pictures, shapes, connectors, SmartArt, pivots, macros, sparklines, newer conditional formats and dropdowns, data connections, the data model, embedded files, rich data and spill formulas. The scripts stop first (exit code 3) and name what they found.
- Read `warnings` in the output of every edit.
- `--rename-sheet` updates the formulas, names and rules that point to the sheet. It cannot see an address inside `INDIRECT` text: it warns you.
- **Table headings:** `--set` on a heading renames the table column too. It stops when a formula uses the old name. Change that formula first.
- A `$` in a formula or name needs single quotes around the whole text: `--set 'D2==B2*$F$1'` (two equals signs: the cell, then a formula). A reference that lost its letters often stops the script, not always: read the formula back.
- `--copy-sheet` keeps formats, validations, filter, freeze, protection, print areas, headers, footers and page breaks. Tables and sheet-local names are not copied, and a formula that names the first sheet keeps reading it: it warns you.
- Sheet names: 31 characters at most, none of `[ ] : * ? / \`.

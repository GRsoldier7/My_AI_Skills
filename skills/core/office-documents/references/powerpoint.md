# PowerPoint (.pptx)

Slide numbers in the commands start at 0.

| Task | Command |
| --- | --- |
| Create from a JSON plan | `pptx_create.py plan.json out.pptx` |
| Text, tables, charts, notes, layouts | `pptx_read.py deck.pptx --outline` |
| Save the pictures | `pptx_read.py deck.pptx --images DIR` |
| Replace text | `pptx_edit.py deck.pptx --replace-text OLD NEW --output new.pptx` |
| New chart data | `--chart-data spec.json` |
| Swap a picture | `--swap-image N NAME new.png` |
| Copy, remove, move a slide | `--duplicate-slide N`, `--remove-slide N`, `--move-slide FROM TO` |
| Background, link | `--set-background N RRGGBB`, `--hyperlink N TEXT URL` |
| Slide number, footer | `--enable-slide-number N`, `--set-footer N TEXT` |
| Speaker notes | `--set-notes N TEXT`, `--append-notes N TEXT` |
| Fill a template | `pptx_from_template.py tpl.pptx out.pptx --values v.json --strict` |

Every `pptx_edit.py` command needs `--output`. The plan format is at the top of `scripts/pptx_create.py`.

Chart data: `{"slide": 0, "chart": 0, "categories": ["Q1","Q2"], "series": {"North": [1,2]}}` replaces all. To change one part use `"ops"`: `update_series`, `add_series`, `remove_series`, `rename_category`, `set_title`.

## Story

- One message per slide. The title says the message, as a short sentence, without a full stop.
- Start with the main point. End with the decision or next step you want.
- A spoken deck: about 1.5 to 2 minutes a slide, few words. A deck sent by email must explain itself.

## Look

- Use the company template when there is one. If not, pick one main color that fits the topic, one or two quiet ones and one accent.
- Titles 28 to 40 pt, body 14 to 18 pt, captions 10 to 12 pt. Do not shrink text to make it fit. Cut words or split the slide.
- Margins of at least 0.5 inch. Gaps of 0.3 or 0.5 inch, the same on every slide.
- Titles sit in the same place on every content slide. Body text is left-aligned.
- Give a slide a chart, picture, table or big number when it helps the message. Vary the layout.
- Strong contrast for text and icons. No thin line under titles and no colored stripes as decoration.
- Use fonts that everyone has: Arial, Calibri, Cambria, Times New Roman.

## Watch out

- A template may show four people when you have three. Remove the fourth block completely: picture, name and text.
- Layout numbers differ per template. Run `--outline` and read `layouts_available` first.
- `{{tokens}}` can contain spaces and accents. A token inside a chart is reported, not filled: use `--chart-data`.
- `--duplicate-slide` keeps the background, transition and animation.
- Slides with charts cannot be copied. Make a new slide with a new chart.
- Slides cannot be copied from one deck to another.
- `office_check.py` finds boxes past the edge, boxes over each other and text that is probably too long. It estimates. Ask the user to flip through the deck once.

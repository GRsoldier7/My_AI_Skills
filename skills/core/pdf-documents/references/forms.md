# Forms

## Fill a form that has fields

1. `pdf_read.py form.pdf --fields` lists each name, type, options, `required` and `read_only`.
2. Draw the pages and match each field name to the printed label. Names such as `Text12` say nothing on their own.
3. Write the values as UTF-8 JSON: `{"surname": "Example", "agree": true, "color": "/red", "size": "large"}`.
   - Checkbox: `true` or `false`. Radio: the option name with its slash. Dropdown: the option text.
4. Leave out what you do not know. List those fields for the user. Never guess a tax number, a date of birth, a bank number or a legal statement.
5. Run `pdf_fill_form.py`. A wrong name or option stops it, and nothing is written.
   - A dropdown with codes takes the code or the label. It stores the code and shows the label.
   - Accents, Polish, Greek and Cyrillic work. Hebrew, Arabic and other scripts written from right to left stop the script with exit code 3: fill those in Acrobat or Word. A letter without a shape, or more characters than the form allows, stops the script.
6. Long answers wrap in a box for several lines. `smaller_letters` lists answers that needed smaller print. `maybe_too_long` lists answers that do not fit: part of the text is hidden on the page, so shorten them. With `--flatten`, such an answer stops the script with exit code 3.
7. Draw the pages and check every value in its place.

`--flatten` draws the values into the page and removes the fields. Use it only for a final copy, and keep the version that can still be filled.

Exit code 6 means an Adobe XFA form. Most viewers would show the old values after a fill. Ask the sender for a plain PDF. `--drop-xfa` removes that layer, so ask the user first.

## Forms without fields

Some forms are only lines on a page.

1. Draw the page: `pdf_page_image.py form.pdf --pages 1 --dpi 144 --out-dir DIR`.
2. Find where each answer goes on the picture, in pixels from the top left.
3. Turn pixels into page points. At 144 dpi: `x = pixel_x / 2` and `y = page_height - pixel_y / 2`. The page height is in `--meta` (letter is 792). For a turned page use `shown_height`. In general, multiply pixels by `72 / dpi`.
4. Place one answer: `pdf_stamp.py form.pdf --pages 1 --text "Example" --x 162 --y 598 --font-size 10 -o step1.pdf`. `y` is the line the letters stand on, so put it 2 to 3 points above the printed line.
5. Draw the page and check the place before you do the rest. Give each step a new file name.

## Build a form

One JSON file drives both scripts. Boxes are `[left, bottom, right, top]` in points, measured from the bottom left of the page.

```json
{"title": "Example intake form", "page_size": "letter", "fields": [
  {"name": "surname", "type": "text", "page": 1, "label": "Surname",
   "label_box": [72, 700, 150, 714], "entry_box": [160, 696, 400, 716], "tooltip": "Family name"},
  {"name": "agree", "type": "checkbox", "label": "I agree",
   "label_box": [72, 660, 150, 674], "entry_box": [160, 658, 176, 674]},
  {"name": "color", "type": "radio", "label": "Color", "options": ["red", "blue"], "value": "blue",
   "label_box": [72, 620, 150, 634], "entry_box": [160, 616, 400, 636]},
  {"name": "size", "type": "dropdown", "label": "Size", "options": ["small", "large"], "value": "small",
   "label_box": [72, 580, 150, 594], "entry_box": [160, 576, 300, 596]}]}
```

1. `pdf_form_layout.py spec.json` reports boxes that overlap, leave the page or are too small. Fix all of them.
2. `pdf_form_layout.py spec.json --render-overlay boxes.png` draws the boxes. Look at it.
3. `pdf_make_form.py spec.json -o form.pdf`, then `--fields`, then draw the page.

Text boxes need at least 12 points of height. Add `"multiline": true` for long answers, and `"max_length": 40` only when the answer really has a limit. A radio group needs two or more options. Do not collect health, bank or identity numbers in a form unless the user asked for that field.

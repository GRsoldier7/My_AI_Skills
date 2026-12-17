# The plan file for `pdf_create.py`

```json
{
  "title": "Example proposal",
  "author": "Example Company",
  "page_size": "letter",
  "header": "Example Company proposal",
  "accent": "#1F4E79",
  "elements": [
    {"type": "heading", "level": 1, "text": "Website rebuild"},
    {"type": "paragraph", "runs": [
      {"text": "Price: ", "bold": true},
      {"text": "$4,000. See the "},
      {"text": "example page", "link": "https://example.com"}]},
    {"type": "bullets", "items": ["First point", "Second point"]},
    {"type": "numbered", "items": ["Agree the plan", "Build"]},
    {"type": "table", "rows": [["Phase", "What happens", "Price"], ["Plan", "Agree the pages", "$1,000"]],
     "widths": [1, 3, 1], "align": ["left", "left", "right"]},
    {"type": "image", "path": "chart.png", "caption": "Visits per month"},
    {"type": "spacer", "height": 12},
    {"type": "pagebreak"}
  ]
}
```

- `page_size` is `letter` (default) or `A4`. `"landscape": true` turns the page.
- Text is plain. Tags such as `<b>` print as typed. Use `runs` for bold, italic and links.
- Links must start with `http://`, `https://` or `mailto:`. Pictures must be files on this computer.
- The first table row is the header. It repeats on each page. Long cells wrap.
- A letter that the fonts cannot draw stops the script and names the letter.

## A page that reads well

- One idea per heading. Put the answer or the price near the top of page 1.
- Right-align number columns. Give the widest column to the longest text.
- Use one accent color. Keep body text at the default size.
- Keep a table under about six columns, or turn the page.

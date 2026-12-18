# Scanned pages

A scanned page is a photo of text. `pdf_read.py --text` returns nothing for it and lists it in `pages_without_text`.

1. Draw only those pages: `pdf_page_image.py scan.pdf --pages 2,5 --dpi 200 --out-dir DIR`.
2. Open each picture with your image reading tool and type out what it shows.
3. Small print: draw that page again at 300 dpi.
4. Mark what you cannot read as `[unreadable]`. Never fill it in from context.
5. Read every number, date, name and amount a second time from the picture. 1 and 7, 3 and 8, 5 and 6 are easy to mix up. Add up a column and compare it with the printed total.
6. In the result, say which pages were read from a picture. A reader then knows where a slip is more likely.

More than about 20 scanned pages: tell the user how many there are and ask which ones matter. No text recognition program is installed, and adding one needs the user's yes. Do not send the scan to an online service.

The pictures can hold private data. Delete them when the job is done.

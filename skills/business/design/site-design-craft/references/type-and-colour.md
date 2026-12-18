# Type and colour

## Type

**Choose.** One family often does it all; two is plenty. Pick the text face for long reading at 16 to 18 px on a cheap phone. Pick the display face for its shape at 60 px, in the words of the real headline, not from a sample sheet. Check that it has the letters, accents, figures and currency signs you need, and that the licence allows web use.

Do not take the first face that comes to mind. Faces that appear on every generated site (Inter, Roboto, Poppins, Space Grotesk, Playfair Display, Instrument Serif, Fraunces) need a reason. An existing brand face is a reason.

**Steps.** People see levels when sizes clearly differ. A start for a marketing page:

| Role | Desktop | Phone | Line height |
| --- | --- | --- | --- |
| First head | 60 to 96 | 36 to 48 | 1.0 to 1.1 |
| Section head | 40 to 56 | 28 to 34 | 1.1 |
| Item title | 22 to 28 | 20 to 24 | 1.25 |
| Text | 17 to 20 | 16 to 18 | 1.5 to 1.65 |
| Small | 14 to 15 | 14 to 15 | 1.45 |

In a tool or dashboard, use smaller, closer steps (28, 20, 16, 14) and let weight and place do more.

**Set it.**

```css
h1, h2, h3 { text-wrap: balance; }
p { max-width: 65ch; text-wrap: pretty; }        /* pretty: ignored where not supported */
.figures { font-variant-numeric: tabular-nums; }  /* prices, tables, counters */
.keep { white-space: nowrap; }                    /* a price, a phone number, a short name */
```

- Tighten large type a little (about -0.02em, never past -0.04em). Give space to small capitals. Leave text alone.
- Light text on dark looks thicker: add a little line height.
- Test with the longest real title, not with a short one.

**Load it.** Host the fonts with the site as `woff2`, only the styles in use. Preload at most the one or two files that the first screen needs. Use `font-display: swap` with a tuned fallback, so that the page does not jump when the font arrives:

```css
@font-face { font-family: "Brand"; src: url("/fonts/brand.woff2") format("woff2"); font-weight: 400 700; font-display: swap; }
@font-face { font-family: "Brand fallback"; src: local("Arial"); size-adjust: 104%; ascent-override: 92%; descent-override: 24%; line-gap-override: 0%; }
body { font-family: "Brand", "Brand fallback", sans-serif; }
```

The percentages are examples: work them out for each font, or let the framework do it (`next/font` does). Check that both versions break the headline at the same words.

## Colour

**Give every colour one job,** and name it by the job, not by its look: `paper`, `ink`, `ink-quiet`, `line`, `action`, `on-action`. Add one or two for the subject's own world. Four to six named values make a palette; the rest are lighter and darker steps of these.

- The action colour appears on actions and at most one other thing. If it is on heads, icons, lines and buttons, it points at nothing.
- Tint the neutrals a little towards the main colour. Pure grey beside a warm colour looks dirty.
- Quiet text on a coloured ground is a step of that ground's hue, not grey.
- A large field of colour is a stronger choice than six small accents.
- Choose by measuring. Lightness decides contrast, so fix it first. In `oklch(lightness chroma hue)` you can change one without the others. If a value is too strong for a normal screen, lower the chroma, not the lightness.
- Status colours (error, warning, done) are separate, and come with a word or an icon.

List every real text and background pair in `tokens.json`, also text on buttons, bands and pictures, and run the checker. For text on a photograph, put the text on a calm part or add a solid ground. A general dark film over the whole picture mostly makes a poor picture.

**Dark mode** is a second design, not an inversion. Off-black ground, off-white text, raised surfaces a step lighter, accents a little less strong. Check its pairs separately. Do not add it because it is possible: ask if the visitors need it.

```css
:root { color-scheme: light dark; --paper: light-dark(#f3f6f1, #101713); --ink: light-dark(#16231d, #e6ece7); }
```

**Surface details** that people feel but do not name: the text selection colour, focus ring, underline offset, form accent (`accent-color`) and scroll bars in the palette. One idea for corners and one for shadows, used everywhere. A corner inside another corner gets a smaller radius.

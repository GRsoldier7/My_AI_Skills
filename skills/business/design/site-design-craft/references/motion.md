# Motion

Add it last. The page must be complete and good without it.

## Should it move?

| What | Motion |
| --- | --- |
| Done many times a day, or by keyboard | None |
| A control answers the hand: hover, press, open | 100 to 200 ms |
| Something enters or leaves: menu, dialog, message | 150 to 300 ms; leaving is faster than entering |
| The one planned moment of the page | Up to about 800 ms, once |
| Runs for ever | Only a live or loading sign, or video that the visitor can stop |

One planned moment beats a small fade on every section. Choose something that explains the subject: the line draws the route, the sheet unfolds, the figure counts through real steps.

## How

- Curves: entering and answering, `cubic-bezier(0.23, 1, 0.32, 1)`; moving across the screen, `cubic-bezier(0.77, 0, 0.175, 1)`. Not `ease-in` for interface parts: it feels late.
- Name the properties: `transition: transform 160ms, opacity 160ms`. Never `all`.
- Move `transform` and `opacity`. Animating width, height, top or margin makes slow phones stutter.
- Start from 0.95 and transparent, not from 0: things do not grow from a dot.
- A menu grows from the button that opened it (`transform-origin`).
- Hover effects only where there is a real pointer: `@media (hover: hover) and (pointer: fine)`.

## Scroll motion that cannot hide the page

Content is visible by default. Motion is added only where the browser can do it and the visitor did not ask for less. No script, and no class that a script must add:

```css
@media (prefers-reduced-motion: no-preference) {
  @supports (animation-timeline: view()) and (animation-range: entry) {
    .rise {
      animation: rise linear both;
      animation-timeline: view();          /* after the animation shorthand, which resets it */
      animation-range: entry 0% entry 60%;
    }
  }
}
@keyframes rise { from { opacity: 0.2; transform: translateY(2rem); } }
```

Use it on one or two things, not on every section, and never on the first screen. Do not load a polyfill for it: browsers without it show the page at rest.

## Open and close without a library

```css
dialog, [popover] {
  opacity: 0; transform: translateY(0.5rem);
  transition: opacity 180ms, transform 180ms, overlay 180ms allow-discrete, display 180ms allow-discrete;
}
dialog[open], [popover]:popover-open { opacity: 1; transform: none; }
@starting-style { dialog[open], [popover]:popover-open { opacity: 0; transform: translateY(0.5rem); } }
```

Use `<dialog>` with `showModal()`, `popover` for menus and hints, and `<details name="group">` for a set where one opens at a time. The browser then handles Escape, focus and the top layer.

## From page to page

```css
@media (prefers-reduced-motion: no-preference) {
  @view-transition { navigation: auto; }
  .site-name { view-transition-name: site-name; }
}
```

Works between normal pages of the same site, without a script. A name must be unique on the page, or the browser skips the transition. In a framework with its own page changes, follow the framework's guide.

## Reduced motion

`prefers-reduced-motion: reduce` means less, not nothing: keep short fades that explain a change; remove travel, zoom, parallax and loops. Test with the setting on.

## What browsers can do

Read from the web platform status service on Dec 16, 2026. "New" means all main browsers have it, but older phones do not: use it as an extra. Check again before you depend on one: `https://api.webstatus.dev/v1/features/<name>`.

| Safe everywhere (over 2.5 years) | New in all browsers: needs a fallback | Not in all browsers: extra only |
| --- | --- | --- |
| container size queries, `subgrid`, `:has()`, nesting, `text-wrap: balance`, `light-dark()`, `:user-invalid`, `linear()`, AVIF | scroll-driven animation (Oct 2026), page-to-page view transitions and anchor positioning (Dec 2026), `field-sizing` (Jun 2026), `text-box` (Aug 2026), `contrast-color()` (Apr 2026), style queries (May 2026), `popover`, `@starting-style`, `<details name>`, invoker commands, `fetchpriority`, relative colours | `text-wrap: pretty`, `interpolate-size`, customisable `<select>`, CSS carousel buttons, `corner-shape`, `if()`, grid lanes (masonry), speculation rules |

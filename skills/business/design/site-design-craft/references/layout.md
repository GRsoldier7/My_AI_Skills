# Layout

Sizes are for a marketing page at 1440 x 900. Tools and dashboards are denser.

## The canvas

One grid for the whole page, so left edges line up from menu to footer. Named lines let a child choose its width without extra wrappers:

```css
.page {
  --gutter: clamp(1.25rem, 4vw, 4rem);
  display: grid;
  grid-template-columns:
    [full-start] minmax(var(--gutter), 1fr)
    [content-start] minmax(0, 82rem) [content-end]
    minmax(var(--gutter), 1fr) [full-end];
}
.page > * { grid-column: content; }
.page > .full { grid-column: full; display: grid; grid-template-columns: subgrid; }
.page > .full > * { grid-column: content; }
```

Only direct children of `.page` see these lines. So put the class on `<header>`, `<main>` and `<footer>` themselves, not on a wrapper around them. With a wrapper, every section inside `<main>` is stuck in the content column and `.full` does nothing.

Use `minmax(0, 1fr)`, not `1fr`, for tracks that hold text, tables or code. A plain `1fr` track will not shrink below its content, and that is the usual cause of sideways scroll.

## Mass earns space

Wide margins frame something large. Around something small they are a hole. When a section looks empty, give it more content, a larger picture or larger type. Do not only cut the padding.

- The widest row of a section uses most of the content width. A narrow text column with an empty right side needs a partner, or it becomes a large statement.
- A head with one paragraph is not a section. It is the start of one.
- Space above a head is clearly larger than the space below it. Space inside a group is clearly smaller than space between groups.
- Vary the space between sections. The same 96 px everywhere gives a page no rhythm.

## Let the content choose the form

| The content | The form | Not |
| --- | --- | --- |
| Prices, specifications, differences | A table with real columns; on phones, one block for each row | Three floating boxes |
| Steps that people really go through | A numbered list in a row or a line down the page | Numbers on things without an order |
| One strong result or promise | A statement over 8 to 10 columns | A box with an icon |
| A person, place or product | A large picture with facts beside it | A row of small round pictures |
| Many similar items | A dense list with facts in columns | A wall of identical cards |
| Choices that must be compared | Equal columns, aligned rows, one marked as the usual pick | A carousel |
| Dates, hours, areas | A schedule, a strip of days, a map or a list of places | A paragraph |
| Questions | `<details>` beside their head | Everything closed when there are only three |
| The next step | What the visitor needs at that moment: hours, price, phone, form | An unasked newsletter field |

**Show the thing at work.** When you sell a tool, a service or a method, one section shows it doing its job with real or clearly marked example content: the finished report page, the plan for one day, the steps with what comes out of each. Describing it in three boxes is not showing it.

**No two neighbours with the same skeleton.** A page of head, line, three boxes repeated reads as a template, however good each section is. After a dense section, a quiet one. Four to nine sections are usual; a thin brief gets fewer, not padding.

Cards are for things that people pick, open or move. If the meaning stays without the box, remove the box.

## The first screen

It answers three questions: what is this, is it for me, what do I do now. Pick the form from the strongest true thing you have:

- **A real picture is strong:** text on 5 columns, picture on 7, about 60% of the screen tall. Or the picture fills the screen with the text on its calm part.
- **The words are strong:** a head over 8 to 12 columns, one line, one action. No picture is needed.
- **The thing itself is strong:** the menu, the price list, the next dates, the search field or the tool is the first screen.

Head of about ten words or fewer, one sentence, one main action and at most one quiet second one. The top of the next section shows, or something else tells people that the page goes on. Do not force `100vh` on phones; if you need it, use `100svh`.

## Phones

Design the phone, do not just stack it.

- Put things in the order of need: the promise, the action, the proof. A tall picture before the first word hides the page.
- Tables become blocks or scroll inside their own frame with a visible cut edge. The page itself never slides sideways.
- Long centred text becomes left-aligned.
- Menu: the shop name and one action stay visible; a real button opens the rest.

Use media queries for the page and container queries for parts that appear in more than one width:

```css
.offer { container-type: inline-size; }
@container (min-width: 34rem) { .offer > .inner { display: grid; grid-template-columns: 2fr 3fr; gap: 2rem; } }
```

Align the inner parts of neighbouring items (title, text, price) with `grid-template-rows: subgrid; grid-row: span 3`.

A whole card can be one link without nesting links: the title holds the link, and `a::after { content: ""; position: absolute; inset: 0 }` covers a `position: relative` card. Other controls in the card get `position: relative; z-index: 1`.

With a fixed or sticky header, set `html { scroll-padding-top: <header height> }` so that jump links do not land under it.

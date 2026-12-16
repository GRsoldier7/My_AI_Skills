# What to look for

Ordered by what it costs the visitor. Names in `code` are fields that `measure.js` returns.

## 1. It is broken

| Fault | How it looks | Confirm | Usual cause and fix |
| --- | --- | --- | --- |
| Page slides sideways | An empty strip on the right, text cut at the edge on a phone | `sideways_scroll` names the widest parts | A fixed width, a grid track that cannot shrink (`minmax(0, 1fr)`), a long word. Do not hide it with `overflow: hidden` on the body: it only cuts the content off |
| Text over text | Menu over logo, head over picture text | `text_over_text` | Negative margins, fixed heights, absolute positions |
| Drawing over text | Part of a word is hidden or hard to read | `picture_edge_over_text`, then look: it goes by the box of the picture, which can be larger than what is drawn | Too wide, or pulled up with a negative margin. Give text and picture their own columns |
| Content never appears | A blank band between two sections | `text_never_shown` | It waits for a scroll script. Make it visible by default and add motion on top |
| Icon or picture squeezed away | A gap or a label without its icon, often on the phone | `squeezed_to_nothing` | A flexible row took its width. Give it `flex: none` |
| Faint text | You squint | `faint_text` (under 4.5:1, or 3:1 for large text) | Grey on a colour. Take a darker or lighter step of that colour. For text over a photo measure by eye at its busiest spot: the script cannot |
| Something covers the page | Cookie box or chat bubble over the action | `fixed_over_page`, and every phone shot | Make it smaller, or let it push the page |

## 2. The point is lost

- **No clear first thing.** Cover the logo and look for two seconds. If three things shout, or nothing does, the order is wrong. Make one bigger and the rest quieter; do not make everything bigger.
- **Label louder than the answer.** In a list of facts, prices or numbers the answer must stand out and its label be quiet. The other way round, the reader has to search for every fact.
- **Rival actions.** Several filled buttons in different colours (`button_fills`). One filled style for the main action, plain or outlined for the rest. Two steps of one choice, such as two plans, may share a style.
- **The action is hard to find on a phone.** Below the first screen with no hint of it, or a label on two lines (`label_on_two_lines`), or too small for a thumb (`under_44px_tall`).
- **Swap test.** Would the first screen still fit if a rival put its name on it? Then it says nothing yet.

## 3. Layout

- **Thin screen.** A head and one line in a sea of empty space (`thin_screens`, `thin_sections`). Empty space frames something large; around something small it is a hole. Give the section a real picture, table or list, set its line as a large statement, or merge it into its neighbour. Cutting padding alone does not repair it.
- **Same skeleton again and again.** Head, line, three boxes; head, line, three boxes (`neighbours_alike`). Change one to the form its content asks for: prices want a table, steps want an order, a place wants a map.
- **Nothing lines up.** Follow the left edges from menu to footer. More than two or three different starts looks careless. **One section that starts beside the edge all others share** (`starts_out_of_line`) is a fault, unless the whole section is plainly a different form, such as a centred quote or a full-width band.
- **Wrong grouping.** Compare two gaps: from a head to its own text, and from that text to the next head. A head closer to the section above than to its own text; a caption that floats between two pictures. Space inside a group must be clearly smaller than space between groups.
- **Squeezed columns at tablet width.** A head broken into four or five lines, table cells of three words a line, a form in two narrow columns. Stack them earlier: the turning point belongs where the content gets tight, not at phone width.
- **Boxes in boxes.** A border or shadow around everything. Take the box away; if the meaning stays, leave it away.

## 4. Type

- **Weak steps.** Section heads near the size of the text or the item titles (`weak_steps`). On desktop a section head under about 36 px often looks unfinished on a marketing page. In a tool or dashboard smaller heads are normal.
- **One head out of step.** Same level, other size (`odd_heads`): the section looks like a part of the one above.
- **Squeezed lines** (`line_height`). Running text wants about 1.4 to 1.7 times its size; under 1.3 the lines touch. Large heads may go down to 1.0.
- **Lines too long or too short.** Over about 80 letters (`lines_too_long`) the eye loses its place; under about 30 it jumps.
- **Too many voices.** More than two families, more than four weights, or a dozen sizes (`faces`, `weights`, `different_sizes`).
- **Emphasis that does not show** (`italics_look_upright`). The style says italic, the letters stand upright: the italic font file is missing or is the wrong one.
- **A head jammed against its label or text** (`head_gaps`). Compare it with the other heads of its level.
- **Bad breaks.** One word alone on the last line of a head; a price or phone number split over two lines.
- **A font that did not load.** Letters differ between two screens, or look like the computer's own font. Compare `faces` with the fonts that were really loaded.

## 5. Colour

- **No job.** The strong colour appears on heads, icons, lines and buttons alike, so it points at nothing. Keep it for actions and one other use.
- **Grey on colour** looks dusty. Mix the quiet text from the background's own colour.
- **Dark mode by inversion:** pure black, glowing text, shadows that no longer show.

## 6. Motion

Watch the page once without scrolling and once while scrolling, then with reduced motion on.

- **Never stops** (`never_stops`): pulls the eye from the text. Only a live or loading sign earns it.
- **Every section slides in the same way.** One planned moment is worth more than ten.
- **Slow controls** (`slow_controls`, over 0.3 s): the site feels heavy.
- **Jumps under the pointer** (`changes_size_on_hover`): a row or card grows and pushes everything below it. Change colour, line or shadow instead.
- **Reduced motion ignored:** the second run still lists `never_stops`. This one belongs in group 1.

## 7. Keyboard and phone

- **No sign of where you are** (`keyboard_focus`, `no_visible_change`): someone who uses the Tab key is lost. Press Tab and look before you report it. One control with another style than the rest is a slip too.

Take the phone shots as their own design, not as a narrow desktop. Is the order still right when columns stack? Does a picture now fill the whole first screen before any word? Are there long runs of centred text? Can the main action be reached with a thumb?

## 8. It contradicts itself

- A chart, scale or diagram whose sizes do not match its own numbers.
- A caption, label or legend that says something the picture beside it does not show.
- The same action with two names or two looks.
- **One of a set is different.** Compare cells of one column, cards of one row, items of one list: same weight, size, colour and start? One that differs for no reason looks like a slip.
- A price, hour or number that differs between two places. Report it; the owner knows which one is right.

## 9. It looks machine-made

These are common defaults, not errors. Each can be right when the brief asks for it. **One alone is not a fault. Three or more together usually mean that nobody made a choice**, and that is the fault to report.

- Small capital label above every head (`small_label_above_head`).
- Purple to blue gradient, glowing dark hero, gradient letters.
- Cream paper with a thin, high-contrast serif and a terracotta accent.
- Icon, title, line: three or six equal boxes.
- Row of big round numbers that nobody can source. Also ask the owner if they are true.
- Coloured bar on the left of a rounded box. Numbers 01, 02, 03 where order means nothing.
- Fake product window, fake chat, fake code; emoji as icons.
- Every section centred; every corner equally round; every shadow equally soft.

## Not a fault

- Empty space around one large, strong thing.
- A plain page for people who come to do a job: forms, documents, tables.
- A rule in this file that the brand breaks on purpose and everywhere.
- A repeated layout where things must be compared: plans, products, team members.
- "Skip to content" in the middle of a page snapshot: it is hidden until someone uses the Tab key.
- Something you would simply have done in another way. Write "taste" next to it or leave it out.

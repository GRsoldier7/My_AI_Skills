---
name: site-design-craft
description: Use when designing or building the look of a website, landing page, section, dashboard or app screen, e.g. "design a homepage", "redesign this page", "make it look premium, not like AI made it", "build this section", "choose fonts and colours", "add motion", "make the share image" or "what picture goes here". Covers the direction, layout, type, colour, pictures, motion and share image, with current CSS and a checked token file. Not for judging or polishing a finished page (use design-critique-loop), what the page says and sells (use page-strategy-review), accessibility and speed limits (use hermes-ui-ux), or single-file reports (use html-artifact-craft).
metadata:
  version: "1.0.0"
  domain-category: design
  adjacent-skills: design-critique-loop
  last-reviewed: "2026-12-16"
---

# Site design craft

A good page looks as if someone chose everything on it for this one subject. Decide first, in writing. Then build it in the project's own code. Then look at it.

## 1. Size the job

| The request | Do |
| --- | --- |
| Small change ("change this label", "more space here") | Make that change in the existing style. Look at it. Stop. No new direction, nothing on the side |
| New part of an existing site | Follow the site's fonts, colours, spacing and components. Use this skill for layout, states and phone behaviour only |
| Redesign | List what must stay (name, logo, brand colours, page addresses, words that rank or sell). Then steps 2 to 6 |
| New site or page | Steps 2 to 6 |

The order of authority: the owner's words, then the design that exists, then this skill. Every rule here is a default that a brief can overrule.

## 2. Collect what is true

Before any design, list: who comes, from where, and the one thing they should do; the real facts, names, prices, dates, photos and proof on hand; what is missing.

**Never invent** a number, client, quote, award, team member, address or product screen to fill a layout. Ask for it, design without it, or leave a marked gap: `[needs: photo of the workshop]`. Marks are for a draft the owner looks at. In a page that could go live, leave the part out and list it in your report. A layout that only works with invented proof is the wrong layout.

**Then list the doubts.** Write the five to eight questions this visitor asks before they act: is it for me, what exactly do I get, how does it go, how long, what does it cost, what can go wrong, who are you. Beside each, write the given fact that answers it, and where it goes on the page. A question without a fact goes to the owner, not into the page as a promise.

**Say each given fact in full.** A service that the brief names deserves more than its bare name: say in plain words what that kind of work is and when someone needs it. General meaning of a word is fine, and goes on the owner's list to confirm. Prices, times, methods, results and promises that nobody gave you are not.

Read the code too: framework, how styles are written, existing tokens, rules such as "no inline styles". Build in that stack. Add no library for something that CSS can do.

## 3. Choose a direction

Read [direction.md](references/direction.md). In short:

1. **Name the rut.** Write one line for how most sites in this field look, and one for the obvious opposite. Use neither by accident.
2. **Start from the subject's own world:** its materials, tools, papers, places and words. A choice you can explain with the subject beats a choice from a style list.
3. **Put the boldness in one place.** One thing on the page that people remember. Everything else is calm and exact.
4. **Write it down:** `DIRECTION.md` (one page) and `tokens.json`, beside the site folder and not in it, so they are never published (form: [assets/tokens.example.json](assets/tokens.example.json)). Then:

```
python <this skill's folder>/scripts/check_tokens.py tokens.json --css <site>/tokens.css
```

It fails on faint text and unreadable values, points at unused colours and type sizes that are too close, and writes the CSS variables. It reads one colour set: for a dark mode, make a second token file and check that too. In a project with its own tokens, change those instead of adding a second set.

5. **Read it back.** Would this plan fit a rival in the same field, or the last site you made? Then change the part that does.

For a redesign or a new site, show the owner the built first screen, desktop and phone, before you build the rest. A picture gets a better answer than a description. Skip this when they asked you to go ahead without stops, or when nobody is there to answer.

## 4. Build

Work in this order, with phone and desktop together from the start:

1. **Structure.** Real headings, lists, tables, buttons and links, in an order that makes sense without styles.
2. **Layout.** [layout.md](references/layout.md): give each section the form its content asks for, enough mass for its space, and no two neighbours with the same skeleton.
3. **Type and colour.** [type-and-colour.md](references/type-and-colour.md): clear steps, fonts that do not jump while loading, every colour with one job.
4. **Pictures and share image.** [pictures.md](references/pictures.md): what to show, how to brief it, the 1200 x 630 card.
5. **States.** Hover, focus, pressed, disabled, loading, empty, error, success. Never show a success that did not happen. When sending fails, keep what the visitor typed and show a phone number or address that is on record.
6. **Motion, last.** [motion.md](references/motion.md): one planned moment. The page is complete without it.

Open only the reference for the part you are building.

## 5. The floor

These hold for every design:

- Nothing slides sideways at 320 px, no text over text, no label on two lines inside a button.
- All content is visible without scripts, without scroll motion, and with reduced motion on.
- Text contrast of 4.5:1, or 3:1 from 24 px up. Visible focus. Main controls at least 44 px tall on phones.
- Every picture has its width and height set, so nothing jumps.
- One filled style for the main action, and the same words for the same action everywhere. A second action beside it is outlined or a plain link, never a second filled colour.
- Numbers as given. A price without a currency, an hour without a day: ask, or write it exactly as it came and report it.
- **The main action works.** Every button and link leads somewhere real: an address you were given, or the part of this page that says how to take the next step. No link to a page or file that does not exist. If the real target is missing, point the action at the contact details you do have, and tell the owner which one to replace. Never ship it dead, greyed out, or next to a note that it does not work yet. With no contact details at all, use a form: it keeps its fields and its button, says honestly when a request was not sent, and is the first gap in your report. In a draft, add a way for the owner to see the finished flow, such as `?preview=sent`, with a line on it that says "Preview: nothing was sent". It never appears to a normal visitor.
- **Facts of the trade are facts too.** Advice, steps, terms, waiting times and promises come from the owner or a source, or they stay out. Wording you wrote yourself goes on a list for the owner to confirm.
- On a page longer than about four screens, the name and the main action stay within reach: a slim fixed header, or the action again at the end and in the middle.
- No filler text, no prompt words and no notes about the design on the page itself.

Accessibility and speed limits in full belong to `hermes-ui-ux`. If you cannot use it, say that they were not checked.

## 6. Look, then hand over

Code is not evidence. Open the page at 1440 x 900 and 390 x 844, one screen at a time, and compare it with `DIRECTION.md`. Is the one bold thing there? Is something on every screen worth its space? Is every doubt from step 2 answered, or on the owner's list? Does any fact appear twice while a question stays open? Press every button and link once. Read each caption beside its picture: does the picture show that?

Then run `design-critique-loop` for the polish and the proof, and `website-launch-check` before it goes live. Report what you built, what is still a gap and who must fill it, and what you did not check. Publishing and merging stay with the owner.

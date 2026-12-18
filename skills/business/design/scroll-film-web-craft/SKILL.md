---
name: scroll-film-web-craft
description: Use when a website must feel like the best award sites of today, when someone asks for a site made from a video, a scroll film, a 3D or cinematic page, or more visuals and interaction without more clutter. Plans the film and the cut list first, then gives a tested player (no library), weight and phone budgets, motion rules and a proof list. Works with site-design-craft, which covers layout, type and colour.
example-prompt: Make our home page feel like those sites where the video moves as you scroll, and cut the clutter.
metadata:
  version: "2.0.0"
  domain-category: design
  adjacent-skills: high-end-visual-design
  last-reviewed: "2026-12-17"
---

# Scroll film web craft

A scroll film is a short film cut into still pictures. The visitor's scroll plays it, forwards and back. One film replaces many sections. If the page has the film and everything it had before, the job failed.

## 1. Cut first

1. Count what each screen shows now: headings, text blocks, buttons, links, pictures, labels. Write the counts down.
2. Give every item one verdict: keep, move to a deeper page, or delete. Nothing true is lost, it moves.
3. Targets for a film page: one idea per screen, at most 5 items in view, one main button per screen, one planned moment per page. Everything else is quiet.

## 2. Write the film before drawing it

Make a table of 4 to 6 scenes. Each row has: what the camera does, the one line (3 to 8 words), an optional second sentence (under 24 words), the fact's source on the site, and where the visitor's eye rests.

- The subject must be the product or its real thing, not decoration. Render true data (a real molecule, a real device). Never show a result, a body change or a claim the site cannot prove.
- One forward camera move. It never reverses and never jumps. If two clips meet, the last picture of one is the first picture of the next.
- The camera slows while a line is read, and moves between lines.
- The last scene hands over to the thing the visitor came to do (search, pick, sign up). The film must not delay that: the main action is reachable on the first screen too.
- Film length: 2 to 4 screens of scroll. Longer only if a viewer test says so.

More on scenes and pacing: `references/film-storytelling.md`. On the method: `references/film-visual-sequence.md`.

## 3. Make the pictures

| | Wide | Phone |
|---|---|---|
| Shape | 16:9, about 1600 x 900 | 9:16, about 720 x 1280, framed for tall. Never a cropped wide one |
| Pictures | 90 to 150 | 60 to 120 |
| Weight, all pictures | 6 MB or less | 3 MB or less |
| First picture | 120 KB or less, in the page itself | 60 KB or less |

- Render 3 test pictures first. Write down seconds each, memory, and weight at two qualities. Work out the whole film from that before starting it.
- On a small server run one heavy job at a time (render, build or browser check), save each picture as it finishes, and make the job able to resume.
- Words are never part of the pictures.
- Paid video makers need the owner's yes and a price first.

## 4. Play it

Copy `scripts/frame-film.js` and `scripts/frame-film.css`. The header of the script shows the HTML. In React or Next.js, call `mountFrameFilm` in an effect inside a small client component and return its stop function. The words and the still stay server-rendered.

What it already does: plain page scroll, no hijack; first, last, then finer pictures; a few pictures kept opened so memory stays flat; skips a missing picture; phone set; still and ordered words when reduced motion or data saver is on, or when the script fails; full clean-up; Tab to a button in a later scene moves the film there.

- Do not scrub a `<video>` by time. Phones show blank or stuck pictures, and a strict content rule often blocks `blob:` video.
- Check the site's content rule (Content-Security-Policy). This player needs `connect-src 'self'` only.
- `position: sticky` fails if any parent has `overflow: hidden`. Use `overflow: clip` on the parent.
- Fetch starts one screen before the film. If the film is the first screen, the still must be the page's largest early picture, with high fetch priority.

## 5. Interaction that earns its place

Pick 3 to 5 that help the visitor do the job, such as instant search, a list that re-sorts in place, a picked item that travels into its page, or a thing you can turn by hand. Every control answers a press within 100 ms.

- Values for speed, curves and presses: `references/motion-standards.md`. Ready pieces: `references/motion-recipes.md`.
- Groups coming in: `references/motion-entrances.md`, with `references/motion-entrances-recipes.md`.
- Drag, sheets, flicks: `references/motion-gestures.md`.
- Stutter: `references/motion-performance.md`.
- Item travels between pages: the browser's own view transitions. In Next.js 15 the React version is experimental and marked as not for production, so use the browser's version behind a feature check, or plain links. Read the docs of the version installed.
- Use CSS first, then the browser's own animation, then a library. Add a library only for something the first two cannot do, and write down its weight.

## 6. Prove it

Do not call it done from still screenshots. Check on a production build:

- [ ] Slow scroll, fast flick down, fast flick up, jump by End key: the right picture within a blink, never blank
- [ ] 390, 768, 1024, 1440 wide; phone address bar appearing does not jump the film
- [ ] Slow phone (processor slowed 4 times, slow 4G): the still shows at once and the words are readable
- [ ] One picture blocked, script blocked, reduced motion on: the page is complete
- [ ] Keyboard reaches each button in order, the film moves to the scene that holds it, and a screen reader hears every line once
- [ ] Weight measured in the network panel against the table above
- [ ] Items per screen counted again, lower than before
- [ ] No new claim, number or source. Wording check passed
- [ ] A judge who did not build it compares old and new side by side. Keep only if better

A browser nobody is watching may redraw about once a second. Judge correctness there by counting redraws, and judge smoothness on a visible window or a real phone. Say which one you did.

Sources and licences: `references/LICENSES.md`.

## 7. Cinematic look and AI clips

- Look first: [references/cinematic-look.md](references/cinematic-look.md) gives the camera, grade, light and render numbers, and how to check a frame sequence before accepting it.
- AI clips: [references/ai-clips.md](references/ai-clips.md) lists the video makers checked on official pages, the anchor-still method, the prompt formula and the truth rule. Facts on screen stay exact renders.
- Never buy credits, sign up or accept terms for a video maker without the owner's yes.

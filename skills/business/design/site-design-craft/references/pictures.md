# Pictures and the share image

## What to show

Take the first one that you really have:

1. **The thing itself,** in use, in its real place: the bench, the finished roof, the actual report page with private parts removed.
2. **The people who do the work,** at work. Not stock models.
3. **The evidence:** a real chart from real numbers, a real document, a before and after.
4. **A drawing made for this page** that explains something: how it fits together, where it is, what happens next.
5. **Type, colour and space alone.** A strong page without pictures beats a page with empty ones.

Never: a fake product screen, a fake chat, generated people shown as staff or clients, generated places shown as the real location, a logo row of firms that are not clients. Generated or stock pictures may set a mood; they may not act as proof. Say in the report which ones are generated.

Test for each picture: cover it. If nothing is lost, remove it or pick a better one.

## Brief a picture

Use this for a photographer, the owner's phone or an image tool:

```
Job on the page: <what it must make the visitor believe or understand>
Subject: <one thing, doing what, where>
Distance and angle: <close, hand height, from the left>
Light: <window light, morning, hard sun>
Colour: <what is in the scene that fits the palette>
Empty part: <where text or a crop needs calm, and which side>
Shapes: <5:4 on desktop, 4:5 on phones>; keep the subject inside the middle 60%
Leave out: <logos, text, faces, anything private>
```

A set looks like one set when three things stay the same: the light, the distance and the colour treatment. Write them once for the whole site.

Drawing in SVG: use it for plans, diagrams, simple objects, patterns and marks made of plain shapes, and look at each one at real size, on the phone too: labels in it must stay readable there, or the phone gets a simpler version. It must show what its caption says, with the right number of parts. Do not draw people, hands, animals or "realistic" scenes in code. One line weight, one corner style, one set of colours in all drawings.

Icons come from one set, in one weight, and only where they help to find something. An icon above each head is decoration. No emoji as icons.

## Put it in the page

```html
<picture>
  <source media="(max-width: 600px)" srcset="/bench-4x5.avif" width="800" height="1000">
  <img src="/bench.jpg" srcset="/bench-800.avif 800w, /bench-1600.avif 1600w" sizes="(min-width: 60rem) 55vw, 100vw"
       width="1600" height="1280" alt="Mechanic trueing a wheel at the bench" fetchpriority="high">
</picture>
```

- Always `width` and `height`. The largest picture of the first screen: `fetchpriority="high"` and never `loading="lazy"`. Pictures below: `loading="lazy"`.
- `alt` says what the picture tells the visitor. A purely decorative one gets `alt=""`.
- Cut for the phone on purpose, with another crop, when the subject gets too small.

## The share image

This is what people see when someone sends the link. 1200 x 630 pixels, PNG or JPEG, under about 300 KB for chat apps.

- **Design a card, not a screenshot.** One message of at most about eight words, the name, and the page's one bold idea.
- It is mostly seen at about 300 x 157. Nothing under 48 px at full size if it must be read there, and nothing under 24 px at all.
- Keep text 60 px from the edges: apps cut and round them.
- Same fonts, colours and idea as the page, so that the click feels right. Text contrast as on the page.
- Important pages get their own card. Do not put a date, a price or an offer on it that will change.
- Apps keep old cards for a long time. When it changes, give the file a new name (`share-home-v2.png`).

**Plain site:** build the card as a small HTML page, set the browser to 1200 x 630 at scale 1, take the screenshot, and save it with the site. Check that the file is exactly 1200 x 630: a scroll bar takes 15 px, so set `overflow: hidden` on the card. The page needs an absolute address, with the real domain. If the domain is not known yet, say so in the report:

```html
<meta property="og:image" content="https://example.com/share-home-v2.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="What the card says">
<meta name="twitter:card" content="summary_large_image">
```

**Next.js:** add `opengraph-image.tsx` beside the page. Export `alt`, `size` and `contentType`, and return an `ImageResponse` from `next/og`. Load the real font from a local `ttf`, `otf` or `woff` file (not `woff2`) and pass it in `fonts`. Lay it out with flexbox: `display: grid` does not work there. In current versions `params` is a promise. Check the docs for the version in `package.json`.

**Check it:** look at the real file at 1200 x 630 and shrunk to 300 x 157. Can you read the message in one second? Is it the brand's font and not a fallback? Then load the public address, because a wrong path is the usual fault.

## The small mark

Look at the favicon at 16 and 32 px, on a light and on a dark tab. A full logo with text turns to dust: use one letter or one shape. A new logo is a job of its own; do not make one as a side product of a page.

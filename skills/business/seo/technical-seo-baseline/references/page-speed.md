# Page speed

Checked against the linked pages on 2026-12-16. Read this before you report or fix LCP, INP or CLS.

## The targets

LCP 2.5 s or less, INP 200 ms or less, CLS 0.1 or less. They are judged on the 75th percentile of real visits, for phones and desktops separately ([web.dev](https://web.dev/articles/vitals)).

## Order of evidence

1. **Field data for this page.** What real Chrome visitors got. Ask for the exact address, per device. This alone decides "passing".
2. **A lab trace of this page.** It shows why the page is slow. It never says what visitors got.
3. **One fix, for the failing metric only.** Then measure again in the same way.

A build report (file sizes, bundle size) proves that a file got smaller. It does not prove that the page got faster.

### Field data

- Source: the [CrUX API](https://developer.chrome.com/docs/crux/api). It needs a key. No key: write "blocked: no CrUX/PSI key".
- Ask with `url` first. Data for the whole site (`origin`) is a different thing: label it "whole site, not this page".
- Code 404 "data not found" means too few visits, or a page that is not public. Write **"unavailable"**. Never write "passing", "fine" or a guess.
- Quote the number, the device, the dates of the collection period and the word "field".
- It is an average over 28 days and about two days behind. **Straight after a deploy it still describes the old page**, so make no claim about real visitors. Compare again after 28 full days.
- Google plans to drop field data from the [PageSpeed Insights API](https://developers.google.com/speed/docs/insights/v5/get-started). Use the CrUX API for new work.
- iPhone visits are not in it ([method](https://developer.chrome.com/docs/crux/methodology)).

### Lab data

- Make at least **three runs of the same kind**: same address, same device type, same throttling, same machine, same Lighthouse version. Save each as JSON.
- Report the **median and the range**, never the best run:

```bash
python3 scripts/read_lighthouse.py run1.json run2.json run3.json
python3 scripts/read_lighthouse.py --before b1.json b2.json b3.json --after a1.json a2.json a3.json
```

- The script refuses runs that are not alike. If the ranges overlap, write "no clear change".
- Compare a preview only with a preview, and production only with production.
- A page load has no click, so INP is usually "unavailable" in the lab. TBT is a hint at INP, not a stand-in.

## Stop when it is fast

If the field data meets all three targets, recommend nothing and say so. Do not list fixes that save 0 ms. If there is no field data and the lab runs look fast, say exactly that: "fast in the lab, field data unavailable".

## LCP: four causes

Name the main element first. Then split its time into four parts. `read_lighthouse.py` prints them when the report has them.

| Part | Good share of LCP | Usual cause | First fix |
| --- | --- | --- | --- |
| Server answer (time to first byte) | about 40% | Redirects, no caching, slow server work | Remove redirects, cache the HTML, render the page ahead of time |
| Late start of the image (load delay) | under 10% | The image is lazy, sits in CSS or is added by a script | Put a normal `<img>` in the first HTML, not lazy, with high priority |
| Slow download (load duration) | about 40% | File too large or wrong size, other files compete | Right size per screen, AVIF or WebP, a CDN |
| Late drawing (render delay) | under 10% | CSS or scripts in the head block drawing, the element is hidden or fades in | Cut blocking files, show the element without a script |

The shares are [guidance from web.dev](https://web.dev/articles/optimize-lcp), not limits. Fix the part that is far over its share. After a fix, look at all four again: the time can simply move to the next part. A text element has no load delay or load duration.

## CLS: what makes the page jump

Find the element that moved, then the thing above it that changed size ([web.dev](https://web.dev/articles/optimize-cls)).

- Image, video or iframe without `width` and `height` (or CSS `aspect-ratio`).
- Banner, cookie bar, ad or embed that arrives late: reserve its space, or lay it over the page.
- Web font with another width than the fallback: choose a fallback with close measurements, use `size-adjust`, or `font-display: optional`.
- Animation of `top`, `height` or `margin`: use `transform`.
- A load-only test misses jumps that come while scrolling. Scroll the page too.

## INP: which part of the click is slow

Record one real click or key press and see where the time goes.

| Part | Usual cause | First fix |
| --- | --- | --- |
| Wait before your code starts | Long scripts still running, often third-party tags | Load less, load later, split long tasks |
| Your code | Too much work in one handler | Show the result first, give way to the browser (`scheduler.yield()` with a `setTimeout` fallback), do the rest after |
| Drawing the result | Very large page, or layout read and written in turns | Smaller DOM, group reads before writes, `content-visibility` for parts far down |

## Settings: Next.js

Checked in the [Image docs](https://nextjs.org/docs/app/api-reference/components/image). Look up the installed version in `package.json` first.

- **Main image:** `loading="eager"` and `fetchPriority="high"`. `fetchPriority` alone does not switch lazy loading off.
- **`priority` is deprecated since version 16.** Use `preload` for the old effect. Use it only when one image is surely the main one, never together with `loading`. It does not raise the priority: add `fetchPriority="high"` for that. Before version 16, use `priority`.
- **Two images, one shown** (light and dark, phone and desktop): only `fetchPriority="high"`. `eager` or `preload` would load both.
- **Everything below the first screen:** leave the default, which is lazy.
- **`sizes`:** set it when the image is fluid or uses `fill`. Without it the browser assumes full screen width and loads too much.
- **`width` and `height`**, or `fill` in a parent with a fixed shape. This prevents jumps.
- **`qualities`** in `next.config.js` lists the allowed values. Since version 16 the list is `[75]` unless you set it. Another `quality` is moved to the nearest listed value.
- **`formats`** is `['image/webp']` by default. AVIF files are about 20% smaller than WebP but take about 50% longer to make, so the first visit can be slower.

```jsx
<Image src="/hero.jpg" alt="Workshop with two benches" width={1600} height={900}
  sizes="(max-width: 768px) 100vw, 800px" loading="eager" fetchPriority="high" />
```

## Settings: plain HTML

The same result without a framework. Make the image files yourself, in two or three widths.

```html
<picture>
  <source type="image/avif" srcset="hero-800.avif 800w, hero-1600.avif 1600w" sizes="(max-width: 768px) 100vw, 800px">
  <img src="hero-800.jpg" srcset="hero-800.jpg 800w, hero-1600.jpg 1600w" sizes="(max-width: 768px) 100vw, 800px"
       width="1600" height="900" alt="Workshop with two benches" fetchpriority="high">
</picture>
<img src="team.jpg" width="800" height="600" alt="Team at work" loading="lazy">
```

- Main image: no `loading="lazy"`, and `fetchpriority="high"` on this one image only.
- Main image only in CSS? Better make it an `<img>`. Otherwise add `<link rel="preload" as="image" href="hero.avif" type="image/avif" fetchpriority="high">` to the head.
- Scripts: `defer`. Fonts: WOFF2, only the weights you use, and preload the one used on the first screen.
- Long cache times only for files whose name changes with the content. Short for HTML.

## Report line

`LCP | field, phone, p75 | 3.1 s | <dates> | or: unavailable | lab median 2.9 s (2.7 to 3.4, 3 runs) | cause: load delay | one fix`

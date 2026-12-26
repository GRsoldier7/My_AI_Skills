---
name: bot-avatar-icon-design
description: "Creates a bot's avatar or icon as a clean, flat cartoon symbol that reads at a glance. Use when asked to make, redesign or fix a bot's picture, logo or icon, especially when the image generator is unavailable."
metadata:
  version: "1.0.0"
  domain-category: design
  last-reviewed: "2026-12-26"
---

## Procedure

1. **Pin the brief.** Write down the subject (the bot's domain), the concept words, and the style: flat, cartoon, bold, readable at small size. Keep personal details out of the image and the file names.

2. **Try the image generator first.** If it is available, request a flat cartoon icon on a plain background with one subject. If it returns an error or is unavailable, go to step 3 without retrying in a loop.

3. **Fallback A: openly licensed source.**
   - Find an icon set with a clear open license (MIT, Apache-2.0, CC0, OFL, or similar).
   - Fetch it from a pinned release tag or commit URL, not from the `main` branch. Branch URLs break when files move, and a tagged URL stays stable.
   - Fetch the LICENSE file from the same tag and keep it next to the asset.
   - Download into a new, empty directory. Do not run any script that came with the download.

4. **Fallback B: simple vector shapes.** If no suitable source exists, write the SVG yourself from primitives: circles, rounded rectangles, simple paths, and a `viewBox` that is square (for example `0 0 512 512`). Keep the path count low.

5. **Compose the icon.**
   - Give each element one idea. For example, a heart stands for health, a loop for longevity, a glow band for biohacking. Do not stack more than three ideas.
   - Use flat fills and no gradients or fine detail.
   - Use a limited palette of two to four colors with strong contrast.
   - Make the silhouette bold so it survives a 32 px render.
   - Build any body part as a single, anatomically plausible shape. Limbs must connect cleanly to the body, with no extra lines or stray strokes coming out of them.

6. **Check the image before delivering it.**
   - Render it at full size and at 32 px. Confirm the idea reads in under two seconds.
   - Inspect for stray shapes, detached parts, odd joints, duplicated elements, and clutter.
   - If something is wrong, simplify the design and redraw. Do not patch a flawed drawing with more shapes.

7. **Deliver.** Save the full-size SVG or PNG and a small-size copy. Tell the user what each element stands for, the source and license if one was used, and that a browser may need a refresh to show the new icon.

## Pitfalls
- **Branch URLs:** do not depend on `main` links in step 3, because they can return 404 once files move; pin to a tag.
- **Skipping the license:** do not use an asset without its license text, because the reuse rights are unknown.
- **Overloaded symbols:** do not add extra motifs to step 5 for extra meaning, because clutter stops the icon reading at a glance.
- **Odd anatomy:** do not hand-draw limbs with thin disconnected strokes in step 5, because they look wonky and fail the step 6 check.
- **Retrying the generator:** do not loop on step 2 when it is unavailable, because that wastes budget; move to the fallback.

## How to check the result
- The file opens and renders in a browser or image viewer.
- The viewBox is square and the subject fills about 80 percent of it.
- At 32 px, the main shape is still identifiable.
- Every element maps to one stated idea.
- Any third-party asset has its license file saved alongside it.

# Cinematic look without a paid video tool

Use this when a page must look like a high-budget film without buying a video generator. Numbers come from MIT-licensed skills (michaelheina/threejs-cinematic-skill-for-agents, arjun988/blender-skills) and from measured Hasan and Enes walk-throughs. Test each on your own render; these are starting points, not rules.

## Camera
- One slow move per shot, constant speed, decelerating into a still hold. Pan, dolly, zoom, orbit or track; never two at once.
- Hero shot: 85 to 135 mm equivalent, slow ease, and three depth layers (foreground, subject, background).
- Wide (establishing): 35 to 40 degree field of view. Normal: 24 to 30 degrees. Long: 12 to 18 degrees.
- Lens and depth of field: a thin lens with f/1.4 to f/4 keeps the subject sharp and the rest soft. Depth-of-field bokeh oval about 0.6.

## Grade
- Tone map: Hable filter at about 1.9 exposure; lift 0.01; S-curve 0.5; saturation 1.1.
- Film grain 0.05 at most (a tiny amount; too much reads as noise on a phone).
- Lens distortion 0.085 and chromatic aberration 0.0034 at most; streak 0.085, ghost 0.014, bloom threshold 1.9.
- Two colours for the whole page: one base and one accent. The accent means one thing only.

## Light
- Names help: "rim light from upper left", "practical lamps", "window light", "silhouette". Light that comes from a visible source reads as real.
- Keep the subject lit from one side with a fill at roughly one third strength.

## Rendering memory (Blender Cycles / path tracing)
- Keep textures at 512 px while testing; 1024 px and up runs out of RAM on a shared server.
- Test at 8 samples per pass and add passes, so a crash keeps the work done so far.
- Use a box filter for the final frame; a Gaussian filter leaves speckle.
- Denoise with OIDN only after the scene is correct.

## Checks before a frame sequence is accepted
- Count the visible objects on the frame (for example, 30 lamps) at both wide and phone sizes. A count below target fails the frame.
- Look at the frame at 100 percent crop: edges, speckle, text clipping.
- Compare with the approved still on the same page, not with memory.

## Sources
- michaelheina/threejs-cinematic-skill-for-agents (MIT): post-processing values and field-of-view ranges.
- arjun988/blender-skills (MIT): hero lens and depth layers.
- learnwithhasan.com/guide/ai-video-scroll-animation-page/ (measured frame sizes and weights).

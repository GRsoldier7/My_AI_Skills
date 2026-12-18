# AI video clips for a scroll film

Use this only when the owner has chosen a video maker and accepted its terms. Do not sign up, buy credits or accept terms on the owner's behalf.

## Makers checked on official pages (Dec 17 2026)
| Maker | Free tier | Paid entry | Notes |
|---|---|---|---|
| Google Flow (Veo 3.1 Lite) | 50 credits a day; a 4, 6 or 8 second 720p clip costs 10 credits | Google "Plus" plan, $4.99 a month, 200 credits | First frame and first-plus-last frame both supported. Watermark and commercial use on the free tier are NOT confirmed. Check the terms before use. |
| Runway | 125 one-time credits (about two 5-second clips at Gen-4.5) | Standard $15 a month, 625 credits, no watermark | Commercial use on the paid plans. |
| Luma | No free plan | Plus $30 a month ($25 a year) | Commercial use on paid plans. |
| Kling | Not verified | Not verified | Do not quote a price. |

Watermarked tiers are unusable for a live site. Check the output for a visible mark before use.

## Method
1. Make one finished still first (the anchor). Subject fills about 86 percent of the frame height; aspect set in the tool.
2. Image to video from that still as the first frame. Use the same image as the last frame for a loop.
3. Lock the camera or allow one slow move; 5 to 12 seconds; take several takes and pick the best.
4. To chain shots, use the exact last frame of clip 1 as the first frame of clip 2.
5. Extract frames to WebP at 1280 to 1600 px and 12 to 24 frames a second with OpenCV.
6. Check the seam between clips (a jump in the picture) and the detail of the subject across the whole clip.

## Prompt formula
[SHOT and LENS] [SUBJECT and PLACE] [ACTION]. [LIGHT and PALETTE]. [ONE slow camera move]. [empty space for text]. No cuts, no morphing, no text, no logos, no people.
- Repeat the same style sentence in every prompt, word for word.
- Name parts ("the amber lamp on the left") rather than speed words ("fast", "dynamic"). Speed words rarely help.

## Truth rule
- Facts on screen (a molecule's shape, a count of 30 people, a chart) stay exact renders, never AI video. AI video changes shapes and counts.
- AI video may only be used for atmosphere or world shots, and the page must not claim the clip shows real data.

## Limits seen in practice
- Text-to-video invents a different product; start from an image.
- Small type becomes gibberish in generated frames; keep type in HTML.
- A tier that rejects negative prompts or last-frame input (reported on the Lite API) means check the tool's own page before planning around it.
- Scrubbed video can drop seeks on some phones (8 of 40 seeks in one test); WebP frames on a canvas avoid this.

## Costs and consent
- Log every job: the prompt, the tool, the credits and the price. Do not repeat a job without a reason.
- Paid tiers, new accounts and accepted terms each need the owner's yes.

# Run a test in the browser without flicker

Read this only when the verdict is "test". Flicker means that visitors see version A for a moment and then B. It annoys them and spoils the result.

Adapted from "Flicker-free client-side A/B testing" by GoogleChrome/modern-web-guidance, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Shortened and changed, see `CREDITS.md`.

## Best: choose on the server

If the server or host can pick the version, do that. The page arrives finished and cannot flicker. Make sure a cache does not hand one version to everybody.

## Else: choose before the page is drawn

Put a small script in the `<head>`. `blocking="render"` tells the browser to wait for it before it draws anything.

```html
<head>
  <style>
    .headline-b { display: none; }
    [data-headline-test="b"] .headline-a { display: none; }
    [data-headline-test="b"] .headline-b { display: block; }
  </style>
  <script type="module" blocking="render">
    const key = "headline-test";
    let version = null;
    try { version = localStorage.getItem(key); } catch {}
    if (version !== "a" && version !== "b") {
      version = Math.random() < 0.5 ? "a" : "b";
      try { localStorage.setItem(key, version); } catch {}
    }
    document.documentElement.dataset.headlineTest = version;
  </script>
</head>
```

- Keep it tiny and on your own domain. A slow file from someone else can hold the whole page blank, and you cannot set a time limit.
- If the script fails, visitors see version A. That is what you want.
- Do not add a "hide the page" snippet on top.
- Browsers that know the attribute: Chrome and Edge 105, Safari 18.2, Firefox 162, or newer. Source: [MDN browser data](https://github.com/mdn/browser-compat-data/blob/main/html/elements/script.json), read 2026-12-16. Older browsers may flicker.

## Count it right

- Send one event with the version when the visitor reaches the tested part. Count each visitor once.
- Send the version with the lead as well. The lead still fires on server success.
- A cleared browser or a second device counts as a new visitor. Accept it, and say so.
- Remembering a version on the device can need consent. Ask the owner which rule applies.
- Leave out staff and known bots, in both versions the same way.

## Search engines

From [Google's page on site testing](https://developers.google.com/search/docs/crawling-indexing/website-testing), read 2026-12-16:

- Do not show the search robot something special.
- If B has its own address, point its canonical link at A, and redirect with 302, not 301.
- Remove the test soon after it ends.

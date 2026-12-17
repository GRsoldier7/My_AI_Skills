(async () => {
  // Reads the page as a visitor sees it. Changes nothing except the scroll position. Run once per screen size.
  const pause = ms => new Promise(r => setTimeout(r, ms));
  const tall = document.documentElement.scrollHeight;
  for (let y = 0, n = 0; y < tall && n < 40; y += innerHeight, n++) { scrollTo(0, y); await pause(60); }
  scrollTo(0, 0); await pause(150);
  for (let n = 0; n < 30 && [...document.images].some(i => !i.complete && i.loading !== 'lazy'); n++) await pause(100);
  const seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
  const name = e => (e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + ' ' +
    (e.getAttribute('aria-label') || e.innerText || e.alt || '').trim().replace(/\s+/g, ' ').slice(0, 50)).trim();
  const all = q => [...document.querySelectorAll(q)];
  const root = document.documentElement, wide = root.clientWidth, page = root.scrollWidth;  // without the scroll bar
  const edge = getComputedStyle(getComputedStyle(root).overflowX === 'visible' ? document.body : root).overflowX;
  const slides = page > wide + 1 && !['hidden', 'clip'].includes(edge);
  const clipped = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement)
    if (getComputedStyle(p).overflowX !== 'visible') return true; return false; };
  const over = slides ? all('body *').filter(e => seen(e) && e.getBoundingClientRect().right > wide + 1 && !clipped(e)) : [];
  const rgb = c => { const m = c.match(/^rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)$/);
    return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null; };
  const light = c => c.slice(0, 3).map(v => v / 255).map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)
    .reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
  // Pictures and coloured boxes can lie behind a text without being its parent, such as a photo under a heading.
  const layers = all('body *').filter(e => { if (!seen(e)) return false; const s = getComputedStyle(e);
    return /^(img|video|canvas|svg|iframe|object)$/i.test(e.tagName) || s.backgroundImage !== 'none' ||
      (rgb(s.backgroundColor) || [0, 0, 0, 1])[3] > 0; }).map(e => [e, e.getBoundingClientRect()]);
  const under = (e, base) => { const r = e.getBoundingClientRect();
    return layers.some(([m, b]) => b.left < r.right - 1 && b.right > r.left + 1 && b.top < r.bottom - 1 && b.bottom > r.top + 1 &&
      !m.contains(e) && !e.contains(m) && base.contains(m)); };
  const behind = e => { for (let p = e; p; p = p.parentElement) { const s = getComputedStyle(p);
    if (s.backgroundImage !== 'none') return null; const c = rgb(s.backgroundColor);
    if (!c) return null; if (c[3] === 1) return under(e, p) ? null : c; if (c[3] > 0) return null; }
    return under(e, root) ? null : [255, 255, 255, 1]; };
  let unsure = 0; const faint = {};
  for (const e of all('body *')) {
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) || !seen(e) || e.closest('[disabled],[aria-hidden=true],svg,noscript')) continue;
    const s = getComputedStyle(e), f = rgb(s.color), b = behind(e);
    if (!f || !b || f[3] < 1) { unsure++; continue; }
    const [x, y] = [light(f), light(b)].sort((p, q) => q - p), ratio = (x + 0.05) / (y + 0.05);
    const size = parseFloat(s.fontSize), big = size >= 24 || (size >= 18.66 && +s.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.5)) (faint[`${s.color} on rgb(${b.slice(0, 3).join(', ')}) ${ratio.toFixed(2)}:1`] ||= []).push(name(e));
  }
  const press = all('a[href],button,input:not([type=hidden]),select,textarea,[role=button]').filter(seen);
  const small = press.filter(e => { const r = e.getBoundingClientRect();
    return Math.min(r.width, r.height) < 24 && !(e.tagName === 'A' && getComputedStyle(e).display === 'inline'); });
  const mute = press.filter(e => !(e.innerText || '').trim() && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby') &&
    !e.title && !(e.labels && e.labels.length) && !e.querySelector('img[alt]:not([alt=""]),svg title') && !(e.tagName === 'INPUT' && /^(submit|reset)$/.test(e.type)) && !(e.type === 'image' && e.alt));
  const nav = performance.getEntriesByType('navigation')[0], files = performance.getEntriesByType('resource');
  return {
    address: location.href, screen: `${innerWidth}x${innerHeight}`, title: document.title,
    h1: all('h1').filter(seen).map(e => e.innerText.trim().slice(0, 100)), words: document.body.innerText.split(/\s+/).length,
    sideways_scroll: slides ? { page_width: page, causes: over.slice(-6).map(name) } : false,
    broken_images: all('img').filter(i => i.currentSrc && (i.complete ? !i.naturalWidth : i.loading !== 'lazy')).map(i => i.currentSrc.slice(0, 120)),
    faint_text: Object.entries(faint).slice(0, 12).map(([k, v]) => ({ colours: k, count: v.length, example: v[0] })),
    text_contrast_not_measured: unsure,
    small_targets: small.slice(0, 10).map(name), controls_without_a_name: mute.slice(0, 10).map(e => e.outerHTML.slice(0, 120)),
    load_seconds: nav && nav.loadEventEnd ? +(nav.loadEventEnd / 1000).toFixed(1) : null, files: files.length,
    kilobytes_seen: Math.round(files.reduce((a, f) => a + (f.transferSize || 0), nav ? nav.transferSize : 0) / 1024),
  };
})()

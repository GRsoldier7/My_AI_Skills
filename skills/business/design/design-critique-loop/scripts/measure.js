(window.measurePage = async () => {
  // Measures what a visitor sees at this screen size. Scrolls through the page and jumps finite motion to its end.
  // After the first run, `measurePage()` runs it again at another width, until the page reloads. The last result stays in `window.measured`.
  window.measured = null;
  const pause = ms => new Promise(r => setTimeout(r, ms)), root = document.documentElement;
  // A browser that nobody looks at draws about one picture a second. Scroll effects only start on a drawn picture, so wait for one at each stop.
  const drawn = ms => new Promise(ok => { const end = setTimeout(() => ok(false), ms); requestAnimationFrame(() => requestAnimationFrame(() => { clearTimeout(end); ok(true); })); });
  const stops = Math.min(16, Math.ceil(root.scrollHeight / (innerHeight * 0.8))); let missed = 0;
  for (let n = 0; n < stops; n++) { scrollTo({ top: n * innerHeight * 0.8, behavior: 'instant' }); if (!await drawn(2500)) missed++; await pause(60); }
  scrollTo({ top: 0, behavior: 'instant' }); await pause(300);
  for (const a of document.getAnimations()) { if (a.timeline !== document.timeline) a.cancel(); else if (a.effect && Number.isFinite(a.effect.getComputedTiming().endTime)) a.finish(); }
  const wide = root.clientWidth, tall = innerHeight, page = root.scrollHeight;
  const all = (q, from = document) => [...from.querySelectorAll(q)], css = e => getComputedStyle(e), box = e => e.getBoundingClientRect();
  const say = (t, n = 60) => (t || '').trim().replace(/\s+/g, ' ').slice(0, n);
  const name = e => say(e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + ' "' + say(e.getAttribute('aria-label') || e.innerText || e.alt, 44) + '"', 80);
  const up = (e, test) => { for (let p = e; p && p !== root; p = p.parentElement) if (test(p, css(p))) return p; return null; };
  const shown = e => { const r = box(e); return r.width > 1 && r.height > 1 && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && !up(e, (p, s) => +s.opacity < 0.1); };
  const list = (a, n = 8) => [...new Set(a)].slice(0, n);

  // Every visible line of text, with the element that holds it.
  const lines = [], holders = new Map();
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let t; (t = walk.nextNode());) {
    const e = t.parentElement; if (!t.data.trim() || !e || e.closest('script,style,noscript,svg,select,option')) continue;
    if (!shown(e)) continue;
    const range = document.createRange(); range.selectNodeContents(t);
    const clip = up(e.parentElement || e, (p, s) => p !== document.body && s.overflowX !== 'visible'), c = clip && box(clip);
    for (const r of range.getClientRects()) {
      if (r.width < 3 || r.height < 3 || (c && (r.left >= c.right || r.right <= c.left || r.top >= c.bottom || r.bottom <= c.top))) continue;
      const line = { e, left: r.left, right: r.right, top: r.top + r.height * 0.2, bottom: r.bottom - r.height * 0.2 };
      lines.push(line); holders.has(e) ? holders.get(e).push(line) : holders.set(e, [line]);
    }
  }
  const rows = e => new Set([...holders].filter(([h]) => e.contains(h)).flatMap(([, l]) => l.map(x => Math.round((x.top + x.bottom) / 12)))).size;

  // Text printed over other text.
  const floats = new Map(), floating = e => { if (!floats.has(e)) floats.set(e, !!up(e, (p, s) => s.position === 'fixed')); return floats.get(e); };
  const hits = []; const order = lines.filter(l => !floating(l.e)).sort((a, b) => a.top - b.top);
  order.forEach((a, i) => { for (let j = i + 1; j < order.length && order[j].top < a.bottom - 2; j++) { const b = order[j];
    if (a.e !== b.e && !a.e.contains(b.e) && !b.e.contains(a.e) && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 3) hits.push(name(a.e) + ' over ' + name(b.e)); } });

  // A drawing or picture whose edge cuts through a line of text. A picture that lies fully behind the text is left out.
  const drawn_on = []; for (const m of all('svg,img,video,canvas').filter(e => shown(e) && !up(e.parentElement, (p, s) => s.position === 'fixed'))) { const b = box(m); if (b.width < 60 || b.height < 60) continue;
    for (const l of lines) { if (m.contains(l.e) || floating(l.e)) continue; const wideOver = Math.min(l.right, b.right) - Math.max(l.left, b.left), highOver = Math.min(l.bottom, b.bottom) - Math.max(l.top, b.top);
      if (wideOver > 8 && highOver > 4 && !(l.left >= b.left - 2 && l.right <= b.right + 2 && l.top >= b.top - 2 && l.bottom <= b.bottom + 2 && !(m.compareDocumentPosition(l.e) & 2))) drawn_on.push(name(m) + ' meets ' + name(l.e)); } }

  // Sideways scroll, cut text, text that never appears, things fixed over the page.
  const edge = css(css(root).overflowX === 'visible' ? document.body : root).overflowX, slides = root.scrollWidth > wide + 1 && !['hidden', 'clip'].includes(edge);
  const inside = e => up(e.parentElement, (p, s) => p !== document.body && s.overflowX !== 'visible');
  const beyond = all('body *').filter(e => shown(e) && box(e).right > wide + 1 && !inside(e));
  const cut = all('body *').filter(e => { const s = css(e); return ['hidden', 'clip'].includes(s.overflowX) && s.textOverflow !== 'ellipsis' && e.clientWidth > 40 && e.scrollWidth > e.clientWidth + 4 &&
    lines.some(l => e.contains(l.e) && (l.right > box(e).right + 3 || l.left < box(e).left - 3)); });
  // An icon or picture that its row squeezed to nothing: one side is gone, the other is still there.
  const gone = all('svg,img').filter(e => { const r = box(e), p = e.parentElement; return (r.width < 2) !== (r.height < 2) && Math.max(r.width, r.height) > 7 && p && e.checkVisibility() && box(p).height > 1; });
  const unseen = all('body *').filter(e => { const s = css(e), r = box(e); return (+s.opacity < 0.1 || s.visibility === 'hidden') && r.width > 40 && r.height > 12 && say(e.innerText || e.textContent).length > 3 &&
    !e.closest('[aria-hidden=true],[inert],dialog,[popover],[role=dialog],[role=menu],[role=tooltip],nav,script,style') && !up(e.parentElement, (p, q) => +q.opacity < 0.1 || q.visibility === 'hidden'); });
  const covers = all('body *').filter(e => css(e).position === 'fixed' && shown(e) && box(e).width * box(e).height > wide * tall * 0.2);

  // How full each screen is. A thin screen has little on it or uses under half the width.
  const solid = all('img,video,canvas,svg,iframe,input,textarea,select,button,picture').filter(shown).map(box)
    .concat(all('body *').filter(e => shown(e) && (css(e).backgroundImage.includes('url(') || parseFloat(css(e).borderTopWidth) > 0 && box(e).width < wide * 0.95)).map(box));
  const pieces = lines.concat(solid), screens = [];
  const full = (from, high) => { const cells = new Set(); let l = wide, r = 0;
    for (const p of pieces) { const a = Math.max(p.top, from), b = Math.min(p.bottom, from + high); if (b <= a) continue;
      l = Math.min(l, Math.max(0, p.left)); r = Math.max(r, Math.min(wide, p.right));
      for (let cy = Math.floor((a - from) / 24); cy * 24 < b - from; cy++) for (let cx = Math.max(0, Math.floor(p.left / 24)); cx * 24 < Math.min(wide, p.right); cx++) cells.add(cy * 1000 + cx); }
    return { filled: Math.round(100 * cells.size / (Math.ceil(high / 24) * Math.ceil(wide / 24))), width: r > l ? Math.round(100 * (r - l) / wide) : 0 }; };
  for (let y = 0; y < page - tall * 0.4; y += tall) { const from = Math.min(y, Math.max(0, page - tall)); screens.push({ from, ...full(from, tall) }); }

  // Type.
  const size = e => parseFloat(css(e).fontSize), chars = {}, faces = new Set(), weights = new Set(), sizes = new Set();
  for (const [e, l] of holders) { const s = css(e), n = say([...e.childNodes].filter(c => c.nodeType === 3).map(c => c.data).join(' '), 9999).length;
    chars[size(e)] = (chars[size(e)] || 0) + n; faces.add(s.fontFamily.split(',')[0].replace(/["']/g, '')); weights.add(s.fontWeight); sizes.add(Math.round(size(e))); }
  const heads = q => list(all(q).filter(shown).map(e => Math.round(size(e))).sort((a, b) => b - a), 4);
  const long = all('p,li,dd,blockquote').filter(shown).map(e => { const own = lines.filter(l => e.contains(l.e)).map(l => l.right - l.left), sum = own.reduce((a, b) => a + b, 0);
    return [Math.round(say(e.innerText, 9999).length * Math.max(...own, 0) / (sum || 1)), rows(e), e]; }).filter(([n, k]) => k >= 2 && n > 85);

  const [h1, h2, h3] = ['h1', 'h2', 'h3'].map(heads), body = +(Object.entries(chars).sort((a, b) => b[1] - a[1])[0] || [0])[0], near = (a, b) => a && b && a < b * 1.15;
  const weak = [near(h1[0], h2[0]) && 'h1 is hardly larger than h2', near(h2[0], h3[0]) && 'h2 is hardly larger than h3, or smaller', near(h2[0] || h1[0], body) && 'heads are hardly larger than the text'].filter(Boolean);

  // Squeezed or loose lines: text of two lines or more. And a head much smaller than the others of its level.
  const tight = [...holders].filter(([e, l]) => new Set(l.map(x => Math.round(x.top))).size > 1 && !e.closest('h1,h2,h3,button') && size(e) < 24).map(([e]) => [parseFloat(css(e).lineHeight) / size(e), e]).filter(([r]) => r < 1.3 || r > 2).map(([r, e]) => `${r.toFixed(2)} ${name(e)}`);
  const odd = ['h2', 'h3'].flatMap(q => { const a = all(q).filter(shown), s = a.map(size).sort((x, y) => x - y), mid = s[Math.floor(s.length / 2)]; return a.length < 3 ? [] : a.filter(e => size(e) < mid * 0.75 || size(e) > mid * 1.4).map(e => `${Math.round(size(e))}px, others ${Math.round(mid)}px: ${name(e)}`); });

  // Colour contrast. Text over a picture, gradient or see-through layer is counted as not measured.
  const pen = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), seenColour = {};
  const rgb = c => seenColour[c] ||= (() => { pen.clearRect(0, 0, 1, 1); pen.fillStyle = c; pen.fillRect(0, 0, 1, 1); const d = pen.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; })();
  const light = c => c.slice(0, 3).map(v => v / 255).map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
  const art = all('img,video,canvas,picture').filter(shown).map(e => [e, box(e)]);
  const paper = e => { const r = box(e); if (art.some(([m, b]) => b.left < r.right && b.right > r.left && b.top < r.bottom && b.bottom > r.top && !m.contains(e))) return null;
    for (let p = e; p; p = p.parentElement) { const s = css(p); if (s.backgroundImage !== 'none') return null; const c = rgb(s.backgroundColor); if (c[3] > 0.99) return c; if (c[3] > 0) return null; } return [255, 255, 255, 1]; };
  const faint = {}; let unsure = 0;
  for (const e of holders.keys()) { if (e.closest('[disabled],[aria-hidden=true]')) continue; const s = css(e), f = rgb(s.color), b = paper(e); if (!b || f[3] < 0.99 || up(e, (p, q) => +q.opacity < 0.99)) { unsure++; continue; }
    const [x, y] = [light(f), light(b)].sort((p, q) => q - p), ratio = (x + 0.05) / (y + 0.05), big = size(e) >= 24 || (size(e) >= 18.66 && +s.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.5)) (faint[`${ratio.toFixed(1)}:1 at ${Math.round(size(e))}px`] ||= []).push(name(e)); }

  // Controls and motion.
  const press = all('a[href],button,[role=button],input[type=submit]').filter(shown), bold = press.filter(e => rgb(css(e).backgroundColor)[3] > 0.9 && box(e).width < wide * 0.95);
  const fills = {}; bold.forEach(e => (fills[css(e).backgroundColor] ||= []).push(say(e.innerText, 24)));
  const own = e => css(e).display !== 'inline', secs = v => v.split(',').some(t => parseFloat(t) > (t.includes('ms') ? 300 : 0.3));
  const endless = document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getTiming().iterations === Infinity).map(a => a.effect.target && name(a.effect.target.closest('[aria-label],[id],a,button,section,header,footer') || a.effect.target)).filter(Boolean);

  // Hover rules that change the size of something, so the things around it jump.
  const grows = []; const rules = list => { for (const r of list) { if (r.selectorText && r.selectorText.includes(':hover')) { const s = [...r.style].filter(k => /^(padding|margin|height|width|min-|max-|font-size|font-weight|line-height|letter-spacing|border-.*width|inset|top|left|right|bottom|grid|flex|gap)/.test(k));
        const now = document.querySelector(r.selectorText.split(',')[0].replace(/:(hover|focus-visible|focus|active)/g, '') || 'x'); if (s.length && now && s.some(k => css(now).getPropertyValue(k) !== r.style.getPropertyValue(k))) grows.push(`${say(r.selectorText, 50)}: ${s.slice(0, 3).join(', ')}`); }
      if (r.cssRules && r.cssRules.length) try { rules(r.cssRules); } catch {} } };
  let closed = 0; for (const s of document.styleSheets) try { rules(s.cssRules); } catch { closed++; }

  // The shape of each section, to find neighbours built the same way.
  const main = document.querySelector('main') || document.body;
  let parts = [...main.children].filter(e => shown(e) && box(e).height > 120); if (parts.length === 1) parts = [...parts[0].children].filter(e => shown(e) && box(e).height > 120);
  const shape = e => { let most = 1; for (const g of [e, ...all('*', e)]) { const kids = [...g.children].filter(shown).map(box); if (kids.length < 2) continue;
      const row = kids.filter(k => Math.abs(k.top - kids[0].top) < 3 && Math.abs(k.width - kids[0].width) < 3 && k.width > wide * 0.12 && k.height > 60); if (row.length === kids.length || row.length > 2) most = Math.max(most, row.length); }
    const h = e.querySelector('h1,h2,h3'); return (h ? (css(h).textAlign === 'center' ? 'centred head' : 'left head') : 'no head') + ', ' + (most > 1 ? most + ' equal across' : 'no equal row'); };
  const map = parts.slice(0, 20).map(e => ({ head: say((e.querySelector('h1,h2,h3') || e).innerText, 40), height: Math.round(box(e).height), ...full(box(e).top, box(e).height), shape: shape(e) }));
  // Where the first words of each section start. A section set in from the edge that most share is worth a look.
  const starts = parts.map(e => { const own = lines.filter(l => e.contains(l.e) && !/center|right|end/.test(css(l.e).textAlign)); if (!own.length) return null; return [Math.round(Math.min(...own.map(l => l.left))), say((e.querySelector('h1,h2,h3') || e).innerText, 40)]; }).filter(Boolean);
  const often = {}; starts.forEach(([x]) => { const k = Object.keys(often).find(q => Math.abs(q - x) < 5) ?? x; often[k] = (often[k] || 0) + 1; });
  const common = +(Object.entries(often).sort((a, b) => b[1] - a[1])[0] || [0])[0], out_of_line = often[common] > 2 ? starts.filter(([x]) => Math.abs(x - common) >= 5).map(([x, t]) => `${x - common > 0 ? '+' : ''}${x - common}px: ${t}`) : [];
  const labels = all('h1,h2').filter(shown).filter(h => { const p = h.previousElementSibling; if (!p || !shown(p) || /^h\d$/i.test(p.tagName)) return false; const s = css(p), t = say(p.innerText, 80);
    return t && t.length < 40 && size(p) <= 15 && (s.textTransform === 'uppercase' || t === t.toUpperCase() || parseFloat(s.letterSpacing) > 0.5); });

  // Italics that look exactly like the upright letters: the wrong font file, or none.
  const slanted = [...holders.keys()].filter(e => css(e).fontStyle !== 'normal' && /[a-z]/i.test(e.innerText)), ink = (e, style) => { const c = document.createElement('canvas'); c.width = 400; c.height = 80; const d = c.getContext('2d', { willReadFrequently: true }), s = css(e);
    d.font = `${style} ${s.fontWeight} 40px ${s.fontFamily}`; d.fillText(say(e.innerText, 16), 4, 56); return d.getImageData(0, 0, 400, 80).data.join(); };
  const upright = slanted.filter(e => ink(e, 'normal') === ink(e, 'italic')).map(name);

  // The space between a head and the text next to it. One that differs from the others of its level is worth a look.
  const gap = (a, b) => { const x = lines.filter(l => a.contains(l.e)).map(l => l.bottom), y = lines.filter(l => b.contains(l.e)).map(l => l.top); return x.length && y.length ? Math.round(Math.min(...y) - Math.max(...x)) : null; }, gaps = [];
  for (const q of ['h1', 'h2', 'h3']) for (const [side, word] of [['previousElementSibling', 'above'], ['nextElementSibling', 'below']]) {
    const a = all(q).filter(h => shown(h) && h[side] && shown(h[side])).map(h => [h, word === 'above' ? gap(h[side], h) : gap(h, h[side])]).filter(([, g]) => g !== null && g > -6 && g < 400), s = a.map(([, g]) => g).sort((x, y) => x - y), mid = s[Math.floor(s.length / 2)];
    a.forEach(([h, g]) => { if (g < size(h) * 0.35 || (a.length > 2 && Math.abs(g - mid) > Math.max(10, mid * 0.5))) gaps.push(`${g}px ${word}${a.length > 2 ? ', others ' + mid + 'px' : ''}: ${name(h)}`); }); }

  // What the keyboard user sees: focus each control and look for any change of line, shadow or colour. The browser shows focus to a script only after a real press of Tab.
  const looks = e => [[e], [e, '::before'], [e, '::after'], [e.parentElement], [e.parentElement?.parentElement], [e.parentElement?.parentElement?.parentElement], [e.nextElementSibling]].filter(x => x[0]).map(([x, part]) => { const s = getComputedStyle(x, part); return [s.outlineStyle === 'none' ? '' : s.outlineStyle + s.outlineWidth + s.outlineColor, s.boxShadow, s.borderColor, s.borderWidth, s.backgroundColor, s.color, s.textDecorationLine].join('|'); }).join('/');
  const still = document.createElement('style'); still.textContent = '*,*::before,*::after{transition:none!important}'; document.head.append(still);
  const noRing = [], rings = {}, had = document.activeElement; let seen = 0;
  const stopsHere = all('a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex="0"]').filter(x => shown(x) && !x.disabled).slice(0, 80), before = new Map(stopsHere.map(e => [e, looks(e)]));
  for (const e of [...stopsHere.slice(1), ...stopsHere.slice(0, 1)]) { if (e === had && stopsHere.length > 1) { (e === stopsHere[0] ? stopsHere[1] : stopsHere[0]).focus({ preventScroll: true }); before.set(e, looks(e)); } e.focus({ preventScroll: true, focusVisible: true }); if (!e.matches(':focus-visible')) continue; seen++;
    if (looks(e) === before.get(e)) noRing.push(name(e)); else { const s = css(e); (rings[s.outlineStyle === 'none' ? 'no outline, other change' : `${s.outlineWidth} ${s.outlineStyle} ${s.outlineColor}`] ||= []).push(name(e)); } }
  still.remove(); scrollTo({ top: 0, behavior: 'instant' });

  return window.measured = {
    address: location.href, screen: `${wide}x${tall}`, page_height: page, reduced_motion: matchMedia('(prefers-reduced-motion: reduce)').matches,
    broken: { sideways_scroll: slides ? { page_width: root.scrollWidth, causes: list(beyond.map(name), 5) } : false, text_over_text: list(hits), picture_edge_over_text: list(drawn_on, 6), text_cut_off: list(cut.map(name)), text_never_shown: missed && unseen.length ? `UNVERIFIED, the browser drew too few pictures. Check these in a screenshot: ${list(unseen.map(name)).join('; ')}` : list(unseen.map(name)),
      squeezed_to_nothing: list(gone.map(e => name(e) + ' in ' + name(e.parentElement)), 6), fixed_over_page: list(covers.map(name)), broken_images: all('img').filter(i => i.complete && i.currentSrc && !i.naturalWidth).length },
    layout: { thin_screens: screens.filter(s => s.filled < 10 || (wide >= 1000 && s.width < 55)), thin_sections: map.filter(m => m.filled < 8 || (wide >= 1000 && m.width < 55)).map(m => m.head), starts_out_of_line: list(out_of_line), screens, sections: map, neighbours_alike: map.filter((m, i) => i && m.shape === map[i - 1].shape && !m.shape.endsWith('no equal row')).map(m => m.head) },
    type: { h1, h2, h3, body, weak_steps: weak, odd_heads: list(odd), line_height: list(tight, 6), faces: [...faces], weights: [...weights], different_sizes: sizes.size, smallest: Math.min(...sizes), italics_look_upright: list(upright), head_gaps: list(gaps),
      lines_too_long: list(long.map(([n, , e]) => `${n} letters a line: ${name(e)}`), 5), small_label_above_head: labels.length },
    colour: { faint_text: Object.fromEntries(Object.entries(faint).slice(0, 8).map(([k, v]) => [k, list(v, 2)])), not_measured: unsure, button_fills: Object.fromEntries(Object.entries(fills).slice(0, 8).map(([k, v]) => [k, list(v, 3)])) },
    controls: { keyboard_focus: seen ? { no_visible_change: list(noRing), styles: Object.fromEntries(Object.entries(rings).slice(0, 6).map(([k, v]) => [k, k.startsWith('no outline') ? list(v) : `${v.length}, such as ${v[0]}`])) } : 'UNVERIFIED: press Tab once, then run measurePage() again', changes_size_on_hover: list(grows, 6), style_files_not_readable: closed, label_on_two_lines: list(press.filter(e => own(e) && say(e.innerText).length < 40 && !e.querySelector('h1,h2,h3,h4,p,img') && rows(e) > 1).map(name)),
      under_44px_tall: wide <= 500 ? list(press.filter(e => own(e) && box(e).height < 44).map(e => `${Math.round(box(e).height)}px ${name(e)}`)) : 'measured on phones only' },
    motion: { never_stops: list(endless), slow_controls: list(press.filter(e => secs(css(e).transitionDuration)).map(name), 5), animates_everything: press.filter(e => css(e).transitionProperty === 'all' && parseFloat(css(e).transitionDuration) > 0).length },
  };
})()

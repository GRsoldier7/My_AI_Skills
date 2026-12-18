/* frame-film: a film cut into pictures and played by the page's own scroll.
 * No library. No eval, no blob video, so it fits a strict content rule:
 * needs only connect-src 'self' and script-src for this file.
 *
 * HTML (complete and readable without this script):
 *   <section class="film">
 *     <div class="film-stage">
 *       <img class="film-poster" src="/film/still.webp" width="1600" height="900" alt="...">
 *       <canvas class="film-canvas" aria-hidden="true"></canvas>
 *       <div class="film-beat" data-from="0" data-to="0.3">...</div>
 *     </div>
 *   </section>
 * JS: const stop = mountFrameFilm(section, { count: 120, url: (i, small) => `/film/${small ? 's' : 'l'}/${i}.webp` });
 *     Call stop() on unmount.
 */
export function mountFrameFilm(section, opts) {
  const { count, url, screens = 3, windowSize = 6, anchors = 8, parallel = 6, focusX = 0.5, focusY = 0.5, onFrame } = opts;
  const stage = section.querySelector('.film-stage');
  const canvas = section.querySelector('.film-canvas');
  const beats = [...section.querySelectorAll('[data-from]')];
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const saveData = !!(navigator.connection && navigator.connection.saveData);
  const ctx = canvas && canvas.getContext('2d', { alpha: false });
  if (!stage || !ctx || still.matches || saveData || !('createImageBitmap' in window)) return () => {};

  const small = matchMedia('(max-width: 760px)').matches;
  const ac = new AbortController();
  const blobs = new Array(count).fill(null);   // compressed, cheap to keep
  const decoded = new Map();                   // few full pictures, expensive
  const decoding = new Set();
  const gap = Math.max(1, Math.round((count - 1) / anchors));
  const isAnchor = (i) => i % gap === 0 || i === count - 1; // always kept ready, so a fast flick never shows a far-off picture
  let dead = false, raf = 0, want = 0, drawn = -1, drawnW = 0, active = 0, started = false;

  section.classList.add('film-on');
  section.style.setProperty('--film-screens', String(screens));

  // First, last, then ever finer gaps: the whole film is usable early, and gets smoother.
  const queue = [];
  const seen = new Set();
  const add = (i) => { if (i >= 0 && i < count && !seen.has(i)) { seen.add(i); queue.push(i); } };
  add(0); add(count - 1);
  for (let step = 2 ** Math.ceil(Math.log2(count)); step >= 1; step /= 2) for (let i = 0; i < count; i += step) add(i);

  function pump() {
    while (!dead && active < parallel && queue.length) {
      const i = queue.shift();
      active++;
      fetch(url(i, small), { signal: ac.signal })
        .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.blob(); })
        .then((b) => { blobs[i] = b; schedule(); })
        .catch(() => {})                        // a missing picture is bridged by its neighbour
        .finally(() => { active--; pump(); });
    }
  }
  function nearest(i, has) {
    for (let d = 0; d < count; d++) { if (has(i - d)) return i - d; if (has(i + d)) return i + d; }
    return -1;
  }
  function decode(i) {
    if (decoded.has(i) || decoding.has(i) || !blobs[i] || decoding.size >= 4) return;
    decoding.add(i);
    createImageBitmap(blobs[i]).then((bmp) => {
      if (dead) { bmp.close(); return; }
      decoding.delete(i);
      decoded.set(i, bmp);
      schedule();
    }).catch(() => { blobs[i] = null; }).finally(() => decoding.delete(i));
  }
  function trim() {                             // keep memory flat whatever the film length
    for (const [i, bmp] of decoded) if (Math.abs(i - want) > windowSize && i !== drawn && !isAnchor(i)) { bmp.close(); decoded.delete(i); }
  }
  function progress() {
    const r = section.getBoundingClientRect();
    const run = r.height - stage.offsetHeight;
    return run > 0 ? Math.min(1, Math.max(0, -r.top / run)) : 0;
  }
  function paint() {
    raf = 0;
    if (dead) return;
    const p = progress();
    want = Math.round(p * (count - 1));
    for (const b of beats) b.toggleAttribute('data-on', p >= +b.dataset.from && p <= +b.dataset.to);
    const best = nearest(want, (i) => !!blobs[i]);
    if (best >= 0) decode(best);
    for (let d = 1; d <= 3; d++) { decode(want + d); decode(want - d); }
    for (let i = 0; i < count; i++) if (isAnchor(i)) decode(i);
    const i = nearest(want, (k) => decoded.has(k));
    const dpr = Math.min(devicePixelRatio || 1, small ? 2 : 1.5);
    const w = Math.round(canvas.clientWidth * dpr), h = Math.round(canvas.clientHeight * dpr);
    if (i >= 0 && w && h && (i !== drawn || w !== drawnW || canvas.height !== h)) {
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
      const bmp = decoded.get(i);
      const s = Math.max(w / bmp.width, h / bmp.height);
      ctx.drawImage(bmp, (w - bmp.width * s) * focusX, (h - bmp.height * s) * focusY, bmp.width * s, bmp.height * s);
      drawn = i; drawnW = w;
      section.classList.add('film-ready');      // only now may CSS hide the still
      if (onFrame) onFrame(i, p);
    }
    trim();
  }
  function schedule() { if (!raf && !dead) raf = requestAnimationFrame(paint); }

  const near = new IntersectionObserver((es) => {
    if (!started && es.some((e) => e.isIntersecting)) { started = true; pump(); }
  }, { rootMargin: '100% 0px' });
  near.observe(section);
  const ro = new ResizeObserver(schedule);
  ro.observe(stage);
  addEventListener('scroll', schedule, { passive: true });
  const toBeat = (e) => {                       // Tab to a button in another scene: the film goes there
    const b = e.target.closest('[data-from]');
    if (!b || b.hasAttribute('data-on')) return;
    const r = section.getBoundingClientRect();
    scrollTo({ top: scrollY + r.top + (r.height - stage.offsetHeight) * (+b.dataset.from + +b.dataset.to) / 2, behavior: 'instant' });
  };
  section.addEventListener('focusin', toBeat);
  const stop = () => {
    if (dead) return;
    dead = true;
    ac.abort(); near.disconnect(); ro.disconnect(); cancelAnimationFrame(raf);
    removeEventListener('scroll', schedule); section.removeEventListener('focusin', toBeat); still.removeEventListener('change', stop);
    for (const bmp of decoded.values()) bmp.close();
    decoded.clear();
    section.classList.remove('film-on', 'film-ready');
    for (const b of beats) b.removeAttribute('data-on');
  };
  still.addEventListener('change', stop);       // reduced motion switched on mid-visit
  schedule();
  return stop;
}

// ALTĀR — motion and interactions. GSAP + ScrollTrigger + SplitText for choreography, Lenis for smooth scroll.
// Every page is complete without this file: animations only start from states that GSAP sets itself.
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const root = document.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const G = window.gsap;
  const motion = !!(G && window.ScrollTrigger) && !reduce;
  if (G) G.registerPlugin(...[window.ScrollTrigger, window.SplitText].filter(Boolean));

  /* ---------------- Smooth scroll (mouse and trackpad only; touch keeps native scrolling) */
  let lenis = null;
  if (motion && fine && window.Lenis) {
    lenis = new Lenis({ lerp: 0.085 });
    lenis.on('scroll', ScrollTrigger.update);
    G.ticker.add((t) => lenis.raf(t * 1000));
    G.ticker.lagSmoothing(0);
  }
  const scrollToEl = (el) => {
    if (lenis) lenis.scrollTo(el, { duration: 1.6 });
    else el.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
  };
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href*="#"]');
    if (!a) return;
    const u = new URL(a.href, location.href);
    if (u.pathname !== location.pathname || !u.hash) return;
    const target = document.getElementById(decodeURIComponent(u.hash.slice(1)));
    if (!target) return;
    e.preventDefault();
    closeMenu();
    scrollToEl(target);
    history.replaceState(null, '', u.hash);
  });

  /* ---------------- Header: transparent at the top, hides going down, returns going up */
  const header = $('.header');
  let lastY = scrollY, hidden = false, menuOpen = false;
  const onScroll = () => {
    const y = scrollY;
    header.classList.toggle('is-solid', y > 40);
    if (!menuOpen) {
      if (y > innerHeight * 0.6 && y > lastY + 4) hidden = true;
      else if (y < lastY - 4 || y < innerHeight * 0.6) hidden = false;
    }
    header.classList.toggle('is-hidden', hidden);
    document.body.classList.toggle('has-header', !hidden);
    lastY = y;
  };
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------------- Menu */
  const menu = $('#menu');
  const openBtn = $('.header .menu-btn');
  function openMenu() {
    menuOpen = true;
    menu.classList.add('is-open');
    openBtn.setAttribute('aria-expanded', 'true');
    lenis?.stop();
    document.body.style.overflow = 'hidden';
    setTimeout(() => $('a', menu)?.focus({ preventScroll: true }), 300);
  }
  function closeMenu() {
    if (!menuOpen) return;
    menuOpen = false;
    menu.classList.remove('is-open');
    openBtn.setAttribute('aria-expanded', 'false');
    lenis?.start();
    document.body.style.overflow = '';
    openBtn.focus({ preventScroll: true });
  }
  openBtn?.addEventListener('click', openMenu);
  menu?.addEventListener('click', (e) => { if (e.target.closest('[data-close], a')) closeMenu(); });
  addEventListener('keydown', (e) => { if (e.key === 'Escape') closeMenu(); });

  /* ---------------- Loader (home, first visit of the session) */
  function intro(done) {
    const loader = $('.loader');
    try { sessionStorage.setItem('altar-seen', '1'); } catch {}
    if (!loader || getComputedStyle(loader).display === 'none' || !motion) { loader?.remove(); done(); return; }
    const letters = $$('path', loader);
    const safety = setTimeout(() => { loader.remove(); done(); }, 4500);
    G.timeline({ onComplete: () => { clearTimeout(safety); loader.remove(); done(); } })
      .from(letters, { yPercent: 120, opacity: 0, duration: 1.1, ease: 'expo.out', stagger: { each: 0.08, from: 'end' } })
      .to('.loader__bar i', { scaleX: 1, duration: 1.1, ease: 'power2.inOut' }, 0)
      .to(loader, { clipPath: 'inset(0 0 100% 0)', duration: 1.1, ease: 'expo.inOut' }, '+=0.1');
  }

  /* ---------------- Scroll-driven frame sequence for the hero film */
  function frameSequence(media) {
    const small = innerWidth < 760 && +media.dataset.framesM > 0;
    const n = +(small ? media.dataset.framesM : media.dataset.framesD);
    const dir = media.dataset.base + (small ? 'mobile/' : 'desktop/');
    const canvas = $('canvas', media);
    const ctx = canvas.getContext('2d', { alpha: false });
    const glow = $('.hero__glow canvas');
    const gctx = glow?.getContext('2d', { alpha: false });
    const frames = new Array(n);
    let want = 0, drawn = -1;
    const nearest = (i) => {
      for (let d = 0; d < n; d++) {
        if (frames[i - d]) return i - d;
        if (frames[i + d]) return i + d;
      }
      return -1;
    };
    const draw = () => {
      const k = nearest(want);
      if (k < 0 || k === drawn) return;
      const im = frames[k];
      if (canvas.width !== im.naturalWidth) { canvas.width = im.naturalWidth; canvas.height = im.naturalHeight; }
      ctx.drawImage(im, 0, 0);
      gctx?.drawImage(im, 0, 0, glow.width, glow.height);
      drawn = k;
    };
    const load = (i) => new Promise((res) => {
      const im = new Image();
      im.src = `${dir}${String(i).padStart(4, '0')}.webp`;
      im.decode().then(() => { frames[i] = im; draw(); }, () => {}).finally(res);
    });
    const order = [], seen = new Set();
    for (const step of [24, 12, 6, 3, 1]) for (let i = 0; i < n; i += step) if (!seen.has(i)) { seen.add(i); order.push(i); }
    let next = 0;
    const worker = async () => { while (next < order.length) await load(order[next++]); };
    for (let k = 0; k < 6; k++) worker();
    return { progress(p) { want = Math.round(p * (n - 1)); draw(); } };
  }

  /* ---------------- Hero: an arch opens onto the city, the logo parts, then the picture settles
     into a glass digital billboard that turns towards you while its film plays with the scroll */
  function hero() {
    const el = $('.hero');
    if (!el) return () => {};
    const media = $('.hero__media', el);
    const seq = media.dataset.framesD ? frameSequence(media) : null;
    if (!motion) { seq?.progress(1); return () => {}; }
    const stage = $('.hero__stage', el);
    const bill = $('.hero__bill', el);
    const mark = $('.hero__mark', el);
    const letters = $$('path', mark); // R, Ā, T, L, A
    const left = letters.slice(2), right = letters.slice(0, 2);
    const glassy = $$('.hero__bezel, .hero__glow, .hero__gloss, .hero__plate', el);
    G.set('.hero__end', { opacity: 1 });
    const mm = G.matchMedia();
    mm.add({ mobile: '(max-width: 47.99rem)', desktop: '(min-width: 48rem)' }, (ctx) => {
      const m = ctx.conditions.mobile;
      const w = innerWidth;
      // px radii so GSAP interpolates one unit end to end
      const arch = m ? { '--t': '24%', '--s': '15%', '--b': '17%', '--r': `${0.36 * w}px`, '--rb': '0px' }
                     : { '--t': '15%', '--s': '36%', '--b': '21%', '--r': `${0.14 * w}px`, '--rb': '0px' };
      const full = { '--t': '0%', '--s': '0%', '--b': '0%', '--r': '0px', '--rb': '0px' };
      const board = m ? { '--t': '13%', '--s': '4%', '--b': '46%', '--r': '16px', '--rb': '16px' }
                      : { '--t': '12%', '--s': '16%', '--b': '26%', '--r': '24px', '--rb': '24px' };
      const title = window.SplitText ? SplitText.create('[data-hero-title]', { type: 'lines', mask: 'lines' }).lines : ['[data-hero-title]'];
      G.set(stage, arch);
      G.set(media, { scale: 1.3 });
      G.set(glassy, { opacity: 0 });
      G.set('.hero__led', { opacity: 0 });
      const tl = G.timeline({ defaults: { ease: 'none' } });
      tl
        // 1 · the arch opens, the logo parts
        .to(stage, { ...full, duration: 1, ease: 'power2.inOut' }, 0)
        .to(media, { scale: 1, duration: 1.1, ease: 'power1.out' }, 0)
        .to(left, { x: -64, opacity: 0, duration: 0.75, stagger: 0.05, ease: 'power2.in' }, 0)
        .to(right, { x: 64, opacity: 0, duration: 0.75, stagger: 0.05, ease: 'power2.in' }, 0)
        .to(mark, { scale: 1.18, duration: 0.75 }, 0)
        .to('.hero__lead', { opacity: 0, y: -24, duration: 0.25 }, 0)
        // 2 · the picture draws back into a billboard and tilts
        .to(stage, { ...board, duration: 1.1, ease: 'power3.inOut' }, 1.15)
        .fromTo(bill, { rotationX: 0, rotationY: 0, z: 0 }, { rotationX: m ? 9 : 7, rotationY: m ? -6 : -13, z: m ? -40 : -120, duration: 1.1, ease: 'power2.inOut' }, 1.15)
        .to(glassy, { opacity: 1, duration: 0.6 }, 1.55)
        .to('.hero__led', { opacity: 0.4, duration: 0.6 }, 1.55)
        // 3 · it turns to face you; light slides across the glass
        .to(bill, { rotationX: 0, rotationY: 0, z: 0, duration: 1.3, ease: 'power2.inOut' }, 2.25)
        .fromTo('.hero__glare', { xPercent: -70 }, { xPercent: 70, duration: 1.6, ease: 'power1.inOut' }, 1.9)
        .from(title, { yPercent: 110, duration: 0.5, stagger: 0.07, ease: 'power3.out' }, 2.45)
        .from('.hero__row', { opacity: 0, y: 30, duration: 0.45 }, 2.7)
        .to({}, { duration: 0.55 });
      const T0 = 0.95, T1 = 3.4; // stretch of the timeline over which the film plays
      ScrollTrigger.create({
        trigger: el, start: 'top top', end: '+=430%', pin: true, scrub: 0.9, animation: tl,
        onUpdate: () => seq?.progress(Math.min(1, Math.max(0, (tl.time() - T0) / (T1 - T0)))),
      });
      return () => { G.set(stage, { clearProps: '--t,--s,--b,--r,--rb' }); };
    });
    // played once the loader has gone
    return () => {
      G.from(mark, { yPercent: 18, opacity: 0, duration: 1.6, ease: 'expo.out' });
      G.from('.hero__screen', { opacity: 0, duration: 1.4, ease: 'power2.out' });
      G.from(['.hero__intro', '.hero__cue'], { opacity: 0, y: 16, duration: 1.2, delay: 0.5, ease: 'expo.out' });
    };
  }

  /* ---------------- Text and image reveals */
  function reveals() {
    if (!motion) return;
    $$('[data-lines]').forEach((el) => {
      if (el.closest('.hero') || !window.SplitText) return;
      SplitText.create(el, {
        type: 'lines', mask: 'lines', autoSplit: true,
        onSplit: (self) => G.from(self.lines, {
          yPercent: 110, duration: 1.3, stagger: 0.09, ease: 'expo.out',
          scrollTrigger: { trigger: el, start: 'top 90%', once: true },
        }),
      });
    });
    $$('[data-words]').forEach((el) => {
      if (!window.SplitText) return;
      const words = SplitText.create(el, { type: 'words' }).words;
      G.fromTo(words, { opacity: 0.14 }, {
        opacity: 1, stagger: 0.12, ease: 'none',
        scrollTrigger: { trigger: el, start: 'top 82%', end: 'bottom 48%', scrub: true },
      });
    });
    $$('[data-fade]').forEach((el) => G.from(el, {
      y: 36, opacity: 0, duration: 1.2, ease: 'expo.out',
      scrollTrigger: { trigger: el, start: 'top 92%', once: true },
    }));
    $$('[data-reveal-img]').forEach((el) => {
      const pic = $('img', el);
      G.timeline({ scrollTrigger: { trigger: el, start: 'top 88%', once: true } })
        .from(el, { clipPath: 'inset(100% 0% 0% 0%)', duration: 1.5, ease: 'expo.inOut' })
        .from(pic, { scale: 1.35, duration: 1.8, ease: 'expo.out' }, 0);
    });
  }

  /* ---------------- Parallax: images drift inside their frames, editorial columns at different speeds */
  function parallax() {
    if (!motion) return;
    $$('[data-parallax]').forEach((el) => {
      const inner = el.matches('.cover__media, .art-hero__media, .next__media') ? el : $('img', el);
      const amount = el.matches('.story__media') ? 7 : 9;
      G.fromTo(inner, { yPercent: -amount }, {
        yPercent: amount, ease: 'none',
        scrollTrigger: { trigger: el.parentElement, start: 'top bottom', end: 'bottom top', scrub: true },
      });
    });
    G.matchMedia().add('(min-width: 48rem)', () => {
      $$('[data-speed]').forEach((el) => {
        const s = parseFloat(el.dataset.speed);
        if (!s) return;
        G.fromTo(el, { y: s * 160 }, { y: -s * 160, ease: 'none', scrollTrigger: { trigger: el, start: 'top bottom', end: 'bottom top', scrub: true } });
      });
    });
  }

  /* ---------------- Ten worlds: vertical scroll drives a horizontal gallery */
  function worlds() {
    const sec = $('.worlds');
    if (!sec || !motion) return;
    const track = $('.worlds__track', sec);
    const now = $('[data-world-now]', sec);
    const items = $$('.world', sec);
    sec.classList.add('is-pinned');
    const dist = () => Math.max(0, track.scrollWidth - innerWidth);
    const tween = G.to(track, {
      x: () => -dist(), ease: 'none',
      scrollTrigger: {
        trigger: sec, start: 'top top', end: () => '+=' + dist(), pin: true, scrub: 0.7, invalidateOnRefresh: true,
        onUpdate: (s) => { now.textContent = String(Math.min(items.length, Math.round(s.progress * (items.length - 1)) + 1)).padStart(2, '0'); },
      },
    });
    $$('.world__img', sec).forEach((im) => G.fromTo(im, { xPercent: 7 }, {
      xPercent: -7, ease: 'none',
      scrollTrigger: { trigger: im.parentElement, containerAnimation: tween, start: 'left right', end: 'right left', scrub: true },
    }));
  }

  /* ---------------- ALTĀR TV: the frame opens up as it arrives, film plays only while visible */
  function tv() {
    const frame = $('[data-tv]');
    if (!frame) return;
    const video = $('video', frame);
    const btn = $('.tv__toggle', frame);
    let paused = reduce;
    const sync = (visible) => {
      frame.classList.toggle('is-paused', paused);
      btn.setAttribute('aria-pressed', String(paused));
      btn.setAttribute('aria-label', paused ? 'Play the film' : 'Pause the film');
      if (video) (visible && !paused ? video.play().catch(() => {}) : video.pause());
    };
    let visible = false;
    new IntersectionObserver(([en]) => { visible = en.isIntersecting; sync(visible); }, { threshold: 0.2 }).observe(frame);
    btn.addEventListener('click', () => { paused = !paused; sync(visible); });
    sync(false);
    if (motion) {
      G.fromTo(frame, { clipPath: 'inset(7% 8% 7% 8% round 1.5rem)' }, {
        clipPath: 'inset(0% 0% 0% 0% round 0rem)', ease: 'none',
        scrollTrigger: { trigger: frame, start: 'top 95%', end: 'top 10%', scrub: true },
      });
      G.from('.tv__name', { yPercent: 40, opacity: 0, duration: 1.4, ease: 'expo.out', scrollTrigger: { trigger: frame, start: 'top 40%', once: true } });
    }
  }

  /* ---------------- Magazine: the issue turns towards you; follows the mouse on desktop */
  function magazine() {
    const issue = $('.issue');
    if (!issue || !motion) return;
    G.fromTo(issue, { rotateY: -32, rotateX: 10, rotateZ: -4, scale: 0.9 }, {
      rotateY: 8, rotateX: 0, rotateZ: 0, scale: 1, ease: 'none',
      scrollTrigger: { trigger: '.mag', start: 'top bottom', end: 'center 45%', scrub: true },
    });
    if (fine) {
      const tilt = $('.tilt');
      const rx = G.quickTo(tilt, 'rotationX', { duration: 0.8, ease: 'power3' });
      const ry = G.quickTo(tilt, 'rotationY', { duration: 0.8, ease: 'power3' });
      G.set(tilt, { transformPerspective: 1400 });
      const stage = $('.mag');
      stage.addEventListener('pointermove', (e) => {
        const r = stage.getBoundingClientRect();
        ry(((e.clientX - r.left) / r.width - 0.5) * 16);
        rx(-((e.clientY - r.top) / r.height - 0.5) * 12);
      });
      stage.addEventListener('pointerleave', () => { rx(0); ry(0); });
    }
  }

  /* ---------------- Rails: drag to scroll on desktop, pictures slide inside their frames */
  function rails() {
    $$('[data-rail]').forEach((rail) => {
      const pics = $$('.poster__media img', rail);
      const shift = () => {
        const w = innerWidth;
        pics.forEach((im) => {
          const r = im.parentElement.getBoundingClientRect();
          const p = (r.left + r.width / 2 - w / 2) / w;
          im.style.transform = `translate3d(${(-p * 8).toFixed(2)}%,0,0)`;
        });
      };
      if (!reduce) { rail.addEventListener('scroll', () => requestAnimationFrame(shift), { passive: true }); shift(); }
      if (!fine) return;
      let down = false, x0 = 0, s0 = 0, moved = false;
      rail.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse') return; down = true; moved = false; x0 = e.clientX; s0 = rail.scrollLeft; });
      addEventListener('pointermove', (e) => {
        if (!down) return;
        const dx = e.clientX - x0;
        if (Math.abs(dx) > 4) { moved = true; rail.classList.add('is-dragging'); }
        rail.scrollLeft = s0 - dx;
      });
      addEventListener('pointerup', () => {
        if (!down) return;
        down = false;
        rail.classList.remove('is-dragging');
        if (moved) rail.addEventListener('click', (ev) => ev.preventDefault(), { once: true, capture: true });
      });
    });
  }

  /* ---------------- Rolling names: speed up with the scroll */
  function rolls() {
    const list = $$('.roll');
    if (!list.length || reduce) return;
    let boost = 0, lastS = scrollY;
    const state = list.map((el, i) => ({ el, x: 0, dir: i % 2 ? 1 : -1, w: 0, on: false }));
    state.forEach((s) => new IntersectionObserver(([en]) => { s.on = en.isIntersecting; }).observe(s.el));
    const measure = () => state.forEach((s) => { s.w = s.el.firstElementChild.offsetWidth; });
    measure();
    addEventListener('resize', measure);
    document.fonts?.ready.then(measure);
    const tick = () => {
      const y = scrollY;
      boost = boost * 0.9 + Math.min(40, Math.abs(y - lastS)) * 0.1;
      lastS = y;
      state.forEach((s) => {
        if (!s.on || !s.w) return;
        s.x += s.dir * (0.55 + boost * 0.6);
        if (s.x <= -s.w) s.x += s.w;
        if (s.x > 0) s.x -= s.w;
        s.el.style.transform = `translate3d(${s.x.toFixed(1)}px,0,0)`;
      });
    };
    if (G) G.ticker.add(tick);
    else (function loop() { tick(); requestAnimationFrame(loop); })();
  }

  /* ---------------- Footer wordmark rises into place */
  function footerMark() {
    const m = $('.footer__mark svg');
    if (!m || !motion) return;
    G.from(m, { yPercent: 70, ease: 'none', scrollTrigger: { trigger: '.footer__mark', start: 'top bottom', end: 'bottom bottom', scrub: true } });
  }

  /* ---------------- Cursor with labels (Read, View, Drag, Next) */
  function cursor() {
    if (!fine || reduce || !G) return;
    const c = $('.cursor');
    const label = $('span', c);
    root.classList.add('has-cursor');
    const x = G.quickTo(c, 'x', { duration: 0.45, ease: 'power3' });
    const y = G.quickTo(c, 'y', { duration: 0.45, ease: 'power3' });
    addEventListener('pointermove', (e) => { x(e.clientX); y(e.clientY); }, { passive: true });
    document.addEventListener('pointerover', (e) => {
      const t = e.target.closest('[data-cursor]');
      c.classList.toggle('is-label', !!t);
      if (t) label.textContent = t.dataset.cursor;
    });
    document.addEventListener('pointerleave', () => c.classList.add('is-hidden'));
    document.addEventListener('pointerenter', () => c.classList.remove('is-hidden'));
  }

  /* ---------------- Story index: the picture follows the pointer over each title */
  function peek() {
    const list = $('[data-peek]');
    const box = $('.peek');
    if (!list || !box || !fine || !G || innerWidth < 960) return;
    const im = $('img', box);
    const x = G.quickTo(box, 'x', { duration: 0.7, ease: 'power3' });
    const y = G.quickTo(box, 'y', { duration: 0.7, ease: 'power3' });
    list.addEventListener('pointermove', (e) => { x(e.clientX + 32); y(e.clientY - box.offsetHeight / 2); });
    list.addEventListener('pointerover', (e) => {
      const row = e.target.closest('.row');
      if (!row) return;
      if (!im.src.endsWith(row.dataset.img)) im.src = row.dataset.img;
      box.classList.add('is-on');
    });
    list.addEventListener('pointerleave', () => box.classList.remove('is-on'));
  }

  /* ---------------- Filterable lists (stories, locations) */
  function filters() {
    $$('[data-filterable]').forEach((rootEl) => {
      const items = $$('[data-tags]', rootEl);
      const buttons = $$('.filter', rootEl);
      const inputs = $$('input[type="search"]', rootEl);
      const empty = $('.empty', rootEl);
      const count = $('[data-count]', rootEl);
      const param = rootEl.dataset.filterable;
      let active = new URLSearchParams(location.search).get(param) || '';
      if (!buttons.some((b) => b.dataset.value === active)) active = '';
      let q = '';
      const apply = () => {
        let shown = 0;
        items.forEach((el) => {
          const ok = (!active || el.dataset.tags.split(' ').includes(active)) && (!q || el.dataset.text.includes(q));
          el.hidden = !ok;
          if (ok) shown++;
        });
        buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.value === active)));
        if (empty) empty.hidden = shown > 0;
        if (count) count.textContent = shown;
        if (window.ScrollTrigger) ScrollTrigger.refresh();
      };
      buttons.forEach((b) => b.addEventListener('click', () => {
        active = b.dataset.value;
        const u = new URL(location.href);
        active ? u.searchParams.set(param, active) : u.searchParams.delete(param);
        history.replaceState(null, '', u);
        apply();
        b.scrollIntoView({ inline: 'center', block: 'nearest', behavior: reduce ? 'auto' : 'smooth' });
      }));
      inputs.forEach((inp) => inp.addEventListener('input', () => {
        q = inp.value.trim().toLowerCase();
        inputs.forEach((o) => { if (o !== inp) o.value = inp.value; });
        apply();
      }));
      apply();
      $('.filter[aria-pressed="true"]', rootEl)?.scrollIntoView({ inline: 'center', block: 'nearest' });
    });
  }

  /* ---------------- Forms: set data-endpoint (Formspree, Mailchimp…) to send for real */
  function forms() {
    $$('form[data-form]').forEach((form) => {
      const status = form.querySelector('.form__status') || form.parentElement.querySelector('.form__status');
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const endpoint = form.dataset.endpoint;
        if (!endpoint) { status.textContent = 'Preview site: this form is not connected yet, so nothing was sent.'; return; }
        const btn = form.querySelector('button[type="submit"]');
        btn.disabled = true;
        status.textContent = 'Sending…';
        try {
          const res = await fetch(endpoint, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } });
          if (!res.ok) throw new Error(res.status);
          form.reset();
          status.textContent = form.dataset.success;
        } catch {
          status.textContent = 'That did not go through. Please try again in a moment.';
        } finally { btn.disabled = false; }
      });
    });
  }

  /* ---------------- Article: reading progress and share */
  function article() {
    const bar = $('.progress');
    const prose = $('.prose');
    if (bar && prose) {
      const update = () => {
        const r = prose.getBoundingClientRect();
        bar.style.transform = `scaleX(${Math.min(1, Math.max(0, -r.top / Math.max(1, r.height - innerHeight * 0.5)))})`;
      };
      addEventListener('scroll', update, { passive: true });
      update();
    }
    $$('[data-share]').forEach((btn) => {
      const label = $('span', btn);
      btn.addEventListener('click', async () => {
        const data = { title: document.title, url: location.href };
        try {
          if (navigator.share && !fine) return await navigator.share(data);
          await navigator.clipboard.writeText(data.url);
          label.textContent = 'Link copied';
          setTimeout(() => (label.textContent = 'Share'), 2200);
        } catch {}
      });
    });
  }

  /* ---------------- Boot */
  filters(); forms(); article(); rails(); cursor(); peek();
  const start = () => {
    const playHero = hero();
    reveals(); parallax(); worlds(); tv(); magazine(); rolls(); footerMark();
    intro(() => {
      playHero();
      if (window.ScrollTrigger) ScrollTrigger.refresh();
    });
  };
  // split text once the fonts are in, so line breaks are measured on the real typeface
  if (motion && document.fonts) Promise.race([document.fonts.ready, new Promise((r) => setTimeout(r, 1500))]).then(start);
  else start();
  addEventListener('load', () => window.ScrollTrigger && ScrollTrigger.refresh());
})();

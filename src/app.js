// ALTĀR — small, dependency-free interactions. Every page works without this file.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* Header turns solid once the page scrolls */
const header = $('.header');
if (header) {
  const onScroll = () => header.classList.toggle('is-solid', scrollY > 24);
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();
}

/* Full-screen menu */
const menu = $('#menu');
if (menu) {
  $('.burger')?.addEventListener('click', () => menu.showModal());
  menu.addEventListener('click', (e) => {
    if (e.target.closest('[data-close], a')) menu.close();
  });
}

/* Hero slideshow: auto-advances like a set of stories, pauses on hover, focus and hidden tabs */
const hero = $('[data-hero]');
if (hero) {
  const slides = $$('.slide', hero);
  const tabs = $$('.hero__tab', hero);
  const TIME = 7000;
  let index = 0, timer = null, startedAt = 0, remaining = TIME;
  hero.style.setProperty('--slide-time', TIME + 'ms');

  const show = (i) => {
    index = (i + slides.length) % slides.length;
    slides.forEach((s, n) => {
      s.classList.toggle('is-active', n === index);
      s.inert = n !== index;
    });
    tabs.forEach((t, n) => {
      t.classList.remove('is-active');
      t.classList.toggle('is-done', n < index);
      t.setAttribute('aria-current', n === index ? 'true' : 'false');
    });
    void hero.offsetWidth; // restart the progress animation
    tabs[index].classList.add('is-active');
    remaining = TIME;
    play();
  };
  const play = () => {
    clearTimeout(timer);
    if (reduceMotion) return;
    hero.classList.remove('is-paused');
    startedAt = performance.now();
    timer = setTimeout(() => show(index + 1), remaining);
  };
  const pause = () => {
    if (hero.classList.contains('is-paused') || reduceMotion) return;
    clearTimeout(timer);
    remaining = Math.max(400, remaining - (performance.now() - startedAt));
    hero.classList.add('is-paused');
  };

  tabs.forEach((t, n) => t.addEventListener('click', () => show(n)));
  if (matchMedia('(hover: hover)').matches) {
    hero.addEventListener('mouseenter', pause);
    hero.addEventListener('mouseleave', play);
  }
  hero.addEventListener('focusin', pause);
  hero.addEventListener('focusout', play);
  document.addEventListener('visibilitychange', () => (document.hidden ? pause() : play()));

  // Swipe between slides on touch screens
  let x0 = null, y0 = null;
  hero.addEventListener('touchstart', (e) => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
  hero.addEventListener('touchend', (e) => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
    if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.5) show(index + (dx < 0 ? 1 : -1));
    x0 = null;
  }, { passive: true });

  show(0);
}

/* Rails: arrow buttons scroll by one card */
$$('[data-rail-btn]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const rail = document.getElementById(btn.dataset.railBtn);
    const step = (rail.firstElementChild?.offsetWidth || 300) + 16;
    rail.scrollBy({ left: step * 2 * Number(btn.dataset.dir), behavior: reduceMotion ? 'auto' : 'smooth' });
  });
});

/* Filterable lists (stories, locations) */
$$('[data-filterable]').forEach((root) => {
  const items = $$('[data-tags]', root);
  const buttons = $$('.filter', root);
  const search = $('input[type="search"]', root);
  const empty = $('.empty', root);
  const count = $('[data-count]', root);
  const param = root.dataset.filterable;
  let active = new URLSearchParams(location.search).get(param) || '';
  if (!buttons.some((b) => b.dataset.value === active)) active = '';

  const apply = () => {
    const q = (search?.value || '').trim().toLowerCase();
    let shown = 0;
    items.forEach((el) => {
      const ok = (!active || el.dataset.tags.split(' ').includes(active)) && (!q || el.dataset.text.includes(q));
      el.hidden = !ok;
      if (ok) shown++;
    });
    buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.value === active)));
    if (empty) empty.hidden = shown > 0;
    if (count) count.textContent = shown;
  };
  buttons.forEach((b) => b.addEventListener('click', () => {
    active = b.dataset.value;
    const url = new URL(location.href);
    active ? url.searchParams.set(param, active) : url.searchParams.delete(param);
    history.replaceState(null, '', url);
    apply();
    b.scrollIntoView({ inline: 'center', block: 'nearest', behavior: reduceMotion ? 'auto' : 'smooth' });
  }));
  search?.addEventListener('input', apply);
  apply();
  $('.filter[aria-pressed="true"]', root)?.scrollIntoView({ inline: 'center', block: 'nearest' });
});

/* Forms: this preview has no backend. Set data-endpoint on a form (Formspree, Mailchimp…) to make it live. */
$$('form[data-form]').forEach((form) => {
  const status = $('.form__status', form);
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const endpoint = form.dataset.endpoint;
    if (!endpoint) {
      status.textContent = 'Preview site: this form is not connected yet, so nothing was sent.';
      return;
    }
    const button = $('button[type="submit"]', form);
    button.disabled = true;
    status.textContent = 'Sending…';
    try {
      const res = await fetch(endpoint, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } });
      if (!res.ok) throw new Error(res.status);
      form.reset();
      status.textContent = form.dataset.success || 'Thank you. We will be in touch.';
    } catch {
      status.textContent = 'That did not go through. Please try again in a moment.';
    } finally {
      button.disabled = false;
    }
  });
});

/* Article: reading progress and share */
const progress = $('.progress');
const prose = $('.prose');
if (progress && prose) {
  const update = () => {
    const r = prose.getBoundingClientRect();
    const p = Math.min(1, Math.max(0, -r.top / Math.max(1, r.height - innerHeight * 0.6)));
    progress.style.scale = `${p} 1`;
  };
  addEventListener('scroll', update, { passive: true });
  update();
}
$$('[data-share]').forEach((btn) => {
  const label = $('span', btn);
  btn.addEventListener('click', async () => {
    const data = { title: document.title, url: location.href };
    try {
      if (navigator.share && matchMedia('(pointer: coarse)').matches) return await navigator.share(data);
      await navigator.clipboard.writeText(data.url);
      label.textContent = 'Link copied';
      setTimeout(() => (label.textContent = 'Share'), 2200);
    } catch { /* share sheet dismissed */ }
  });
});

/* The image of the story you tap grows into the article cover (cross-document view transition) */
document.addEventListener('click', (e) => {
  const link = e.target.closest('a[href*="stories/"]');
  if (!link) return;
  $$('[style*="view-transition-name"]').forEach((el) => (el.style.viewTransitionName = ''));
  const img = link.closest('.card, .poster, .slide')?.querySelector('img');
  if (img) img.style.viewTransitionName = 'story-image';
});
addEventListener('pageshow', () => $$('img[style*="view-transition-name"]').forEach((el) => (el.style.viewTransitionName = '')));

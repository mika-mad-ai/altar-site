#!/usr/bin/env python3
"""Static site generator for ALTĀR. Reads data/*.json + src/*, writes docs/ (served by GitHub Pages).

    python3 build.py
"""
import json, os, shutil, html, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'docs')
SITE_URL = 'https://mika-mad-ai.github.io/altar-site/'
INSTAGRAM = 'https://www.instagram.com/altar.ae/'
PRESENTATION = 'https://drive.google.com/file/d/1S237nkNGhHTCWnBONTTZMgahSIgqGHYC/view'

DATA = json.load(open(os.path.join(ROOT, 'data', 'articles.json')))
PLACES = json.load(open(os.path.join(ROOT, 'data', 'locations.json')))
ARTICLES = DATA['articles']
RUBRICS = DATA['rubrics']
HUES = {'travel': 235, 'art': 335, 'business': 279, 'food': 38, 'the-worlds-best': 88, 'the-uae-style': 160,
        'celebration': 12, 'feels-like-home': 58, 'culture-tradition': 305, 'health': 195}
RUBRIC_NAME = {r['slug']: r['name'] for r in RUBRICS}
LOGO = open(os.path.join(ROOT, 'src', 'logo.svg')).read().replace('<svg ', '<svg aria-hidden="true" ')
e = html.escape

ICON = {
    'arrow': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    'back': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
    'out': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg>',
    'search': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    'share': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg>',
    'tv': '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="9" width="38" height="25" rx="4"/><path d="M17 41h14M21 19.5v7l6.5-3.5z"/></svg>',
    'mag': '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M24 12c-4-3-10-4-17-4v28c7 0 13 1 17 4 4-3 10-4 17-4V8c-7 0-13 1-17 4zM24 12v28"/></svg>',
    'social': '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="7" y="7" width="34" height="34" rx="10"/><circle cx="24" cy="24" r="8"/><path d="M34 14h.01"/></svg>',
}


def fmt_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def img(rec, R, sizes, cls='', alt='', eager=False):
    w, h = rec['w'], rec['h']
    sw = w if max(w, h) <= 720 else round(w * 720 / max(w, h))
    f = f"{R}img/{rec['file']}"
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ''
    return (f'<img{c} src="{f}-s.webp" srcset="{f}-s.webp {sw}w, {f}.webp {w}w" sizes="{sizes}" '
            f'width="{w}" height="{h}" alt="{e(alt)}" {load}>')


def chip(slug, R, solid=False, link=True):
    cls = 'chip chip--solid' if solid else 'chip'
    if link:
        return f'<a class="{cls}" style="--h:{HUES[slug]}" href="{R}stories.html?topic={slug}">{e(RUBRIC_NAME[slug])}</a>'
    return f'<span class="{cls}" style="--h:{HUES[slug]}">{e(RUBRIC_NAME[slug])}</span>'


def story_url(a, R):
    return f"{R}stories/{a['slug']}.html"


def meta_line(a):
    return f"{fmt_date(a['date'])} · {a['minutes']} min read"


def card(a, R, kind='', sizes='(min-width: 60rem) 25vw, (min-width: 40rem) 45vw, 92vw', text=True, tag='h3'):
    cls = f'card card--{kind}' if kind else 'card'
    chip_in_media = kind != 'row'
    return f'''<article class="{cls}">
  <div class="card__media">{img(a['cover'], R, sizes)}{chip(a['rubrics'][0], R, solid=True, link=False) if chip_in_media else ''}</div>
  <div class="card__body">
    {'' if chip_in_media else chip(a['rubrics'][0], R, link=False)}
    <{tag} class="card__title"><a href="{story_url(a, R)}">{e(a['title'])}</a></{tag}>
    {f'<p class="card__text">{e(a["excerpt"])}</p>' if text and kind != 'row' else ''}
    <p class="card__meta">{meta_line(a)}</p>
  </div>
</article>'''


def poster(a, R):
    return f'''<article class="poster">
  {img(a['cover'], R, '(min-width: 48rem) 19rem, 74vw')}
  {chip(a['rubrics'][0], R, solid=True, link=False)}
  <h3 class="poster__title"><a href="{story_url(a, R)}">{e(a['title'])}</a></h3>
  <p class="poster__meta">{meta_line(a)}</p>
</article>'''


def page(R, title, description, body, current='', over=False, og_image=None, body_class='page'):
    nav = [('stories.html', 'Stories', 'stories'), ('index.html#topics', 'Topics', 'topics'),
           ('locations.html', 'Locations', 'locations'), ('index.html#about', 'About', 'about'),
           ('index.html#contact', 'Contact', 'contact')]
    nav_html = ''.join(f'<a href="{R}{h}"{" aria-current=\"page\"" if k == current else ""}>{n}</a>' for h, n, k in nav)
    menu_main = ''.join(f'<li style="--i:{i}"><a href="{R}{h}">{n}</a></li>' for i, (h, n, k) in enumerate(nav))
    menu_topics = ''.join(chip(r['slug'], R, solid=True) for r in RUBRICS)
    foot_topics = ''.join(f'<li><a href="{R}stories.html?topic={r["slug"]}">{e(r["name"])}</a></li>' for r in RUBRICS)
    og = f'<meta property="og:image" content="{SITE_URL}img/{og_image}.webp">' if og_image else ''
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#1a1247">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:type" content="website">
{og}
<link rel="icon" href="{R}favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&family=Schibsted+Grotesk:wght@400..900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{R}styles.css">
<script src="{R}app.js" type="module"></script>
</head>
<body class="{body_class}">
<a class="sr-only" href="#main">Skip to content</a>
<header class="header{' header--over' if over else ''}">
  <div class="wrap header__in">
    <a class="logo" href="{R}index.html" aria-label="ALTĀR, home">{LOGO}</a>
    <nav class="nav" aria-label="Main">{nav_html}</nav>
    <a class="btn" href="{R}index.html#subscribe">Subscribe</a>
    <button class="burger" type="button" aria-label="Open menu" aria-haspopup="dialog"><span></span></button>
  </div>
</header>
<dialog class="menu" id="menu" aria-label="Menu">
  <div class="menu__top">
    <a class="logo" href="{R}index.html" aria-label="ALTĀR, home">{LOGO}</a>
    <button class="menu__close" type="button" data-close aria-label="Close menu">×</button>
  </div>
  <div class="menu__body">
    <ul class="menu__main">{menu_main}</ul>
    <div><p class="menu__label">Browse by topic</p><div class="menu__topics">{menu_topics}</div></div>
    <a class="btn" href="{R}index.html#subscribe">Subscribe {ICON['arrow']}</a>
  </div>
</dialog>
<main id="main">
{body}
</main>
<footer class="footer{' footer--line' if current == 'home' else ''}">
  <div class="wrap">
    <div class="footer__grid">
      <div class="footer__brand">
        <a class="logo" href="{R}index.html" aria-label="ALTĀR, home">{LOGO}</a>
        <p>The UAE lifestyle platform. Media and inspiration from the Emirates.</p>
      </div>
      <div><h2>Navigate</h2><ul>
        <li><a href="{R}index.html">Home</a></li>
        <li><a href="{R}stories.html">Stories</a></li>
        <li><a href="{R}locations.html">Locations</a></li>
        <li><a href="{R}index.html#about">About ALTĀR</a></li>
        <li><a href="{R}index.html#contact">Get in touch</a></li>
      </ul></div>
      <div><h2>Topics</h2><ul>{foot_topics}</ul></div>
      <div><h2>ALTĀR media group</h2><ul>
        <li><a href="{R}index.html#about">ALTĀR MAG</a></li>
        <li><a href="{R}index.html#about">ALTĀR TV</a></li>
        <li><a href="{INSTAGRAM}" target="_blank" rel="noopener">Instagram</a></li>
      </ul></div>
    </div>
    <div class="footer__base"><span>© {datetime.date.today().year} ALTĀR. All rights reserved.</span><span>Made in the UAE</span></div>
  </div>
</footer>
</body>
</html>
'''


# ------------------------------------------------------------------ home
def build_home():
    R = ''
    used = set()

    def take(pool, n):
        picked = [a for a in pool if a['slug'] not in used][:n]
        used.update(a['slug'] for a in picked)
        return picked

    heroes = take(ARTICLES, 5)
    slides = ''.join(f'''<article class="slide{' is-active' if i == 0 else ''}">
      {img(a['cover'], R, '100vw', cls='slide__img', eager=i == 0)}
      <div class="slide__body">
        {chip(a['rubrics'][0], R, solid=True, link=False)}
        <h2 class="slide__title">{e(a['title'])}</h2>
        <p class="slide__text">{e(a['excerpt'])}</p>
        <a class="btn" href="{story_url(a, R)}">Read the story {ICON['arrow']}</a>
      </div>
    </article>''' for i, a in enumerate(heroes))
    tabs = ''.join(f'<button class="hero__tab" type="button" aria-label="Story {i + 1}: {e(a["title"])}"><i></i><span>{e(a["title"])}</span></button>'
                   for i, a in enumerate(heroes))

    marquee_group = ''.join(f'<a style="--h:{HUES[r["slug"]]}" href="stories.html?topic={r["slug"]}">{e(r["name"])}</a>' for r in RUBRICS)

    latest = take(ARTICLES, 5)
    lead, rows = latest[0], latest[1:]
    rows_html = ''.join(f'<li>{card(a, R, "row", sizes="9rem")}</li>' for a in rows)

    wide = {0, 5}
    topics = ''
    for i, r in enumerate(RUBRICS):
        pool = [a for a in ARTICLES if r['slug'] in a['rubrics']]
        cover = next((a for a in pool if a['slug'] not in used), pool[0])['cover']
        topics += f'''<a class="topic{' topic--wide' if i in wide else ''}" style="--h:{HUES[r['slug']]}" href="stories.html?topic={r['slug']}">
      {img(cover, R, '(min-width: 60rem) 40vw, 92vw')}
      <span class="topic__name">{e(r['name'])}</span>
      <span class="topic__count" aria-label="{len(pool)} stories">{len(pool)}</span>
    </a>'''

    travel = [a for a in ARTICLES if 'travel' in a['rubrics']]
    travel_html = ''.join(poster(a, R) for a in travel)
    used.update(a['slug'] for a in travel)

    home_pool = [a for a in ARTICLES if set(a['rubrics']) & {'feels-like-home', 'the-uae-style'}]
    close = take(home_pool, 8)
    close_html = ''.join(f'<li>{card(a, R)}</li>' for a in close)

    def venue_row(items):
        lis = ''.join(f'<li>{e(p["name"])}<small>{e(p["area"])}</small></li>' for p in items)
        return f'<div class="venues__row"><ul>{lis}</ul><ul aria-hidden="true">{lis}</ul></div>'
    seen, unique = set(), []
    for p in PLACES:
        if p['name'] not in seen:
            seen.add(p['name']); unique.append(p)
    half = len(unique) // 2

    body = f'''
<section class="hero" data-hero aria-roledescription="carousel" aria-label="Latest stories">
  <h1 class="sr-only">ALTĀR — The UAE lifestyle platform</h1>
  {slides}
  <div class="hero__nav">{tabs}</div>
</section>

<nav class="marquee" aria-label="Topics">
  <div class="marquee__track"><div class="marquee__group">{marquee_group}</div><div class="marquee__group" aria-hidden="true">{marquee_group.replace('<a ', '<a tabindex="-1" ')}</div></div>
</nav>

<section class="section">
  <div class="wrap">
    <div class="section__head">
      <h2 class="section__title">Just in</h2>
      <a class="more" href="stories.html">All {len(ARTICLES)} stories {ICON['arrow']}</a>
    </div>
    <div class="latest">
      <div class="reveal">{card(lead, R, 'lead', sizes='(min-width: 60rem) 55vw, 92vw')}</div>
      <ul class="latest__list reveal">{rows_html}</ul>
    </div>
  </div>
</section>

<section class="section section--mist" id="topics">
  <div class="wrap">
    <div class="section__head">
      <div>
        <h2 class="section__title">Ten ways into the Emirates</h2>
        <p class="section__sub">Pick a mood. Every rubric has its own colour, so you always know where you are.</p>
      </div>
    </div>
    <div class="topics">{topics}</div>
  </div>
</section>

<section class="section section--night">
  <div class="wrap">
    <div class="section__head">
      <div>
        <h2 class="section__title">Out of office</h2>
        <p class="section__sub">{len(travel)} escapes, from a mountain road in Hatta to a canal in Venice.</p>
      </div>
      <div class="rail-btns">
        <button type="button" data-rail-btn="rail-travel" data-dir="-1" aria-label="Previous stories">{ICON['back']}</button>
        <button type="button" data-rail-btn="rail-travel" data-dir="1" aria-label="More stories">{ICON['arrow']}</button>
      </div>
    </div>
  </div>
  <div class="rail" id="rail-travel" tabindex="0" role="region" aria-label="Travel stories">{travel_html}</div>
  <div class="wrap" style="margin-top:1.75rem"><a class="more" href="stories.html?topic=travel">All travel stories {ICON['arrow']}</a></div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section__head">
      <div>
        <h2 class="section__title">Life here, up close</h2>
        <p class="section__sub">The malls, marinas, metros and mangroves that make up an ordinary week in the UAE.</p>
      </div>
      <a class="more" href="stories.html?topic=feels-like-home">More like this {ICON['arrow']}</a>
    </div>
    <ul class="grid grid--trim">{close_html}</ul>
  </div>
</section>

<section class="section section--mist" id="about">
  <div class="wrap about">
    <div class="reveal">
      <h2 class="about__lead">ALTĀR reaches the UAE’s active residents in the moments that matter: <em>over meals, on the move,</em> and in the daily rhythm of real life.</h2>
      <p class="about__text">We are the UAE’s multi-channel lifestyle platform. Our ecosystem combines indoor TV, a quarterly magazine and an always-on social media presence, each designed to spark conversation, drive inspiration and deliver actionable results for both our audience and our partners.</p>
      <div class="about__cta">
        <a class="btn btn--violet" href="#contact">Partner with us {ICON['arrow']}</a>
        <a class="btn btn--ghost" href="{PRESENTATION}" target="_blank" rel="noopener">View the presentation {ICON['out']}</a>
      </div>
    </div>
    <ul class="channels reveal">
      <li class="channel" style="--h:279">{ICON['tv']}<h3 class="channel__name">ALTĀR TV</h3><p class="channel__text">Indoor TV, playing in venues across the city.</p></li>
      <li class="channel" style="--h:38">{ICON['mag']}<h3 class="channel__name">ALTĀR MAG</h3><p class="channel__text">The quarterly magazine, in print.</p></li>
      <li class="channel" style="--h:335">{ICON['social']}<h3 class="channel__name">ALTĀR Social</h3><p class="channel__text">Always on. <a href="{INSTAGRAM}" target="_blank" rel="noopener"><u>@altar.ae</u></a> on Instagram.</p></li>
    </ul>
  </div>
</section>

<section class="venues" aria-labelledby="venues-title">
  <div class="wrap"><h2 class="venues__title" id="venues-title">Find ALTĀR in {len(PLACES)} places around Dubai</h2></div>
  <div class="venues__rows" aria-hidden="true">{venue_row(unique[:half])}{venue_row(unique[half:])}</div>
  <div class="wrap"><a class="btn btn--white" href="locations.html">See every location {ICON['arrow']}</a></div>
</section>

<section class="section" id="subscribe">
  <div class="wrap">
    <div class="signup reveal">
      <div>
        <h2 class="signup__title">New stories, straight to your inbox</h2>
        <p class="signup__text">Leave your email and we will let you know when new articles and magazine issues are out.</p>
      </div>
      <form class="signup__form" data-form data-endpoint="" data-success="You are on the list. Thank you!">
        <label class="sr-only" for="signup-email">Your email</label>
        <input id="signup-email" type="email" name="email" placeholder="Your email" autocomplete="email" required>
        <button class="btn" type="submit">Subscribe {ICON['arrow']}</button>
        <p class="form__status" role="status" aria-live="polite"></p>
      </form>
    </div>
  </div>
</section>

<section class="section section--night" id="contact">
  <div class="wrap contact">
    <div>
      <h2 class="contact__title">Get in touch</h2>
      <p class="contact__text">For media collaborations, advertising opportunities or partnership inquiries, tell us a little about you and we will come back to you.</p>
    </div>
    <form class="form" data-form data-endpoint="" data-success="Thank you. We will be in touch shortly.">
      <div class="field"><label for="c-name">Full name</label><input id="c-name" name="name" autocomplete="name" required></div>
      <div class="form__pair">
        <div class="field"><label for="c-email">Email</label><input id="c-email" type="email" name="email" autocomplete="email" required></div>
        <div class="field"><label for="c-phone">Phone</label><input id="c-phone" type="tel" name="phone" autocomplete="tel" placeholder="+971"></div>
      </div>
      <div class="field"><label for="c-msg">Message (optional)</label><textarea id="c-msg" name="message"></textarea></div>
      <button class="btn" type="submit">Send {ICON['arrow']}</button>
      <p class="form__status" role="status" aria-live="polite"></p>
      <p class="form__note">By sending this form you agree to be contacted by ALTĀR about your inquiry.</p>
    </form>
  </div>
</section>
'''
    return page(R, 'ALTĀR — The UAE Lifestyle Platform', 'ALTĀR: media and inspiration from the UAE. Stories on travel, art, business, food and life in the Emirates.',
                body, current='home', over=True, og_image=heroes[0]['cover']['file'], body_class='')


# ------------------------------------------------------------------ stories index
def build_stories():
    R = ''
    filters = f'<button class="filter" type="button" data-value="" aria-pressed="true">All<sup>{len(ARTICLES)}</sup></button>'
    for r in RUBRICS:
        n = sum(r['slug'] in a['rubrics'] for a in ARTICLES)
        filters += f'<button class="filter" type="button" style="--h:{HUES[r["slug"]]}" data-value="{r["slug"]}" aria-pressed="false">{e(r["name"])}<sup>{n}</sup></button>'
    cards = ''
    for a in ARTICLES:
        text = e(' '.join([a['title'], a['excerpt']] + [RUBRIC_NAME[r] for r in a['rubrics']]).lower())
        cards += f'<li data-tags="{" ".join(a["rubrics"])}" data-text="{text}">{card(a, R, tag="h2")}</li>'
    body = f'''
<div data-filterable="topic">
  <div class="wrap pagehead">
    <h1 class="pagehead__title">Stories</h1>
    <p class="pagehead__text">Everything ALTĀR has published: <span data-count>{len(ARTICLES)}</span> stories about the Emirates and the places within reach of them.</p>
    <label class="search">{ICON['search']}<span class="sr-only">Search stories</span><input type="search" placeholder="Search: Hatta, kunafa, Louvre…"></label>
  </div>
  <div class="filters"><div class="filters__in" role="group" aria-label="Filter by topic">{filters}</div></div>
  <div class="wrap section" style="padding-top:2.5rem">
    <ul class="grid">{cards}</ul>
    <p class="empty" hidden>No story matches that yet. Try another word or topic.</p>
  </div>
</div>'''
    return page(R, 'Stories — ALTĀR', 'All ALTĀR stories: travel, art, business, food, culture and life in the UAE.', body, current='stories')


# ------------------------------------------------------------------ article
def build_story(a, index):
    R = '../'
    hue = HUES[a['rubrics'][0]]
    parts, n, blocks = [], 0, a['blocks']
    i = 0
    while i < len(blocks):
        b = blocks[i]
        t = b['type']
        if t == 'image':
            n += 1
            caption = ''
            if i + 1 < len(blocks) and blocks[i + 1]['type'] in ('credit', 'quote'):
                caption = f'<figcaption>{blocks[i + 1]["html"]}</figcaption>'
                i += 1
            parts.append(f'<figure>{img(b["src"], R, "(min-width: 60rem) 56rem, 100vw", alt=f"{a["title"]}, photo {n}")}{caption}</figure>')
        elif t == 'lede':
            parts.append(f'<p class="lede">{b["html"]}</p>')
        elif t == 'heading':
            parts.append(f'<h2>{b["html"]}</h2>')
        elif t == 'quote':
            parts.append(f'<blockquote>{b["html"]}</blockquote>')
        elif t == 'note':
            parts.append(f'<p class="note">{b["html"]}</p>')
        elif t == 'credit':
            parts.append(f'<p class="credit">{b["html"]}</p>')
        else:
            parts.append(f'<p>{b["html"]}</p>')
        i += 1

    related = [x for x in ARTICLES if x is not a and set(x['rubrics']) & set(a['rubrics'])][:3]
    related += [x for x in ARTICLES if x is not a and x not in related][:3 - len(related)]
    newer = ARTICLES[index - 1] if index > 0 else None
    older = ARTICLES[index + 1] if index + 1 < len(ARTICLES) else None
    nxt = older or newer
    lede_dupes_excerpt = blocks and blocks[0]['type'] == 'lede'
    body = f'''
<div class="progress" aria-hidden="true"></div>
<article style="--h:{hue}">
  <header class="wrap story__head">
    <div class="story__chips">{''.join(chip(r, R, solid=True) for r in a['rubrics'])}</div>
    <h1 class="story__title">{e(a['title'])}</h1>
    {'' if lede_dupes_excerpt and blocks[0]['html'].startswith(a['excerpt'][:40]) else f'<p class="story__excerpt">{e(a["excerpt"])}</p>'}
    <div class="story__meta">
      <time datetime="{a['date']}">{fmt_date(a['date'])}</time><span>{a['minutes']} min read</span>
      <button class="share" type="button" data-share>{ICON['share']}<span>Share</span></button>
    </div>
  </header>
  <div class="story__cover">{img(a['cover'], R, '(min-width: 82rem) 82rem, 100vw', alt=a['title'], eager=True)}</div>
  <div class="prose">
    {''.join(parts)}
  </div>
  <div class="story__end">
    <a class="more" href="{R}stories.html?topic={a['rubrics'][0]}">{ICON['back']} More in {e(RUBRIC_NAME[a['rubrics'][0]])}</a>
    <a class="btn btn--violet" href="{story_url(nxt, R)}">Next story {ICON['arrow']}</a>
  </div>
</article>
<section class="section section--mist">
  <div class="wrap">
    <div class="section__head"><h2 class="section__title">Keep reading</h2><a class="more" href="{R}stories.html">All stories {ICON['arrow']}</a></div>
    <ul class="grid">{''.join(f'<li>{card(x, R)}</li>' for x in related)}</ul>
  </div>
</section>'''
    return page(R, f"{a['title']} — ALTĀR", a['excerpt'], body, og_image=a['cover']['file'])


# ------------------------------------------------------------------ locations
GROUPS = [('eat', 'Eat & drink', 38, {'Restaurant'}), ('clinics', 'Clinics', 195, {'Clinic'}),
          ('beauty', 'Beauty & spa', 335, {'Beauty Salon', 'Spa', 'Gents Salon', 'Beauty Training Center'}),
          ('move', 'Move', 160, {'Fitness', 'Dance Studio'}), ('services', 'Shops & services', 279, {'Shop', 'Rental', 'Education'})]


def build_locations():
    R = ''
    def group_of(p):
        return next(g for g in GROUPS if p['kind'] in g[3])
    filters = f'<button class="filter" type="button" data-value="" aria-pressed="true">All<sup>{len(PLACES)}</sup></button>'
    for key, name, hue, kinds in GROUPS:
        n = sum(p['kind'] in kinds for p in PLACES)
        filters += f'<button class="filter" type="button" style="--h:{hue}" data-value="{key}" aria-pressed="false">{name}<sup>{n}</sup></button>'
    rows = ''
    for p in sorted(PLACES, key=lambda p: p['name'].lower()):
        g = group_of(p)
        rows += f'''<li class="place" data-tags="{g[0]}" data-text="{e((p['name'] + ' ' + p['kind'] + ' ' + p['area']).lower())}">
      <h2 class="place__name"><a href="{e(p['map'])}" target="_blank" rel="noopener" aria-label="{e(p['name'])}, {e(p['area'])}: open in Google Maps">{e(p['name'])}</a></h2>
      <p class="place__meta"><span class="chip" style="--h:{g[2]}">{e(p['kind'])}</span>{e(p['area'])}</p>
      <span class="place__go" aria-hidden="true">{ICON['out']}</span>
    </li>'''
    body = f'''
<div data-filterable="type">
  <div class="wrap pagehead">
    <h1 class="pagehead__title">Locations</h1>
    <p class="pagehead__text">Where to find ALTĀR around Dubai: <span data-count>{len(PLACES)}</span> restaurants, clinics, salons and studios. Tap a place to open it in Google Maps.</p>
    <label class="search">{ICON['search']}<span class="sr-only">Search locations</span><input type="search" placeholder="Search: Marina, clinic, sushi…"></label>
  </div>
  <div class="filters"><div class="filters__in" role="group" aria-label="Filter by type">{filters}</div></div>
  <div class="wrap section" style="padding-top:1.5rem">
    <ul class="places">{rows}</ul>
    <p class="empty" hidden>Nothing here yet. Try another word or type.</p>
  </div>
</div>
<section class="section section--mist">
  <div class="wrap">
    <div class="signup">
      <div><h2 class="signup__title">Want ALTĀR in your venue?</h2><p class="signup__text">Screens, magazines and an audience that is already sitting down.</p></div>
      <div class="about__cta" style="margin:0"><a class="btn" href="index.html#contact">Get in touch {ICON['arrow']}</a><a class="btn btn--ghost" href="{PRESENTATION}" target="_blank" rel="noopener">View the presentation {ICON['out']}</a></div>
    </div>
  </div>
</section>'''
    return page(R, 'Locations — ALTĀR', 'Where to find ALTĀR around Dubai: partner restaurants, clinics, salons and studios.', body, current='locations')


FAVICON = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#3f2bb8"/><path d="M22 10h20" stroke="#ff8a5c" stroke-width="5" stroke-linecap="round"/><path d="M14 52 32 18l18 34M21 40h22" fill="none" stroke="#fff" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'''


def write(path, content):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(content)


def main():
    shutil.rmtree(os.path.join(OUT, 'stories'), ignore_errors=True)
    write('index.html', build_home())
    write('stories.html', build_stories())
    write('locations.html', build_locations())
    for i, a in enumerate(ARTICLES):
        write(f"stories/{a['slug']}.html", build_story(a, i))
    write('404.html', page('/altar-site/', 'Page not found — ALTĀR', 'Page not found.',
          f'<div class="wrap pagehead" style="min-height:60vh"><h1 class="pagehead__title">Lost in the desert</h1><p class="pagehead__text">That page does not exist. The stories do.</p><p style="margin-top:2rem"><a class="btn btn--violet" href="/altar-site/stories.html">Browse stories {ICON["arrow"]}</a></p></div>'))
    write('favicon.svg', FAVICON)
    write('.nojekyll', '')
    for f in ('styles.css', 'app.js'):
        shutil.copy(os.path.join(ROOT, 'src', f), os.path.join(OUT, f))
    print('built', 3 + len(ARTICLES), 'pages')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Static site generator for ALTĀR. Reads data/*.json, src/* and media/*, writes docs/ (served by GitHub Pages).

    python3 build.py

Films generated later go in media/ (see scripts/add_media.sh). The build picks them up automatically:
  media/hero/desktop/0000.webp…  scroll-driven hero sequence (landscape)   → else hero photo
  media/hero/mobile/0000.webp…   same sequence, portrait, for phones
  media/tv.mp4 (+ tv.webp)       ALTĀR TV film                            → else photo slideshow
  media/ambient.mp4              slow loop behind the manifesto            → else a soft moving glow
"""
import json, os, shutil, html, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'docs')
MEDIA = os.path.join(ROOT, 'media')
SITE_URL = 'https://mika-mad-ai.github.io/altar-site/'
INSTAGRAM = 'https://www.instagram.com/altar.ae/'
PRESENTATION = 'https://drive.google.com/file/d/1S237nkNGhHTCWnBONTTZMgahSIgqGHYC/view'

DATA = json.load(open(os.path.join(ROOT, 'data', 'articles.json')))
PLACES = json.load(open(os.path.join(ROOT, 'data', 'locations.json')))
ARTICLES = DATA['articles']
RUBRICS = DATA['rubrics']
RUBRIC_NAME = {r['slug']: r['name'] for r in RUBRICS}
BY_SLUG = {a['slug']: a for a in ARTICLES}
LOGO = open(os.path.join(ROOT, 'src', 'logo.svg')).read().replace('<svg ', '<svg aria-hidden="true" focusable="false" ')
e = html.escape


def find(prefix):
    return next(a for a in ARTICLES if a['slug'].startswith(prefix))


# art direction: the photograph that opens each world
WORLD_IMAGE = {
    'travel': 'khorfakkan', 'art': 'a-day-at-the-louvre', 'business': 'atlantis', 'food': 'ina-the-night',
    'the-worlds-best': 'jumeirah-burj-al-arab', 'the-uae-style': 'dubai-marina', 'celebration': 'eid-al-fitr',
    'feels-like-home': 'uae-mangroves', 'culture-tradition': 'three-uae-mosques', 'health': 'how-dubai-makes-exercise',
}
HERO_PHOTO = 'dubais-new-years-eve'
TV_PHOTOS = ['dubai-opera', 'dubai-fashion-week', 'coca-cola-arena', 'the-cullinan', 'yas-marina-circuit']
MAG_PHOTO = 'the-cullinan'

ICON = {
    'arrow': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12h16M14 6l6 6-6 6"/></svg>',
    'back': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 12H4M10 6l-6 6 6 6"/></svg>',
    'out': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg>',
    'search': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    'share': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg>',
    'pause': '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4" height="14"/><rect x="14" y="5" width="4" height="14"/></svg>',
}


def fmt_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


def img(rec, R, sizes, alt='', eager=False, cls=''):
    w, h = rec['w'], rec['h']
    sw = w if max(w, h) <= 720 else round(w * 720 / max(w, h))
    f = f"{R}img/{rec['file']}"
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ''
    return (f'<img{c} src="{f}-s.webp" srcset="{f}-s.webp {sw}w, {f}.webp {w}w" sizes="{sizes}" '
            f'width="{w}" height="{h}" alt="{e(alt)}" {load}>')


def url(a, R):
    return f"{R}stories/{a['slug']}.html"


def rubric(a):
    return RUBRIC_NAME[a['rubrics'][0]]


# ------------------------------------------------------------------ media slots
def count_frames(sub):
    d = os.path.join(MEDIA, 'hero', sub)
    return len([f for f in os.listdir(d) if f.endswith('.webp')]) if os.path.isdir(d) else 0


def has(name):
    return os.path.exists(os.path.join(MEDIA, name))


# ------------------------------------------------------------------ shell
def page(R, title, description, body, current='', og_image=None, loader=False):
    nav = [('stories.html', 'Stories', 'stories'), ('index.html#worlds', 'Worlds', 'worlds'),
           ('index.html#tv', 'ALTĀR TV', 'tv'), ('locations.html', 'Locations', 'locations'),
           ('index.html#partner', 'Partner with us', 'partner')]
    nav_html = ''.join(f'<a href="{R}{h}"{" aria-current=\"page\"" if k == current else ""}>{n}</a>' for h, n, k in nav)
    menu_main = ''.join(f'<li style="--i:{i}"><a href="{R}{h}">{n}</a></li>' for i, (h, n, k) in enumerate(nav))
    topics = ''.join(f'<a href="{R}stories.html?topic={r["slug"]}">{e(r["name"])}</a>' for r in RUBRICS)
    og = f'<meta property="og:image" content="{SITE_URL}img/{og_image}.webp">' if og_image else ''
    loader_html = f'<div class="loader" aria-hidden="true">{LOGO}<span class="loader__bar"><i></i></span></div>' if loader else ''
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<script>document.documentElement.classList.add('js');try{{if(sessionStorage.getItem('altar-seen'))document.documentElement.classList.add('seen')}}catch(e){{}}</script>
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#141110">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:type" content="website">
{og}
<link rel="icon" href="{R}favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bodoni+Moda:ital,opsz,wght@0,6..96,400..700;1,6..96,400..700&family=Urbanist:wght@300..700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{R}styles.css">
<script src="{R}vendor/gsap.min.js" defer></script>
<script src="{R}vendor/ScrollTrigger.min.js" defer></script>
<script src="{R}vendor/SplitText.min.js" defer></script>
<script src="{R}vendor/lenis.min.js" defer></script>
<script src="{R}app.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{loader_html}
<header class="header">
  <div class="wrap header__in">
    <a class="logo" href="{R}index.html" aria-label="ALTĀR, home">{LOGO}</a>
    <nav class="nav" aria-label="Main">{nav_html}</nav>
    <a class="btn sub" href="#subscribe">Subscribe</a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu">Menu <i></i></button>
  </div>
</header>
<div class="menu" id="menu" role="dialog" aria-modal="true" aria-label="Menu">
  <div class="menu__top">
    <a class="logo" href="{R}index.html" aria-label="ALTĀR, home">{LOGO}</a>
    <button class="menu-btn" type="button" data-close>Close <i></i></button>
  </div>
  <div class="menu__body">
    <ul class="menu__main">{menu_main}</ul>
    <div class="menu__topics" aria-label="Topics">{topics}</div>
    <div class="menu__foot"><a class="btn btn--copper" href="#subscribe" data-close>Subscribe {ICON['arrow']}</a><a class="link" href="{INSTAGRAM}" target="_blank" rel="noopener">@altar.ae {ICON['out']}</a></div>
  </div>
</div>
<main id="main">
{body}
</main>
{footer(R)}
<div class="cursor" aria-hidden="true"><span></span></div>
</body>
</html>
'''


def footer(R):
    topics = ''.join(f'<li><a href="{R}stories.html?topic={r["slug"]}">{e(r["name"])}</a></li>' for r in RUBRICS)
    return f'''<footer class="footer">
  <div class="wrap">
    <div class="footer__top">
      <div class="signup" id="subscribe">
        <h2>New stories, <em>first.</em></h2>
        <p>Leave your email and we will tell you when new articles and magazine issues are out.</p>
        <form data-form data-endpoint="" data-success="You are on the list. Thank you.">
          <label class="sr-only" for="signup-email">Your email</label>
          <input id="signup-email" type="email" name="email" placeholder="Your email" autocomplete="email" required>
          <button type="submit" aria-label="Subscribe">{ICON['arrow']}</button>
        </form>
        <p class="form__status" role="status" aria-live="polite"></p>
      </div>
      <div class="footer__cols">
        <div><h3>ALTĀR</h3><ul>
          <li><a href="{R}stories.html">Stories</a></li>
          <li><a href="{R}locations.html">Locations</a></li>
          <li><a href="{R}index.html#tv">ALTĀR TV</a></li>
          <li><a href="{R}index.html#magazine">ALTĀR MAG</a></li>
          <li><a href="{R}index.html#partner">Partner with us</a></li>
          <li><a href="{INSTAGRAM}" target="_blank" rel="noopener">Instagram</a></li>
        </ul></div>
        <div><h3>Worlds</h3><ul class="cols">{topics}</ul></div>
      </div>
    </div>
    <div class="footer__mark">{LOGO}</div>
    <div class="footer__base"><span>© {datetime.date.today().year} ALTĀR. All rights reserved.</span><span>The UAE lifestyle platform</span></div>
  </div>
</footer>'''


# ------------------------------------------------------------------ home
def build_home():
    R = ''
    cover = ARTICLES[0]
    edit = ARTICLES[1:7]

    # hero media: scroll-driven frames, then a film, then the photograph
    fd, fm = count_frames('desktop'), count_frames('mobile')
    hero_photo = find(HERO_PHOTO)
    if fd:
        poster = '<img src="media/hero/poster.webp" alt="" fetchpriority="high">' if has('hero/poster.webp') else img(hero_photo['cover'], R, '100vw', eager=True)
        media = f'<div class="hero__media" data-base="media/hero/" data-frames-d="{fd}" data-frames-m="{fm}">{poster}<canvas aria-hidden="true"></canvas></div>'
    elif has('hero.mp4'):
        p = ' poster="media/hero.webp"' if has('hero.webp') else ''
        media = f'<div class="hero__media"><video src="media/hero.mp4"{p} autoplay muted loop playsinline aria-hidden="true"></video></div>'
    else:
        media = f'<div class="hero__media">{img(hero_photo["cover"], R, "100vw", alt="Dubai skyline at night", eager=True)}</div>'

    glow = '<div class="hero__glow" aria-hidden="true"><canvas width="48" height="27"></canvas></div>' if fd else ''
    hero = f'''
<section class="hero" aria-label="Welcome">
  <div class="hero__stage">
    <div class="hero__bill">
      {glow}
      <div class="hero__screen">
        {media}
        <div class="hero__led" aria-hidden="true"></div>
        <div class="hero__gloss" aria-hidden="true"></div>
        <div class="hero__glare" aria-hidden="true"></div>
      </div>
      <div class="hero__bezel" aria-hidden="true"></div>
      <div class="hero__plate" aria-hidden="true">{LOGO}</div>
    </div>
    <div class="hero__mark" aria-hidden="true">{LOGO}</div>
    <div class="hero__lead">
      <p class="hero__intro">The UAE lifestyle platform</p>
      <div class="hero__cue" aria-hidden="true">Scroll<i></i></div>
    </div>
    <div class="hero__end">
      <div class="wrap">
        <h1 class="hero__title" data-hero-title>The Emirates, <em>as we live them.</em></h1>
        <div class="hero__row">
          <p>Media and inspiration from the UAE: stories on travel, art, food and business, on screens across the city, in print and online.</p>
          <a class="btn" href="#edit">Explore the stories {ICON['arrow']}</a>
        </div>
      </div>
    </div>
  </div>
</section>'''

    ambient = '<div class="manifesto__bg" aria-hidden="true"><video src="media/ambient.mp4" autoplay muted loop playsinline></video></div>' if has('ambient.mp4') else '<div class="manifesto__glow" aria-hidden="true"></div>'
    manifesto = f'''
<section class="manifesto slant" aria-labelledby="manifesto-title">
  {ambient}
  <div class="wrap">
    <span class="kicker" data-fade>About ALTĀR</span>
    <h2 class="sr-only" id="manifesto-title">About ALTĀR</h2>
    <p class="manifesto__text" data-words style="margin-top:2rem">ALTĀR reaches the UAE’s active residents in the moments that matter: <em>over meals, on the move,</em> and in the daily rhythm of real life.</p>
    <ul class="channels">
      <li class="channel" data-fade><span>On screen</span><h3>ALTĀR <em>TV</em></h3><p>Indoor TV, playing in restaurants, clinics and salons across Dubai.</p></li>
      <li class="channel" data-fade><span>In print</span><h3>ALTĀR <em>MAG</em></h3><p>The quarterly magazine, made to be picked up and kept.</p></li>
      <li class="channel" data-fade><span>Always on</span><h3>ALTĀR <em>Social</em></h3><p>Every day on Instagram, <a class="link" href="{INSTAGRAM}" target="_blank" rel="noopener">@altar.ae</a></p></li>
    </ul>
  </div>
</section>'''

    cover_html = f'''
<section class="cover" aria-label="Cover story" data-cursor="Read">
  <div class="cover__media" data-parallax>{img(cover['cover'], R, '100vw', alt=cover['title'])}</div>
  <div class="wrap cover__body">
    <span class="kicker">Cover story · {e(rubric(cover))}</span>
    <h2 class="cover__title" data-lines><a href="{url(cover, R)}">{e(cover['title'])}</a></h2>
    <div class="cover__foot">
      <p class="lead" style="max-width:30rem">{e(cover['excerpt'])}</p>
    </div>
    <a class="btn" href="{url(cover, R)}">Read the story {ICON['arrow']}</a>
  </div>
</section>'''

    shapes = ['wide', 'tall', 'square', 'wide', 'tall', 'square']
    speeds = ['0', '0.12', '-0.06', '0.1', '-0.04', '0.14']
    edit_items = ''
    for a, shape, sp in zip(edit, shapes, speeds):
        edit_items += f'''<article class="story story--{shape}" data-speed="{sp}" data-cursor="Read">
      <div class="story__media" data-reveal-img data-parallax>{img(a['cover'], R, '(min-width: 48rem) 50vw, 90vw', alt=a['title'])}</div>
      <p class="story__meta"><b>{e(rubric(a))}</b><span>{a['minutes']} min read</span></p>
      <h3 class="story__title"><a href="{url(a, R)}">{e(a['title'])}</a></h3>
      <p class="story__text">{e(a['excerpt'])}</p>
    </article>'''
    edit_html = f'''
<section class="edit slant slant--rev" id="edit" aria-labelledby="edit-title">
  <div class="wrap">
    <div class="edit__head">
      <div><span class="kicker">Latest</span><h2 class="display" id="edit-title" data-lines style="margin-top:1.25rem">The <em>Edit</em></h2></div>
      <p data-fade>New stories from across the Emirates and the places within a short flight of them.</p>
    </div>
    <div class="edit__grid">{edit_items}</div>
    <div class="edit__more"><a class="btn btn--ink" href="stories.html">All {len(ARTICLES)} stories {ICON['arrow']}</a></div>
  </div>
</section>'''

    worlds = ''
    for i, r in enumerate(RUBRICS):
        n = sum(r['slug'] in a['rubrics'] for a in ARTICLES)
        pic = find(WORLD_IMAGE[r['slug']])['cover']
        worlds += f'''<a class="world" href="stories.html?topic={r['slug']}" data-cursor="View">
      <div class="world__img">{img(pic, R, '(min-width: 48rem) 34rem, 85vw')}</div>
      <span class="world__no">{i + 1:02d}</span>
      <span class="world__name">{e(r['name'])}</span>
      <span class="world__sub"><span>{n} {'story' if n == 1 else 'stories'}</span>{ICON['arrow']}</span>
    </a>'''
    worlds_html = f'''
<section class="worlds" id="worlds" aria-labelledby="worlds-title">
  <div class="worlds__pin">
    <div class="wrap worlds__head">
      <div><span class="kicker">Ten worlds</span><h2 class="display" id="worlds-title" data-lines style="margin-top:1.25rem">Choose your <em>Emirates</em></h2></div>
      <p class="worlds__count" aria-hidden="true"><b data-world-now>01</b> / {len(RUBRICS):02d}</p>
    </div>
    <div class="worlds__track">{worlds}</div>
  </div>
</section>'''

    if has('tv.mp4'):
        p = ' poster="media/tv.webp"' if has('tv.webp') else ''
        tv_media = f'<div class="tv__media"><video src="media/tv.mp4"{p} muted loop playsinline preload="none" aria-label="ALTĀR TV showreel"></video></div>'
    else:
        tv_media = '<div class="tv__media tv__slides">' + ''.join(img(find(s)['cover'], R, '100vw') for s in TV_PHOTOS) + '</div>'
    tv_html = f'''
<section class="tv" id="tv" aria-labelledby="tv-title">
  <div class="tv__frame" data-tv>
    {tv_media}
    <span class="tv__live">Now showing</span>
    <button class="tv__toggle" type="button" aria-label="Pause the film" aria-pressed="false">{ICON['pause']}</button>
    <div class="tv__body">
      <h2 class="tv__name" id="tv-title">ALTĀR <em>TV</em></h2>
      <p>Indoor screens in the places where Dubai sits down: over lunch, before an appointment, between two plans.</p>
    </div>
  </div>
</section>'''

    lines = [ARTICLES[0]['title'].split(':')[0], 'Ras Al Khaimah', 'Kunafa: a sweet with memory', 'Inside Dubai Opera']
    mag_html = f'''
<section class="mag slant" id="magazine" aria-labelledby="mag-title">
  <div class="wrap mag__grid">
    <div class="mag__stage"><div class="tilt"><div class="issue" aria-hidden="true">
      {img(find(MAG_PHOTO)['cover'], R, '(min-width: 60rem) 26rem, 78vw')}
      <span class="issue__spine"></span>
      <div class="issue__mast">{LOGO}</div>
      <ul class="issue__lines">{''.join(f'<li>{e(x)}</li>' for x in lines)}</ul>
    </div></div></div>
    <div class="mag__text">
      <span class="kicker">In print</span>
      <h2 class="display" id="mag-title" data-lines>The <em>quarterly</em></h2>
      <p class="lead" data-fade>ALTĀR MAG collects the best of the platform on paper: long reads, portraits of the city and the addresses worth knowing, every season.</p>
      <div class="mag__cta" data-fade><a class="btn" href="#partner">Advertise in the magazine {ICON['arrow']}</a><a class="btn btn--line" href="{PRESENTATION}" target="_blank" rel="noopener">Media kit {ICON['out']}</a></div>
    </div>
  </div>
</section>'''

    travel = [a for a in ARTICLES if 'travel' in a['rubrics']]
    posters = ''.join(f'''<article class="poster" data-cursor="Drag">
      <div class="poster__media">{img(a['cover'], R, '(min-width: 48rem) 22rem, 72vw', alt=a['title'])}</div>
      <p class="meta">{a['minutes']} min read</p>
      <h3 class="poster__title"><a href="{url(a, R)}">{e(a['title'])}</a></h3>
    </article>''' for a in travel)
    escapes_html = f'''
<section class="escapes" aria-labelledby="escapes-title">
  <div class="wrap escapes__head">
    <div><span class="kicker">Travel</span><h2 class="display" id="escapes-title" data-lines style="margin-top:1.25rem">Out of <em>office</em></h2></div>
    <a class="link" href="stories.html?topic=travel">All {len(travel)} escapes {ICON['arrow']}</a>
  </div>
  <div class="rail" data-rail tabindex="0" role="region" aria-label="Travel stories">{posters}</div>
</section>'''

    seen, names = set(), []
    for p in PLACES:
        if p['name'] not in seen:
            seen.add(p['name']); names.append(p['name'])
    half = len(names) // 2
    roll = lambda items, alt: f'<div class="roll{" roll--alt" if alt else ""}" aria-hidden="true"><ul>{"".join(f"<li>{e(n)}</li>" for n in items)}</ul><ul>{"".join(f"<li>{e(n)}</li>" for n in items)}</ul></div>'
    places_html = f'''
<section class="places-band" aria-labelledby="places-title">
  <div class="wrap places-band__head">
    <span class="kicker">Where to find us</span>
    <h2 class="title" id="places-title" data-lines>On screen in {len(PLACES)} addresses <em>across Dubai</em></h2>
  </div>
  {roll(names[:half], False)}
  {roll(names[half:], True)}
  <div class="wrap places-band__cta">
    <p class="lead">Restaurants, clinics, salons and studios, from the Marina to Al Barari.</p>
    <a class="btn" href="locations.html">See every location {ICON['arrow']}</a>
  </div>
</section>'''

    partner_html = f'''
<section class="partner slant slant--rev" id="partner" aria-labelledby="partner-title">
  <div class="wrap partner__grid">
    <div>
      <span class="kicker">Partner with us</span>
      <h2 class="display" id="partner-title" data-lines style="margin-top:1.25rem">Let’s make <em>something</em> together</h2>
      <p class="lead" data-fade>For media collaborations, advertising opportunities or partnership inquiries, tell us a little about you and we will come back to you.</p>
      <p data-fade style="margin-top:2rem"><a class="link" href="{PRESENTATION}" target="_blank" rel="noopener">View the presentation {ICON['out']}</a></p>
    </div>
    <form class="form" data-form data-endpoint="" data-success="Thank you. We will be in touch shortly.">
      <div class="field"><input id="c-name" name="name" autocomplete="name" placeholder=" " required><label for="c-name">Full name</label></div>
      <div class="form__pair">
        <div class="field"><input id="c-email" type="email" name="email" autocomplete="email" placeholder=" " required><label for="c-email">Email</label></div>
        <div class="field"><input id="c-phone" type="tel" name="phone" autocomplete="tel" placeholder=" "><label for="c-phone">Phone</label></div>
      </div>
      <div class="field"><textarea id="c-msg" name="message" placeholder=" "></textarea><label for="c-msg">Tell us about your project</label></div>
      <button class="btn btn--copper" type="submit">Send {ICON['arrow']}</button>
      <p class="form__status" role="status" aria-live="polite"></p>
      <p class="form__note">By sending this form you agree to be contacted by ALTĀR about your inquiry.</p>
    </form>
  </div>
</section>'''

    body = hero + manifesto + cover_html + edit_html + worlds_html + tv_html + mag_html + escapes_html + places_html + partner_html
    return page(R, 'ALTĀR — The UAE Lifestyle Platform', 'ALTĀR: media and inspiration from the UAE. Stories on travel, art, business, food and life in the Emirates.',
                body, current='home', og_image=cover['cover']['file'], loader=True)


# ------------------------------------------------------------------ stories index
def build_stories():
    R = ''
    filters = f'<button class="filter" type="button" data-value="" aria-pressed="true">All<sup>{len(ARTICLES)}</sup></button>'
    for r in RUBRICS:
        n = sum(r['slug'] in a['rubrics'] for a in ARTICLES)
        filters += f'<button class="filter" type="button" data-value="{r["slug"]}" aria-pressed="false">{e(r["name"])}<sup>{n}</sup></button>'
    rows = ''
    for a in ARTICLES:
        text = e(' '.join([a['title'], a['excerpt']] + [RUBRIC_NAME[r] for r in a['rubrics']]).lower())
        f = a['cover']['file']
        rows += f'''<li class="row" data-tags="{' '.join(a['rubrics'])}" data-text="{text}" data-img="img/{f}-s.webp">
      <div class="row__thumb"><img src="img/{f}-s.webp" alt="" loading="lazy" decoding="async" width="{a['cover']['w']}" height="{a['cover']['h']}"></div>
      <p class="row__meta"><b>{e(rubric(a))}</b><span>{a['minutes']} min read</span></p>
      <h2 class="row__title"><a href="{url(a, R)}">{e(a['title'])}</a></h2>
      <p class="row__date">{fmt_date(a['date'])}</p>
    </li>'''
    body = f'''
<div data-filterable="topic">
  <div class="wrap pagehead">
    <span class="kicker">The archive</span>
    <h1 class="pagehead__title" data-lines style="margin-top:1.5rem">Every <em>story</em></h1>
    <p class="lead" data-fade><span data-count>{len(ARTICLES)}</span> stories about the Emirates and the places within reach of them.</p>
    <label class="search search--block">{ICON['search']}<span class="sr-only">Search stories</span><input type="search" placeholder="Search: Hatta, kunafa, Louvre…"></label>
  </div>
  <div class="tools"><div class="wrap tools__in">
    <div class="filters" role="group" aria-label="Filter by world">{filters}</div>
    <label class="search">{ICON['search']}<span class="sr-only">Search stories</span><input type="search" placeholder="Search"></label>
  </div></div>
  <div class="wrap">
    <ul class="rows" data-peek>{rows}</ul>
    <p class="empty" hidden>Nothing matches that yet. Try another word or world.</p>
  </div>
</div>
<div class="peek" aria-hidden="true"><img alt=""></div>'''
    return page(R, 'Stories — ALTĀR', 'All ALTĀR stories: travel, art, business, food, culture and life in the UAE.', body, current='stories')


# ------------------------------------------------------------------ article
def build_story(a, index):
    R = '../'
    parts, n, blocks, i = [], 0, a['blocks'], 0
    while i < len(blocks):
        b, t = blocks[i], blocks[i]['type']
        if t == 'image':
            n += 1
            caption = ''
            if i + 1 < len(blocks) and blocks[i + 1]['type'] in ('credit', 'quote'):
                caption = f'<figcaption>{blocks[i + 1]["html"]}</figcaption>'
                i += 1
            parts.append(f'<figure data-reveal-img>{img(b["src"], R, "(min-width: 64rem) 62rem, 100vw", alt=f"{a["title"]}, photo {n}")}{caption}</figure>')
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
    nxt = ARTICLES[(index + 1) % len(ARTICLES)]
    body = f'''
<div class="progress" aria-hidden="true"></div>
<article>
  <header class="art-hero">
    <div class="art-hero__media" data-parallax>{img(a['cover'], R, '100vw', alt=a['title'], eager=True)}</div>
    <div class="wrap art-hero__body">
      <a class="kicker" href="{R}stories.html?topic={a['rubrics'][0]}">{' · '.join(e(RUBRIC_NAME[r]) for r in a['rubrics'])}</a>
      <h1 class="art-hero__title" data-lines>{e(a['title'])}</h1>
      <p class="lead">{e(a['excerpt'])}</p>
      <div class="art-hero__foot meta">
        <time datetime="{a['date']}">{fmt_date(a['date'])}</time><span>{a['minutes']} min read</span>
        <button class="share" type="button" data-share>{ICON['share']}<span>Share</span></button>
      </div>
    </div>
  </header>
  <div class="article">
    <div class="prose">{''.join(parts)}</div>
    <div class="art-end">
      <a class="link" href="{R}stories.html?topic={a['rubrics'][0]}">{ICON['back']} More in {e(rubric(a))}</a>
      <button class="share" type="button" data-share>{ICON['share']}<span>Share</span></button>
    </div>
  </div>
</article>
<a class="next" href="{url(nxt, R)}" data-cursor="Next">
  <div class="next__media" data-parallax>{img(nxt['cover'], R, '100vw', alt='')}</div>
  <div class="next__body">
    <span class="kicker">Next story · {e(rubric(nxt))}</span>
    <h2 class="next__title">{e(nxt['title'])}</h2>
    <span class="btn">Read next {ICON['arrow']}</span>
  </div>
</a>'''
    return page(R, f"{a['title']} — ALTĀR", a['excerpt'], body, og_image=a['cover']['file'])


# ------------------------------------------------------------------ locations
GROUPS = [('eat', 'Eat & drink', {'Restaurant'}), ('clinics', 'Clinics', {'Clinic'}),
          ('beauty', 'Beauty & spa', {'Beauty Salon', 'Spa', 'Gents Salon', 'Beauty Training Center'}),
          ('move', 'Move', {'Fitness', 'Dance Studio'}), ('services', 'Shops & services', {'Shop', 'Rental', 'Education'})]


def build_locations():
    R = ''
    filters = f'<button class="filter" type="button" data-value="" aria-pressed="true">All<sup>{len(PLACES)}</sup></button>'
    for key, name, kinds in GROUPS:
        cnt = sum(p['kind'] in kinds for p in PLACES)
        filters += f'<button class="filter" type="button" data-value="{key}" aria-pressed="false">{name}<sup>{cnt}</sup></button>'
    rows = ''
    for p in sorted(PLACES, key=lambda p: p['name'].lower()):
        g = next(g for g in GROUPS if p['kind'] in g[2])
        rows += f'''<li class="place" data-tags="{g[0]}" data-text="{e((p['name'] + ' ' + p['kind'] + ' ' + p['area']).lower())}">
      <h2 class="place__name"><a href="{e(p['map'])}" target="_blank" rel="noopener" aria-label="{e(p['name'])}, {e(p['area'])}: open in Google Maps">{e(p['name'])}</a></h2>
      <p class="place__meta"><b>{e(p['kind'])}</b><span>{e(p['area'])}</span></p>
      <span class="place__go" aria-hidden="true">{ICON['out']}</span>
    </li>'''
    body = f'''
<div data-filterable="type">
  <div class="wrap pagehead">
    <span class="kicker">Locations</span>
    <h1 class="pagehead__title" data-lines style="margin-top:1.5rem">Where to <em>find us</em></h1>
    <p class="lead" data-fade>ALTĀR plays in <span data-count>{len(PLACES)}</span> restaurants, clinics, salons and studios around Dubai. Tap a place to open it in Google Maps.</p>
    <label class="search search--block">{ICON['search']}<span class="sr-only">Search locations</span><input type="search" placeholder="Search: Marina, clinic, sushi…"></label>
  </div>
  <div class="tools"><div class="wrap tools__in">
    <div class="filters" role="group" aria-label="Filter by type">{filters}</div>
    <label class="search">{ICON['search']}<span class="sr-only">Search locations</span><input type="search" placeholder="Search"></label>
  </div></div>
  <div class="wrap"><ul class="places">{rows}</ul><p class="empty" hidden>Nothing here yet. Try another word or type.</p></div>
</div>
<section class="partner" aria-labelledby="venue-title">
  <div class="wrap partner__grid">
    <div><span class="kicker">For venues</span><h2 class="display" id="venue-title" data-lines style="margin-top:1.25rem">ALTĀR in <em>your</em> space</h2></div>
    <div><p class="lead">Screens, magazines and an audience that is already sitting down. Tell us about your venue.</p>
    <p style="margin-top:2rem;display:flex;flex-wrap:wrap;gap:.75rem"><a class="btn btn--copper" href="index.html#partner">Get in touch {ICON['arrow']}</a><a class="btn btn--line" href="{PRESENTATION}" target="_blank" rel="noopener">Presentation {ICON['out']}</a></p></div>
  </div>
</section>'''
    return page(R, 'Locations — ALTĀR', 'Where to find ALTĀR around Dubai: partner restaurants, clinics, salons and studios.', body, current='locations')


FAVICON = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#141110"/><path d="M22 12h20" stroke="#d08a5e" stroke-width="3.5" stroke-linecap="round"/><path d="M15 52 32 19l17 33M21.5 41h21" fill="none" stroke="#f7f3ee" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'''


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
          f'<div class="wrap pagehead" style="min-height:80vh"><span class="kicker">404</span><h1 class="pagehead__title" style="margin-top:1.5rem">Lost in the <em>dunes</em></h1><p class="lead">That page does not exist. The stories do.</p><p style="margin-top:2.5rem"><a class="btn" href="/altar-site/stories.html">Browse the stories {ICON["arrow"]}</a></p></div>'))
    write('favicon.svg', FAVICON)
    write('.nojekyll', '')
    for f in ('styles.css', 'app.js'):
        shutil.copy(os.path.join(ROOT, 'src', f), os.path.join(OUT, f))
    shutil.copytree(os.path.join(ROOT, 'src', 'vendor'), os.path.join(OUT, 'vendor'), dirs_exist_ok=True)
    shutil.rmtree(os.path.join(OUT, 'media'), ignore_errors=True)
    if os.path.isdir(MEDIA):
        shutil.copytree(MEDIA, os.path.join(OUT, 'media'), ignore=shutil.ignore_patterns('source', '.*'))
    print('built', 4 + len(ARTICLES), 'pages · hero frames:', count_frames('desktop'), '/', count_frames('mobile'),
          '· tv film:', has('tv.mp4'), '· ambient:', has('ambient.mp4'))


if __name__ == '__main__':
    main()

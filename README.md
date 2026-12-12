# ALTĀR — website redesign (preview)

A redesign proposal for [altar.ae](https://altar.ae): mobile-first, fast, static.

**Live preview:** https://mika-mad-ai.github.io/altar-site/

## What is in it

- Home: story carousel, latest stories, ten colour-coded topics, travel rail, about, locations, newsletter, contact
- Stories: all 70 articles with topic filters and search
- One page per article, with reading progress, share and "keep reading"
- Locations: the 39 partner venues, filterable, each opening in Google Maps

All text and photos come from the current altar.ae site.

## Films (Gemini / Veo)

The site already works with photos. Drop the generated films in and rebuild:

```
scripts/add_media.sh hero    hero-16x9.mp4 hero-9x16.mp4   # scroll-driven opening
scripts/add_media.sh tv      tv-reel.mp4                    # ALTĀR TV section
scripts/add_media.sh ambient ambient.mp4                    # loop behind "About ALTĀR"
```

Prompts are in [PROMPTS.md](PROMPTS.md).

## How it works

Motion: GSAP (ScrollTrigger, SplitText) and Lenis, vendored in `src/vendor/`. No framework: `build.py` turns `data/*.json` and `src/` into plain HTML in `docs/`, which GitHub Pages serves.

```
python3 build.py                      # rebuild docs/
python3 -m http.server -d docs 4173   # preview at http://localhost:4173
```

- `scripts/import_tilda.py` re-imports articles and locations from the Tilda site
- `scripts/fetch_images.py` downloads the photos and writes optimised WebP copies (needs ImageMagick)

## Before going live

- **Forms are not connected.** Put a form endpoint (Formspree, Mailchimp, …) in the `data-endpoint`
  attribute of the two forms in `build.py`. Until then they show a "preview" notice and send nothing.
- Remove `<meta name="robots" content="noindex">` in `build.py` (it keeps this preview out of Google).
- Set `SITE_URL` in `build.py` to the final domain.

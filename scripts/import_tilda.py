#!/usr/bin/env python3
"""Import content from the current Tilda site (altar.ae) into data/*.json.

Usage: python3 scripts/import_tilda.py <raw_dir>
<raw_dir> holds feed.json, posts/<uid>.json and pages/locations.html, as saved from
  https://feeds.tildacdn.com/api/getfeed/?feeduid=622462245351&size=100&slice=1
  https://feeds.tildacdn.com/api/getpost/?postuid=<uid>
  https://altar.ae/locations
"""
import json, re, html, sys, os, unicodedata

RAW = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')

def slugify(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = re.sub(r"[’']", '', s.lower())
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def clean_inline(t):
    """Keep only strong/em/a/br, drop every attribute except href."""
    def tag(m):
        close, name, attrs = m.group(1), m.group(2).lower(), m.group(3)
        if name in ('strong', 'b'): return f'<{close}strong>'
        if name in ('em', 'i'): return f'<{close}em>'
        if name == 'br': return '<br>'
        if name == 'a':
            if close: return '</a>'
            h = re.search(r'href="([^"]+)"', attrs)
            return f'<a href="{h.group(1)}" target="_blank" rel="noopener">' if h else '<a>'
        return ''
    return re.sub(r'<(/?)([a-zA-Z0-9]+)([^>]*)>', tag, t)

def strip_tags(t):
    return html.unescape(re.sub(r'<[^>]+>', ' ', t))

def convert_body(t):
    """Tilda redactor HTML -> list of blocks."""
    t = re.sub(r'<svg.*?</svg>', '', t, flags=re.S)
    t = re.sub(r'<figure[^>]*data-src="([^"]+)"[^>]*>.*?</figure>', r'\n\n@@IMG \1\n\n', t, flags=re.S)
    t = re.sub(r'<blockquote class="t-redactor__callout[^>]*>(.*?)</blockquote>', r'\n\n@@NOTE \1\n\n', t, flags=re.S)
    t = re.sub(r'<blockquote[^>]*>(.*?)</blockquote>', r'\n\n@@QUOTE \1\n\n', t, flags=re.S)
    parts = re.split(r'(\n\n@@(?:IMG|NOTE|QUOTE) .*?\n\n)', t, flags=re.S)
    blocks = []
    for part in parts:
        m = re.match(r'\n\n@@(IMG|NOTE|QUOTE) (.*?)\n\n$', part, flags=re.S)
        if m:
            kind, val = m.groups()
            if kind == 'IMG':
                blocks.append({'type': 'image', 'src': val.strip()})
            else:
                val = re.sub(r'\s+', ' ', clean_inline(re.sub(r'</?div[^>]*>', ' ', val))).strip()
                val = re.sub(r'^(<br>\s*)+|(\s*<br>)+$', '', val)
                if strip_tags(val).strip():
                    blocks.append({'type': 'note' if kind == 'NOTE' else 'quote', 'html': val})
            continue
        part = re.sub(r'</div>\s*<div[^>]*>', '<br><br>', part)
        part = re.sub(r'</?div[^>]*>', '', part)
        part = clean_inline(part)
        part = re.sub(r'\s+', ' ', part)
        for para in re.split(r'(?:<br>\s*){2,}', part):
            para = re.sub(r'^(\s*<br>\s*)+|(\s*<br>\s*)+$', '', para.strip()).strip()
            # a <strong> left open across a paragraph break
            if para.count('<strong>') > para.count('</strong>'): para += '</strong>'
            if para.count('</strong>') > para.count('<strong>'): para = '<strong>' + para
            if para.count('<em>') > para.count('</em>'): para += '</em>'
            if para.count('</em>') > para.count('<em>'): para = '<em>' + para
            text = strip_tags(para).strip()
            if not text: continue
            whole_strong = re.fullmatch(r'<strong>(.*?)</strong>', para, flags=re.S)
            if whole_strong and '<strong>' not in whole_strong.group(1):
                inner = whole_strong.group(1).strip()
                if len(text) <= 110 and '<br>' not in inner:
                    blocks.append({'type': 'heading', 'html': inner})
                else:
                    blocks.append({'type': 'lede' if not blocks else 'paragraph', 'html': inner if not blocks else para})
            else:
                blocks.append({'type': 'paragraph', 'html': para})
    return blocks

RUBRICS = [  # order and wording from the site's own navigation
    ('travel', 'Travel'), ('art', 'Art'), ('business', 'Business'), ('food', 'Food'),
    ('the-worlds-best', "The World’s Best"), ('the-uae-style', 'The UAE Style'),
    ('celebration', 'Celebration'), ('feels-like-home', 'Feels Like Home'),
    ('culture-tradition', 'Culture & Tradition'), ('health', 'Health'),
]
RUBRIC_BY_SLUG = {slugify(n): s for s, n in RUBRICS}

def main():
    feed = json.load(open(os.path.join(RAW, 'feed.json')))
    articles, seen = [], set()
    for item in feed['posts']:
        p = json.load(open(os.path.join(RAW, 'posts', item['uid'] + '.json')))['post']
        title = html.unescape(p['title']).strip()
        slug = slugify(title)
        assert slug not in seen, slug
        seen.add(slug)
        rubrics = [RUBRIC_BY_SLUG[slugify(html.unescape(x))] for x in p['parts'].split(',') if x.strip()]
        blocks = convert_body(p['text'])
        if blocks and blocks[0]['type'] == 'heading' and slugify(strip_tags(blocks[0]['html'])) == slug:
            blocks.pop(0)  # body repeats the title
        for b in blocks:   # "Photo courtesy ..." callouts are image credits
            if b['type'] == 'note' and strip_tags(b['html']).lower().startswith('photo'): b['type'] = 'credit'
        words = sum(len(strip_tags(b.get('html', '')).split()) for b in blocks)
        articles.append({
            'slug': slug, 'title': title,
            'excerpt': re.sub(r'\s+', ' ', strip_tags(p.get('descr') or '')).strip(),
            'date': p['date'][:10], 'rubrics': rubrics,
            'cover': p['image'], 'source': p['url'].replace('http://', 'https://'),
            'minutes': max(1, round(words / 220)), 'blocks': blocks,
        })
    articles.sort(key=lambda a: a['date'], reverse=True)
    json.dump({'rubrics': [{'slug': s, 'name': n} for s, n in RUBRICS], 'articles': articles},
              open(os.path.join(OUT, 'articles.json'), 'w'), ensure_ascii=False, indent=1)

    s = open(os.path.join(RAW, 'pages', 'locations.html'), encoding='utf-8', errors='ignore').read()
    locs = []
    for kind_area, name, href in re.findall(
            r't792__uptitle[^>]*>([^<]+)</div>.*?t792__title[^>]*>([^<]+)</div>.*?<a href="([^"]+)"', s, flags=re.S):
        kind, _, area = html.unescape(kind_area).partition('|')
        kind = kind.strip().replace('Educaition', 'Education')
        locs.append({'name': html.unescape(name).strip(), 'kind': kind, 'area': area.strip(), 'map': href})
    json.dump(locs, open(os.path.join(OUT, 'locations.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(articles), 'articles,', len(locs), 'locations')

if __name__ == '__main__':
    main()

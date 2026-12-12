#!/usr/bin/env python3
"""Download every article image and write optimised WebP copies to docs/img/.

Rewrites data/articles.json so `cover` / image `src` become {file, w, h} records.
Needs ImageMagick (`magick`). Usage: python3 scripts/fetch_images.py <cache_dir>
"""
import json, os, sys, subprocess, hashlib, concurrent.futures as cf

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CACHE = sys.argv[1]
IMG = os.path.join(ROOT, 'docs', 'img')
os.makedirs(CACHE, exist_ok=True); os.makedirs(IMG, exist_ok=True)
data = json.load(open(os.path.join(ROOT, 'data', 'articles.json')))

def process(job):
    url, name = job
    ext = url.rsplit('.', 1)[-1].lower()
    raw = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest() + '.' + ext)
    if not os.path.exists(raw) or os.path.getsize(raw) < 1000:
        subprocess.run(['curl', '-sL', '--retry', '3', '-A', 'Mozilla/5.0', url, '-o', raw], check=True)
    out = {}
    for suffix, width in (('', 1600), ('-s', 720)):
        dst = os.path.join(IMG, f'{name}{suffix}.webp')
        if not os.path.exists(dst):
            subprocess.run(['magick', raw + '[0]', '-auto-orient', '-strip', '-resize', f'{width}x{width}>',
                            '-quality', '74', dst], check=True)
        out[suffix] = dst
    w, h = subprocess.run(['magick', 'identify', '-format', '%w %h', out['']], capture_output=True, text=True).stdout.split()
    return url, {'file': name, 'w': int(w), 'h': int(h)}

jobs = {}
for a in data['articles']:
    if isinstance(a['cover'], str): jobs[a['cover']] = a['slug'][:60]
    n = 0
    for b in a['blocks']:
        if b['type'] == 'image' and isinstance(b['src'], str):
            n += 1
            jobs.setdefault(b['src'], f"{a['slug'][:60]}-{n}")
with cf.ThreadPoolExecutor(6) as ex:
    done = dict(ex.map(process, jobs.items()))
for a in data['articles']:
    if isinstance(a['cover'], str): a['cover'] = done[a['cover']]
    for b in a['blocks']:
        if b['type'] == 'image' and isinstance(b['src'], str): b['src'] = done[b['src']]
json.dump(data, open(os.path.join(ROOT, 'data', 'articles.json'), 'w'), ensure_ascii=False, indent=1)
print(len(done), 'images')

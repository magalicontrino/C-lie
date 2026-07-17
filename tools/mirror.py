#!/usr/bin/env python3
"""Mirror celie.webflow.io into a self-contained local site."""
import os, re, sys, hashlib, urllib.request, urllib.parse, posixpath, json

SITE = "https://celie.webflow.io"
OUT = "/Users/magalicontrino/Célie"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

ASSET_HOSTS = ("assets-global.website-files.com", "cdn.prod.website-files.com",
               "assets.website-files.com", "uploads-ssl.webflow.com",
               "d3e54v103j8qbb.cloudfront.net", "ajax.googleapis.com",
               "cdn.jsdelivr.net", "min30327.github.io", "fonts.gstatic.com")

cache = {}
def fetch(url):
    if url in cache: return cache[url]
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    cache[url] = data
    print(f"  fetched {len(data):>9,}  {url[:110]}")
    return data

def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf-8"))

# ---------- asset naming ----------
assetmap = {}   # absolute url -> /assets/xxx
used = set()
def local_for(url):
    url = url.split("#")[0]
    if url in assetmap: return assetmap[url]
    p = urllib.parse.urlparse(url)
    name = posixpath.basename(p.path) or "file"
    name = urllib.parse.unquote(name)
    name = re.sub(r"[^A-Za-z0-9._-]", "-", name)
    root, ext = os.path.splitext(name)
    if not ext:
        ext = {".js": ".js"}.get("", "")
    root = root[:60]
    cand = f"{root}{ext}"
    if cand in used:
        cand = f"{root}-{hashlib.md5(url.encode()).hexdigest()[:6]}{ext}"
    used.add(cand)
    sub = "css" if ext == ".css" else "js" if ext == ".js" else \
          "fonts" if ext in (".woff", ".woff2", ".ttf", ".otf", ".eot") else "img"
    local = f"/assets/{sub}/{cand}"
    assetmap[url] = local
    return local

def save_asset(url, data=None):
    local = local_for(url)
    if data is None:
        data = fetch(url)
    write(OUT + local, data)
    return local

# ---------- pages ----------
pages = ["/", "/quisuisje", "/institutions", "/cadeaux", "/prestations", "/infos", "/pratiques"]
html_pages = {}
for p in pages:
    html_pages[p] = fetch(SITE + p).decode("utf-8")

# discover extra internal links (CMS pages)
seen = set(pages)
queue = []
for html in html_pages.values():
    for m in re.finditer(r'href="(/[^"#][^"]*)"', html):
        h = m.group(1)
        if h not in seen and not h.startswith("//"):
            seen.add(h); queue.append(h)
for h in queue:
    try:
        html_pages[h] = fetch(SITE + h).decode("utf-8")
        pages.append(h)
    except Exception as e:
        print(f"  skip {h}: {e}")

print(f"\n{len(pages)} pages\n")

# ---------- collect assets from html ----------
URL_RE = re.compile(r'(?:https?:)?//(?:' + "|".join(re.escape(h) for h in ASSET_HOSTS) + r')/[^"\'\s)>]+')
asset_urls = set()
for html in html_pages.values():
    for m in URL_RE.finditer(html):
        u = m.group(0)
        if u.startswith("//"): u = "https:" + u
        asset_urls.add(u)

# ---------- css: download, then pull url() refs ----------
css_urls = sorted(u for u in asset_urls if ".css" in u)
css_bodies = {}
for u in css_urls:
    css_bodies[u] = fetch(u).decode("utf-8")

font_css_rules = []
for u, body in css_bodies.items():
    for m in re.finditer(r'url\(\s*[\'"]?([^\'")]+)[\'"]?\s*\)', body):
        ref = m.group(1)
        if ref.startswith("data:"): continue
        abs_u = urllib.parse.urljoin(u, ref)
        asset_urls.add(abs_u)

# ---------- google fonts -> local ----------
FAMILIES = [
    "Exo:ital,wght@0,100;0,200;0,300;0,400;0,500;0,600;0,700;0,800;0,900;1,100;1,200;1,300;1,400;1,500;1,600;1,700;1,800;1,900",
    "Bitter:ital,wght@0,400;0,700;1,400",
]
gf_css = ""
for fam in FAMILIES:
    url = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote(fam, safe=":;,@") + "&display=swap"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    gf_css += urllib.request.urlopen(req, timeout=60).read().decode("utf-8") + "\n"
# Droid Serif is retired from Google Fonts; its successor is Noto Serif. Alias it.
url = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote("Noto Serif:ital,wght@0,400;0,700;1,400;1,700", safe=":;,@") + "&display=swap"
req = urllib.request.Request(url, headers={"User-Agent": UA})
noto = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
gf_css += noto.replace("'Noto Serif'", "'Droid Serif'").replace('"Noto Serif"', '"Droid Serif"') + "\n"

def localize_font(m):
    u = m.group(1)
    save_asset(u)
    return "url(%s)" % assetmap[u]
gf_css = re.sub(r'url\((https://fonts\.gstatic\.com/[^)]+)\)', localize_font, gf_css)
write(OUT + "/assets/css/fonts.css", gf_css)
print("\nfonts.css written\n")

# ---------- download every asset ----------
for u in sorted(asset_urls):
    if u in css_bodies: continue
    try:
        save_asset(u)
    except Exception as e:
        print(f"  FAIL {u}: {e}")

# ---------- rewrite css and save ----------
for u, body in css_bodies.items():
    def repl(m):
        ref = m.group(1)
        if ref.startswith("data:"): return m.group(0)
        abs_u = urllib.parse.urljoin(u, ref)
        return "url(%s)" % assetmap.get(abs_u, ref)
    body = re.sub(r'url\(\s*[\'"]?([^\'")]+)[\'"]?\s*\)', repl, body)
    save_asset(u, body.encode("utf-8"))

# ---------- rewrite html ----------
def rewrite(html):
    def repl(m):
        u = m.group(0)
        full = "https:" + u if u.startswith("//") else u
        full = full.split("#")[0]
        return assetmap.get(full, u)
    html = URL_RE.sub(repl, html)
    # webfont.js loader -> local @font-face stylesheet
    html = html.replace(
        '<script src="/assets/js/webfont.js" type="text/javascript"></script>',
        '<link href="/assets/css/fonts.css" rel="stylesheet" type="text/css"/>')
    html = re.sub(r'<script type="text/javascript">WebFont\.load\(.*?\);?</script>',
                  '<script type="text/javascript">document.documentElement.className += " wf-active";</script>',
                  html, flags=re.S)
    html = html.replace("https://celie.webflow.io", "")
    return html

for p, html in html_pages.items():
    out = OUT + ("/index.html" if p == "/" else p.rstrip("/") + "/index.html")
    write(out, rewrite(html))
    print(f"  page {out}")

print(f"\ndone: {len(pages)} pages, {len(assetmap)} assets")

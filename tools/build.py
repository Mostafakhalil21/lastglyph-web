"""Builds the Last Glyph website into docs/ (GitHub Pages serves that folder).

    python tools/build.py

Needs `npm install` once (three.js and esbuild). Content lives in content/: site.json (links, Discord), patches.json (patch notes, newest first)
and devlog/*.md (posts with a small front matter). Static files come from src/.
To add a patch: put a new entry at the top of patches.json; tags are new, buff, nerf, removed,
fix and change. To add a post: a new .md file in content/devlog. Then run this again.
"""
import datetime
import html
import json
import os
import re
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs")
SITE = json.load(open(os.path.join(ROOT, "content", "site.json"), encoding="utf-8"))

# a short fingerprint of the CSS and JS, added as ?v= so phones fetch new files after an update
# instead of keeping old cached ones (GitHub Pages lets browsers cache for 10 minutes)
def _fingerprint():
    import hashlib
    h = hashlib.sha1()
    for rel in ("src/css/site.css", "src/js/site.js", "js-src/common.js", "js-src/warp.js"):
        with open(os.path.join(ROOT, rel), "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:8]


VER = _fingerprint()
PATCHES = json.load(open(os.path.join(ROOT, "content", "patches.json"), encoding="utf-8"))
TAGS = {"new": "NEW", "buff": "BUFF", "nerf": "NERF", "removed": "REMOVED", "fix": "FIX", "change": "CHANGE"}
PILL = {"new": "p-new", "buff": "p-buff", "nerf": "p-nerf", "removed": "p-gone", "fix": "p-fix", "change": "p-change"}
e = html.escape

DISCORD_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.317 4.37a19.79 19.79 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.865-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.74 19.74 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.058a.082.082 0 0 0 .031.056 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028c.462-.63.874-1.295 1.226-1.994a.076.076 0 0 0-.042-.106 13.1 13.1 0 0 1-1.872-.892.077.077 0 0 1-.008-.128c.126-.094.252-.192.372-.291a.074.074 0 0 1 .078-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.009c.12.099.246.198.373.292a.077.077 0 0 1-.007.128 12.3 12.3 0 0 1-1.873.891.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.029 19.84 19.84 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.03zM8.02 15.33c-1.182 0-2.157-1.085-2.157-2.419 0-1.333.956-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z"/></svg>')
PLAY_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#00d7fe" d="M3.6 2.3 13.2 12l-9.6 9.7a1.6 1.6 0 0 1-.6-1.3V3.6c0-.5.2-1 .6-1.3z"/>'
            '<path fill="#00f076" d="m16.6 8.6-3.4 3.4-9.6-9.7c.4-.3 1-.4 1.6-.1z"/><path fill="#ff3a44" d="m16.6 15.4-11.4 6.4c-.6.3-1.2.2-1.6-.1l9.6-9.7z"/>'
            '<path fill="#ffd500" d="m20.3 10.6-3.7-2-3.4 3.4 3.4 3.4 3.7-2.1c1-.6 1-2.1 0-2.7z"/></svg>')

APPLE_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M16.37 12.62c-.02-2.3 1.88-3.4 1.96-3.46-1.07-1.56-2.73-1.77-3.32-1.8-1.41-.14-2.76.83-3.47.83-.72 0-1.82-.81-3-.79-1.54.02-2.96.9-3.75 2.27-1.6 2.78-.41 6.9 1.15 9.15.76 1.1 1.67 2.34 2.86 2.3 1.15-.05 1.58-.74 2.97-.74 1.38 0 1.77.74 2.98.72 1.23-.02 2.01-1.12 2.76-2.23.87-1.28 1.23-2.52 1.25-2.58-.03-.01-2.4-.92-2.39-3.67zM14.1 5.86c.63-.77 1.06-1.83.94-2.89-.91.04-2.01.61-2.66 1.37-.58.67-1.1 1.76-.96 2.8 1.01.08 2.05-.52 2.68-1.28z"/></svg>')


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return "%d %s %d" % (d.day, d.strftime("%B"), d.year)


def vid(version):
    return "v" + version.replace(".", "-")


# --- a small Markdown reader (headings, paragraphs, lists, quotes, images, links, bold, italic, code) ---

def inline(text):
    out = e(text, quote=False)
    out = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", lambda m: '<img src="%s" alt="%s" loading="lazy">' % (m.group(2), m.group(1)), out)
    out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", out)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return out


def markdown(src):
    blocks, out = re.split(r"\n\s*\n", src.strip()), []
    for b in blocks:
        lines = b.strip().splitlines()
        if b.startswith("### "):
            out.append("<h3>%s</h3>" % inline(b[4:].strip()))
        elif b.startswith("## "):
            out.append("<h2>%s</h2>" % inline(b[3:].strip()))
        elif all(l.lstrip().startswith(("- ", "* ")) for l in lines):
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % inline(l.lstrip()[2:]) for l in lines))
        elif all(l.startswith(">") for l in lines):
            out.append("<blockquote>%s</blockquote>" % inline(" ".join(l[1:].strip() for l in lines)))
        else:
            out.append("<p>%s</p>" % inline(" ".join(l.strip() for l in lines)))
    return "\n".join(out)


def read_posts():
    folder = os.path.join(ROOT, "content", "devlog")
    posts = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()
        m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
        meta = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        meta["slug"] = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", name[:-3])
        meta["body"] = markdown(m.group(2))
        posts.append(meta)
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return posts


POSTS = read_posts()


# --- the page around every page ----------------------------------------------------------

def page(path, title, desc, body, mode="ambient", image="img/og.jpg", kind="website"):
    depth = path.count("/")
    root = "../" * depth
    url = SITE["url"] + "/" + (path[:-len("index.html")] if path.endswith("index.html") else path)
    discord = SITE.get("discord", "")
    discord_link = ('<a class="icon-btn" href="%s" target="_blank" rel="noopener" aria-label="Join our Discord" title="Discord">%s</a>'
                    % (e(discord), DISCORD_SVG) if discord else
                    '<a class="icon-btn" href="%s#community" aria-label="Discord, coming soon" title="Discord: coming soon">%s</a>'
                    % (root, DISCORD_SVG))
    loading = '<div class="loading" id="load" style="transform:scaleX(.08)"></div>' if mode == "full" else ""
    return f"""<!DOCTYPE html>
<html lang="en" data-root="{root}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="Last Glyph">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{SITE['url']}/{image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#05040d">
<link rel="icon" type="image/png" sizes="32x32" href="{root}img/favicon-32.png">
<link rel="apple-touch-icon" href="{root}img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Exo+2:ital,wght@1,700;1,800;1,900&family=Inter:wght@400;600;700;800&display=swap">
<link rel="stylesheet" href="{root}css/site.css?v={VER}">
<script defer src="{root}js/site.js?v={VER}"></script>
<script defer src="{root}js/warp.js?v={VER}"></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<canvas id="bg" data-mode="{mode}" aria-hidden="true"></canvas>
{loading}
<header class="nav"><div class="wrap">
  <a class="brand" href="{root or './'}"><img src="{root}img/icon.png" alt="" width="38" height="38"><span>Last Glyph</span></a>
  <nav class="links" aria-label="Sections"><a href="{root}#game">Game</a><a href="{root}#trailer">Trailer</a><a href="{root}patch-notes/">Patch notes</a><a href="{root}devlog/">Devlog</a></nav>
  {discord_link}
  {store_button()}
</div></header>
<main id="main">
{body}
</main>
<footer class="band"><div class="wrap">
  <span>&copy; {datetime.date.today().year} {e(SITE['company'])}</span>
  <a href="{root}patch-notes/">Patch notes</a><a href="{root}devlog/">Devlog</a>
  <a href="{SITE['legal']}/privacy/">Privacy</a><a href="{SITE['legal']}/terms/">Terms</a><a href="{SITE['legal']}/support/">Support</a>
  <a href="{SITE['legal']}/delete-account/">Delete your account</a>
  <span>{e(SITE['email'])}</span>
</div></footer>
</body>
</html>
"""


def play_button(root=""):
    return f'<a class="play" href="{e(SITE["play"])}">{PLAY_SVG}<span><small>COMING SOON TO</small><b>Google Play</b></span></a>'


def store_button(root=""):
    return (f'<a class="play" href="{e(SITE["appstore"])}" target="_blank" rel="noopener">{APPLE_SVG}'
            '<span><small>DOWNLOAD ON THE</small><b>App Store</b></span></a>')


def patch_rows(notes):
    return "".join('<div class="row" data-tag="%s"><span class="pill %s">%s</span><span>%s</span></div>'
                   % (n["tag"], PILL[n["tag"]], TAGS[n["tag"]], e(n["text"])) for n in notes)


def post_card(p, root):
    return (f'<a class="post" href="{root}devlog/{p["slug"]}/"><img src="{root}img/{e(p["cover"])}" alt="" loading="lazy">'
            f'<div><span>{nice_date(p["date"])} · {e(p["tag"])}</span><h3>{e(p["title"])}</h3></div></a>')


def community(root):
    discord = SITE.get("discord", "")
    button = (f'<a class="discord-btn" href="{e(discord)}" target="_blank" rel="noopener">{DISCORD_SVG}Join the Discord</a>' if discord
              else f'<span class="discord-btn" aria-disabled="true">{DISCORD_SVG}Discord opens soon</span>')
    return f"""<section class="band" id="community"><div class="wrap panel rise community">
  <div><h2>Join the crew.</h2><p class="lead">Talk tactics, share your best runs, report bugs and hear about updates first.</p></div>
  {button}
</div></section>"""


# --- the pages ---------------------------------------------------------------------------

def home():
    latest = PATCHES[0]
    body = f"""<section class="band hero"><div class="wrap">
  <h1><img class="logo" src="img/logo.png" alt="Last Glyph" width="900" height="508"></h1>
  <p class="soon"><span class="soon-dot" aria-hidden="true"></span><span class="soon-txt" data-word="AVAILABLE NOW" aria-label="Available now">AVAILABLE NOW</span><span class="soon-sub">on the App Store</span></p>
  <p class="tag">{e(SITE['tagline'])}</p>
  <div class="ctas">{store_button()}{play_button()}<a class="ghost" href="#trailer"><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M7 4v16l13-8z"/></svg>Watch the trailer</a></div>
  <div class="scrollhint"><i></i>Scroll to fly</div>
</div></section>
<div class="spacer"></div>
<section class="band" id="game"><div class="wrap"><div class="panel rise side">
  <h2>Every word is a shot.</h2>
  <p class="lead">Enemy ships pour in, each carrying a word. Type it and your ship fires. Chain words for combos, pick upgrade cards between waves, and call in attacks when the swarm gets thick.</p>
  <div class="feats">
    <div class="feat"><b>20</b><span>galaxies, each with its own words and music</span></div>
    <div class="feat"><b>27</b><span>upgrade cards to build every run your way</span></div>
    <div class="feat"><b>NOVA</b><span>plus Thunder, Black hole, Wingman and Rewind attacks</span></div>
  </div>
</div></div></section>
<div class="spacer"></div>
<section class="band" id="trailer"><div class="wrap panel rise trailer">
  <div>
    <h2>See it move.</h2>
    <p class="lead">One minute of real gameplay, with the game's own music.</p>
  </div>
  <div class="phone" id="player">
    <video id="video" src="video/last-glyph-trailer.mp4" poster="video/trailer-poster.jpg" preload="metadata" playsinline controls controlslist="nodownload nofullscreen noremoteplayback" disablepictureinpicture aria-label="Last Glyph trailer"></video>
    <button class="bigplay" type="button" aria-label="Play the trailer"><svg viewBox="0 0 24 24"><path d="M6 4v16l14-8z"/></svg></button>
  </div>
</div></section>
<section class="band" id="patch"><div class="wrap panel rise">
  <h2>Latest patch</h2>
  <div class="patch">
    <div class="ver"><b>{e(latest['version'])}</b><span>{e(latest['title'])} · {nice_date(latest['date'])}</span></div>
    {patch_rows(latest['notes'])}
  </div>
  <a class="more" href="patch-notes/">All patch notes &rarr;</a>
</div></section>
<section class="band" id="devlog"><div class="wrap rise">
  <h2>Devlog</h2>
  <div class="posts">{''.join(post_card(p, '') for p in POSTS[:3])}</div>
  <a class="more" href="devlog/">All posts &rarr;</a>
</div></section>
{community('')}"""
    return page("index.html", "Last Glyph: the space typing shooter", SITE["description"], body, mode="full")


def patch_notes():
    counts = {t: sum(1 for p in PATCHES for n in p["notes"] if n["tag"] == t) for t in TAGS}
    chips = '<button class="chip" type="button" data-filter="all" aria-pressed="true">All</button>' + "".join(
        f'<button class="chip" type="button" data-filter="{t}" aria-pressed="false">{TAGS[t].title()} ({counts[t]})</button>'
        for t in TAGS if counts[t])
    versions = "".join(f"""<article class="panel" id="{vid(p['version'])}">
  <div class="ver"><h3>{e(p['version'])}</h3><span>{e(p['title'])} · {nice_date(p['date'])}</span><a href="#{vid(p['version'])}" aria-label="Link to {e(p['version'])}">#</a></div>
  {patch_rows(p['notes'])}
</article>""" for p in PATCHES)
    body = f"""<section class="band pagehead"><div class="wrap">
  <h1>Patch notes</h1>
  <p>Every update to Last Glyph: what's new, what got stronger, what got weaker, what's gone and what's fixed.</p>
  <div class="chips" role="group" aria-label="Show only">{chips}</div>
  <div class="versions" id="versions">{versions}</div>
  <p class="empty" id="empty">No changes of this kind yet.</p>
</div></section>"""
    return page("patch-notes/index.html", "Patch notes · Last Glyph", "Every Last Glyph update: new features, buffs, nerfs, removals and fixes.", body)


def devlog_index():
    body = f"""<section class="band pagehead"><div class="wrap">
  <h1>Devlog</h1>
  <p>News and behind-the-scenes from the making of Last Glyph.</p>
  <div class="posts">{''.join(post_card(p, '../') for p in POSTS)}</div>
</div></section>"""
    return page("devlog/index.html", "Devlog · Last Glyph", "News and behind-the-scenes from the making of Last Glyph.", body)


def devlog_post(i, p):
    newer = POSTS[i - 1] if i > 0 else None
    older = POSTS[i + 1] if i + 1 < len(POSTS) else None
    pager = '<nav class="pager" aria-label="More posts">%s%s</nav>' % (
        f'<a class="ghost" href="../{older["slug"]}/">&larr; {e(older["title"])}</a>' if older else "<span></span>",
        f'<a class="ghost" href="../{newer["slug"]}/">{e(newer["title"])} &rarr;</a>' if newer else "")
    body = f"""<section class="band pagehead"><div class="wrap"><article class="article panel">
  <a class="crumb" href="../">&larr; Devlog</a>
  <h1>{e(p['title'])}</h1>
  <p class="meta">{nice_date(p['date'])} · {e(p['tag'])}</p>
  <img class="cover" src="../../img/{e(p['cover'])}" alt="">
  <div class="prose">{p['body']}</div>
  {pager}
</article></div></section>"""
    return page(f"devlog/{p['slug']}/index.html", f"{p['title']} · Last Glyph devlog", p.get("summary", ""), body,
                image="img/" + p["cover"], kind="article")


def not_found():
    body = """<section class="band pagehead"><div class="wrap">
  <h1>Lost in space.</h1>
  <p>This page doesn't exist. It may have drifted into a black hole.</p>
  <div class="ctas" style="margin-top:22px"><a class="ghost" href="/">Back to the home page</a></div>
</div></section>"""
    return page("404.html", "Page not found · Last Glyph", "This page doesn't exist.", body).replace('data-root=""', 'data-root="/"').replace('href="img/', 'href="/img/').replace('href="css/', 'href="/css/').replace('src="js/', 'src="/js/').replace('src="img/', 'src="/img/')


# --- write it all ------------------------------------------------------------------------

def write(path, text):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8", newline="\n").write(text)


def main():
    # pages are made again from scratch; static files are copied only when they changed
    # (a video a local server is still sending can't be replaced on Windows)
    for folder in ("devlog", "patch-notes"):
        shutil.rmtree(os.path.join(OUT, folder), ignore_errors=True)
    src = os.path.join(ROOT, "src")
    for base, _, files in os.walk(src):
        for name in files:
            a = os.path.join(base, name)
            b = os.path.join(OUT, os.path.relpath(a, src))
            if os.path.exists(b) and os.path.getsize(a) == os.path.getsize(b) and os.path.getmtime(b) >= os.path.getmtime(a):
                continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            shutil.copy2(a, b)
    # the 3D scene and three.js in one file the site serves itself (no outside scripts)
    esbuild = os.path.join(ROOT, "node_modules", ".bin", "esbuild.cmd" if os.name == "nt" else "esbuild")
    subprocess.run([esbuild, os.path.join(ROOT, "js-src", "warp.js"), "--bundle", "--minify", "--format=iife",
                    "--target=es2020", "--legal-comments=none", "--outfile=" + os.path.join(OUT, "js", "warp.js")],
                   check=True)
    write("index.html", home())
    write("patch-notes/index.html", patch_notes())
    write("devlog/index.html", devlog_index())
    for i, p in enumerate(POSTS):
        write(f"devlog/{p['slug']}/index.html", devlog_post(i, p))
    write("404.html", not_found())
    urls = ["", "patch-notes/", "devlog/"] + [f"devlog/{p['slug']}/" for p in POSTS]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{SITE['url']}/{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE['url']}/sitemap.xml\n")
    write("CNAME", SITE["url"].split("//", 1)[1] + "\n")
    write(".nojekyll", "")
    print("built", len(urls), "pages into", OUT)


main()

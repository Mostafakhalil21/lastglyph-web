"""Copies docs/ into preview/ shaped for a claude.ai artifact preview: models as glTF .json
(the artifact host serves no .glb), and folder links spelled out as .../index.html."""
import base64
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(ROOT, "docs"), os.path.join(ROOT, "preview")
shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(SRC, OUT, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.glb", "CNAME", ".nojekyll", "404.html", "sitemap.xml", "robots.txt"))
for name in os.listdir(os.path.join(SRC, "models")):  # the .glb bytes as base64 (see fetchModel in js-src/common.js)
    glb = open(os.path.join(SRC, "models", name), "rb").read()
    json.dump({"glb": base64.b64encode(glb).decode()}, open(os.path.join(OUT, "models", name[:-4] + ".json"), "w"))
files = []
for base, _, names in os.walk(OUT):
    for n in names:
        p = os.path.join(base, n)
        if n.endswith(".html"):
            t = open(p, encoding="utf-8").read()
            t = re.sub(r'href="((?:\.\./)*(?:[a-z0-9-]+/)*)(#[a-z0-9-]*)?"',
                       lambda m: 'href="%s%s"' % ((m.group(1) or "") + "index.html", m.group(2) or "")
                       if (m.group(1) or m.group(2)) is not None and not (m.group(1) == "" and m.group(2)) else m.group(0), t)
            t = t.replace('href="./"', 'href="index.html"').replace('<html lang="en" ', '<html lang="en" data-models="json" ', 1)
            open(p, "w", encoding="utf-8").write(t)
        files.append({"as": os.path.relpath(p, OUT).replace(os.sep, "/"), "path": p})
home = os.path.join(OUT, "index.html")
t = open(home, encoding="utf-8").read()
t = t.replace("</title>", '</title>\n<meta name="claude:search" content="A preview of the Last Glyph game website: a 3D hero ship flies at warp speed while enemy words are typed and shot down, with a trailer in a phone-shaped player, a screenshot gallery, patch notes and a devlog. Dark space look with neon glow, like a mobile game launch site.">', 1)
open(home, "w", encoding="utf-8").write(t)
json.dump(files, open(os.path.join(ROOT, "preview-files.json"), "w"), indent=0)
print(len(files), "files")

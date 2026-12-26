#!/usr/bin/env python3
"""Builds lamagroup.app, the LAMA GROUP LLC site, into docs/ (GitHub Pages serves main:/docs). Standard library only.

What the site is for:
  1. One home for every app that has no domain of its own: each gets a folder (lamagroup.app/<app>/) with its landing,
     privacy and help pages. The app's own repo builds those pages; this script copies them in (APPS_HOSTED).
  2. The company page at /: proof of who makes the apps (store reviewers, Meta domain verification, a buyer checking the
     seller "LAMA GROUP LLC" they saw in the store) and one link to each app's site.

    python3 build.py            # build docs/
    python3 build.py --check    # build, then check links, one h1, well-formed pages

Adding an app:
  - it has its own domain → add it to APPS with that url.
  - it doesn't → build its site with root paths under "/<folder>/", add it to APPS_HOSTED and APPS (url "/<folder>/").
"""
import html
import json
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
SRC = ROOT / "src"
PROJECTS = ROOT.parent

SITE = "https://lamagroup.app"
COMPANY = "LAMA GROUP LLC"
EMAIL = "hello@lamagroup.app"   # catch-all forwarding on lamagroup.app sends every address to the owner
UPDATED = "2026-12-17"

# folder on this site → the folder its own repo builds (pages written with root paths under /<folder>/)
APPS_HOSTED = {
    "examen-contratista": PROJECTS / "examen-cslb" / "site" / "public",
}

# Newest first. icon: src/icons/<file>, 180x180. lang: the language the app teaches in, for the lang attribute.
APPS = [
    {"name": "Examen Contratista CA", "url": "/examen-contratista/", "icon": "examen-contratista.png", "lang": "en",
     "what": "Prep for California’s CSLB Law and Business exam, in Spanish or English.",
     "for": "California contractor license applicants"},
    {"name": "RoadCopy", "url": "https://roadcopy.com/", "icon": "roadcopy.com.png", "lang": "en",
     "what": "English for truck drivers: practice the DOT roadside English check, explained in Spanish.",
     "for": "Spanish-speaking truck drivers"},
    {"name": "Examen FL", "url": "https://examendemanejoflorida.com/", "icon": "examendemanejoflorida.com.png", "lang": "en",
     "what": "Practice the Florida permit test in English, with every explanation in Spanish.",
     "for": "Spanish speakers getting a Florida license"},
    {"name": "American Accent Decoded", "url": "https://americanaccentdecoded.com/", "icon": "americanaccentdecoded.com.png",
     "lang": "en", "what": "American accent training: 69 patterns you can hear, read and say.",
     "for": "English learners"},
    {"name": "Tuckleaf", "url": "https://tuckleaf.com/", "icon": "tuckleaf.com.png", "lang": "en",
     "what": "A vocabulary notebook: save new words with the sentence you found them in.",
     "for": "readers learning new words"},
]

CSS = (":root{--ink:#1d1d1f;--mute:#5b5b60;--line:#e4e4e8;--bg:#fff;--card:#f6f6f8;--link:#0b57d0}"
       "@media(prefers-color-scheme:dark){:root{--ink:#f2f2f4;--mute:#a7a7ad;--line:#2e2e33;--bg:#111113;--card:#1b1b1f;--link:#8ab4f8}}"
       "*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}"
       "body{margin:0;font:17px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}"
       ".wrap{max-width:44rem;margin:0 auto;padding:0 1.25rem}"
       "header{padding:1.25rem 0;border-bottom:1px solid var(--line)}header .wrap{font-weight:700;letter-spacing:.02em}"
       "h1{font-size:1.9rem;line-height:1.2;margin:2.25rem 0 .5rem}h2{font-size:1.15rem;margin:2.25rem 0 .75rem}"
       ".lead{color:var(--mute);margin:0 0 1rem}"
       "ul.apps{list-style:none;padding:0;margin:0;display:grid;gap:.75rem}"
       ".apps a{display:flex;gap:1rem;align-items:center;padding:1rem;border:1px solid var(--line);border-radius:14px;background:var(--card);color:inherit;text-decoration:none}"
       ".apps a:hover,.apps a:focus-visible{border-color:var(--link)}"
       ".apps img{width:60px;height:60px;border-radius:14px;flex:none}"
       ".apps strong{display:block;font-size:1.05rem}.apps span{display:block;color:var(--mute);font-size:.95rem}"
       "a{color:var(--link)}footer{margin:3rem 0 2rem;padding-top:1rem;border-top:1px solid var(--line);color:var(--mute);font-size:.9rem}"
       ".skip{position:absolute;left:-999px}.skip:focus{left:1rem;top:1rem;background:var(--bg);padding:.5rem}")


def esc(s):
    return html.escape(s, quote=True)


def head(path, title, desc, noindex=False, ld=None):
    url = SITE + path
    tags = [
        '<!DOCTYPE html><html lang="en-US"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
        '<meta name="robots" content="noindex">' if noindex else f'<link rel="canonical" href="{url}">',
        f'<meta property="og:type" content="website"><meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">',
        f'<meta property="og:site_name" content="{COMPANY}">',
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        f"<style>{CSS}</style>",
    ]
    if ld:
        tags.append(f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')
    return "".join(tags) + "</head>"


def shell(main):
    return ('<body><a class="skip" href="#main">Skip to content</a>'
            f'<header><div class="wrap">{COMPANY}</div></header>'
            f'<main id="main" class="wrap">{main}</main>'
            f'<footer class="wrap"><p>© 2026 {COMPANY} · <a href="mailto:{EMAIL}">{EMAIL}</a></p></footer>'
            "</body></html>")


def home():
    items = "".join(
        f'<li><a href="{esc(a["url"])}"><img src="/icons/{a["icon"]}" width="60" height="60" alt="">'
        f'<div><strong>{esc(a["name"])}</strong><span>{esc(a["what"])}</span></div></a></li>'
        for a in APPS)
    main = ("<h1>Apps by LAMA GROUP LLC</h1>"
            '<p class="lead">We make study apps for iPhone and Android: exam prep, English for work, and vocabulary. '
            "Pick an app for its page, privacy policy and help.</p>"
            f'<h2>Our apps</h2><ul class="apps">{items}</ul>'
            f'<h2>Contact</h2><p>Questions about any app: <a href="mailto:{EMAIL}">{EMAIL}</a>. '
            "Each app’s help page has its own address too.</p>")
    ld = {"@context": "https://schema.org", "@type": "Organization", "name": COMPANY, "url": SITE + "/",
          "email": EMAIL, "logo": SITE + "/icons/" + APPS[0]["icon"],
          "brand": [{"@type": "Brand", "name": a["name"]} for a in APPS],
          "sameAs": [a["url"] for a in APPS if a["url"].startswith("http")]}
    doc = head("/", f"{COMPANY}: study apps for iPhone and Android",
               "LAMA GROUP LLC makes Examen Contratista CA, RoadCopy, Examen FL, American Accent Decoded and Tuckleaf: "
               "study apps for iPhone and Android.", ld=ld) + shell(main)
    (OUT / "index.html").write_text(doc)


def not_found():
    links = "".join(f'<li><a href="{esc(a["url"])}">{esc(a["name"])}</a></li>' for a in APPS)
    main = ('<h1>Page not found <span lang="es">· Página no encontrada</span></h1>'
            '<p>This page doesn’t exist. <a href="/">Go to the home page</a>, or to an app:</p>'
            f"<ul>{links}</ul>")
    (OUT / "404.html").write_text(head("/404.html", f"Page not found | {COMPANY}", "Page not found.", noindex=True) + shell(main))


def hosted():
    for folder, src in APPS_HOSTED.items():
        if not (src / "index.html").exists():
            sys.exit(f"{src} has no index.html: build that app's site first")
        shutil.copytree(src, OUT / folder)


def sitemaps():
    maps = [f"{SITE}/sitemap-home.xml"] + [f"{SITE}/{f}/sitemap.xml" for f in APPS_HOSTED]
    (OUT / "sitemap-home.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>{SITE}/</loc><lastmod>{UPDATED}</lastmod></url></urlset>")
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<sitemap><loc>{m}</loc></sitemap>" for m in maps) + "</sitemapindex>")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\n" + "".join(f"Sitemap: {m}\n" for m in [f"{SITE}/sitemap.xml"]))


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(SRC / "icons", OUT / "icons")
    shutil.copyfile(SRC / "favicon.svg", OUT / "favicon.svg")
    (OUT / "CNAME").write_text("lamagroup.app\n")
    (OUT / ".nojekyll").write_text("")
    home()
    not_found()
    hosted()
    sitemaps()
    print(f"built {OUT} with {len(APPS)} apps, hosting {', '.join(APPS_HOSTED)}")


class Checker(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.errors, self.h1, self.refs = [], [], 0, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.h1 += tag == "h1"
        for k in ("href", "src"):
            if a.get(k, "").startswith("/") and not a[k].startswith("//"):
                self.refs.append(a[k])
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"</{tag}> closes {self.stack[-1:] or 'nothing'}")
        else:
            self.stack.pop()


def check():
    problems = []
    for f in sorted(OUT.rglob("*.html")):
        if re.fullmatch(r"google[0-9a-f]{16}\.html", f.name):
            continue   # Search Console's ownership file: a line of text, not a page
        c = Checker()
        c.feed(f.read_text())
        rel = f.relative_to(OUT)
        if c.errors or c.stack:
            problems.append(f"{rel}: {c.errors[:2]} {c.stack}")
        if c.h1 != 1:
            problems.append(f"{rel}: {c.h1} h1")
        for r in c.refs:
            p = r.split("#")[0]
            t = OUT / p.strip("/") / "index.html" if p.endswith("/") else OUT / p.strip("/")
            if p and not t.exists():
                problems.append(f"{rel}: {r} not found")
    for a in APPS:
        if not (SRC / "icons" / a["icon"]).exists():
            problems.append(f"icon missing: {a['icon']}")
    print("check: " + ("ok" if not problems else f"{len(problems)} problems"))
    for p in problems:
        print("  " + p)
    return not problems


if __name__ == "__main__":
    build()
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)

"""Build the public site: index page, one static page per project, open data files, and the
files search and answer engines read (sitemap, robots, llms.txt, structured data).
usage: build_site.py site/template.html data/items.json public/ data/water.json"""
import csv, datetime as dt, hashlib, html, io, json, pathlib, re, shutil, sys

SITE = "https://ry-ops.github.io/twinports-dev-tracker/"
NAME = "Twin Ports development tracker"
tpl_p, items_p, out_p, water_p = sys.argv[1:5]
out = pathlib.Path(out_p); (out / "p").mkdir(parents=True, exist_ok=True)
today = dt.date.today()
items = json.load(open(items_p))
for i in items:
    i["id"] = hashlib.sha1(f'{i.get("city")}|{i.get("meeting_date")}|{i.get("file")}|{i.get("title")}'.encode()).hexdigest()[:8]
    i.setdefault("body", "Planning Commission")
e = lambda s: html.escape(str(s or ""), quote=True)
fmt = lambda s: dt.date.fromisoformat(s).strftime("%B %-d, %Y")
STATE = {"Duluth": "MN", "Hermantown": "MN", "Superior": "WI"}

# group a project's several approvals at one meeting into one page (mirrors the page script)
groups = {}
for i in items:
    key = "|".join(map(str, [i["city"], i["meeting_date"], i.get("applicant") or i["title"], i.get("location")])) if i.get("lead") else i["id"]
    g = groups.setdefault(key, {**i, "types": [], "ids": []})
    if i["type"] not in g["types"]: g["types"].append(i["type"])
    g["ids"].append(i["id"])
projects = sorted([g for g in groups.values() if g.get("lead")], key=lambda g: g["meeting_date"], reverse=True)
upcoming = [g for g in projects if g["meeting_date"] > today.isoformat()]

def headline(g):
    return g.get("applicant") or g["action"]

def sentence(g):
    who = g.get("applicant") or "An applicant"
    if g.get("record") == "permit":
        at = f' at {g["location"]}' if g.get("location") else ""
        return (f'{who} has filed for a construction site stormwater permit for {g["action"]}{at} in {g["city"]}, {STATE[g["city"]]}. '
                f'The state needs one before any site of an acre or more is disturbed. '
                f'The application was received on {fmt(g["meeting_date"])}.')
    when = "is on" if g["meeting_date"] > today.isoformat() else "was on"
    what = g["action"][0].lower() + g["action"][1:] if g["action"] and g["action"] != g["title"] else ""
    ts = [("an " if t[0].lower() in "aeiou" else "a ") + t.lower() for t in g["types"]]
    types = ts[0] if len(ts) == 1 else ", ".join(ts[:-1]) + " and " + ts[-1]
    at = f' at {g["location"]}' if g.get("location") else ""
    return (f'{who} {"has applied for" if g["city"] != "Superior" else "is before the city for"} {types}'
            f'{" for " + what if what else ""}{at} in {g["city"]}, {STATE[g["city"]]}. '
            f'The item {when} the {g["body"]} agenda for {fmt(g["meeting_date"])}.')

# ---------- project pages ----------
PAGE_CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#081a20);--ink:light-dark(#0d2a33,#e3eef1);--mut:light-dark(#4b6770,#94adb5);--lake:light-dark(#0b4f5c,#0a3a44);--hull:#e03c28;--line:light-dark(#d3e1e4,#1f3d46);--ice:light-dark(#eef5f6,#0e252c)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 Inter,system-ui,sans-serif}
a{color:inherit}:root{--gut:20px}@media(min-width:760px){:root{--gut:28px}}@media(min-width:1000px){:root{--gut:32px}}.wrap{max-width:860px;margin:0 auto;padding-inline:max(var(--gut),env(safe-area-inset-left)) max(var(--gut),env(safe-area-inset-right))}
header{background:var(--lake);color:#fff;padding:10px 0}header .wrap{display:flex;align-items:center;gap:10px}
header a{display:inline-flex;align-items:center;text-decoration:none;font:750 15px/1.15 Archivo,sans-serif;font-stretch:112%;text-transform:uppercase;letter-spacing:.06em;margin-inline-end:auto;min-height:44px}
header select{flex:none;min-height:44px;padding:6px 10px;font:15px Inter,sans-serif;border-radius:12px;border:1px solid rgb(255 255 255/.35);background:rgb(255 255 255/.1);color:#fff}
header option{color:var(--ink);background:var(--bg)}
main{padding:28px 0 40px}.crumb{font-size:14px;color:var(--mut)}
h1{font:800 clamp(28px,5vw,44px)/1.08 Archivo,sans-serif;font-stretch:115%;margin:10px 0 14px}
.lede{font-size:19px;max-width:66ch}
dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px 18px;margin:22px 0;padding:18px;background:var(--ice);border-radius:14px}
dt{color:var(--mut)}dd{margin:0}
.tag{display:inline-block;font-size:13px;font-weight:600;padding:2px 10px;border-radius:99px;background:var(--hull);color:#fff;margin-inline-end:6px}
blockquote{margin:18px 0;padding:12px 16px;border-inline-start:4px solid var(--line);color:var(--mut)}
.btn{display:inline-block;margin-top:8px;padding:10px 16px;border-radius:99px;background:var(--lake);color:#fff;text-decoration:none;font-weight:600}
h2{font:750 22px Archivo,sans-serif;font-stretch:110%;margin:30px 0 8px}ul{padding-inline-start:20px}
footer{border-top:1px solid var(--line);padding:20px 0;font-size:14px;color:var(--mut)}
.maker{display:flex;flex-wrap:wrap;align-items:center;gap:4px 18px;margin-top:12px}.maker a{display:inline-flex;align-items:center;gap:8px;min-height:44px}
.maker .by{margin-inline-end:auto;font-weight:600;text-decoration:none;color:var(--ink)}.maker svg{height:26px;width:auto}"""

RYOPS = ('<svg viewBox="0 0 163.493 180.469" aria-hidden="true"><path fill="currentColor" d="M163.493,180.469 L115.321,123.885 C137.657,113.618 153.212,91.047 '
         '153.212,64.898 C153.212,29.114 124.1,0 88.315,0 L69.534,0 L43.993,0 L19.801,0 C19.757,0.156 19.707,0.308 19.664,0.463 L0,70.088 L22.217,70.088 '
         'L15.127,180.469 L71.548,66.602 L50.893,66.602 L61.189,29.787 L88.315,29.787 C107.675,29.787 123.427,45.538 123.427,64.898 C123.427,84.257 107.675,100.007 '
         '88.315,100.007 L61.993,100.007 L48.993,129.794 L76.352,129.794 L119.493,180.469Z"/></svg>')
MAKER = (f'<div class="maker"><a class="by" href="https://ry-ops.dev">{RYOPS}Built by ry-ops</a>'
         '<a href="https://ry-ops.dev">ry-ops.dev</a><a href="https://github.com/ry-ops">github.com/ry-ops</a></div>')
# applied before first paint, shared with the index page through localStorage
THEME_HEAD = "<script>try{const t=localStorage.getItem('tp-theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t}catch(e){}</script>"
THEME_PICK = ("""<select id="theme" aria-label="Color theme"><option value="auto">Auto</option><option value="light">Light</option><option value="dark">Dark</option></select>
<script>{const s=document.getElementById('theme'),d=document.documentElement;s.value=d.dataset.theme||'auto';s.addEventListener('input',()=>{const t=s.value;"""
              """if(t==='auto')delete d.dataset.theme;else d.dataset.theme=t;try{t==='auto'?localStorage.removeItem('tp-theme'):localStorage.setItem('tp-theme',t)}catch(e){}})}</script>""")

def meta(title, desc, url):
    return f"""<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<link rel="icon" href="{SITE}assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{SITE}assets/apple-touch-icon.png">
<meta name="theme-color" content="#0b4f5c">
<meta property="og:type" content="website"><meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}"><meta property="og:image" content="{SITE}assets/og-image.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">"""

def head(title, desc, url, extra=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
{meta(title, desc, url)}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,500..800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
{THEME_HEAD}
{extra}"""

by_loc = {}
for g in groups.values():
    if g.get("location"): by_loc.setdefault((g["city"], g["location"].lower()), []).append(g)

for g in projects:
    url = f"{SITE}p/{g['id']}.html"
    title = f'{headline(g)}: {g["location"] + ", " if g.get("location") else ""}{g["city"]}, {STATE[g["city"]]}'
    desc = sentence(g)[:300]
    place = {"@type": "Place", "name": g.get("location") or g["city"],
             "address": {"@type": "PostalAddress", "addressLocality": g["city"], "addressRegion": STATE[g["city"]], "addressCountry": "US",
                         **({"streetAddress": g["location"]} if g.get("location") and re.match(r"\d", g["location"]) else {})}}
    if g.get("lat"): place["geo"] = {"@type": "GeoCoordinates", "latitude": round(g["lat"], 5), "longitude": round(g["lon"], 5)}
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": url, "description": desc,
           "datePublished": g["meeting_date"], "dateModified": today.isoformat(), "about": place,
           "isBasedOn": g.get("source"), "publisher": {"@type": "Organization", "name": NAME, "url": SITE}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": NAME, "item": SITE},
              {"@type": "ListItem", "position": 2, "name": g["city"], "item": SITE + "#" + g["city"].lower()},
              {"@type": "ListItem", "position": 3, "name": headline(g), "item": url}]}]
    permit = g.get("record") == "permit"
    same = [o for o in by_loc.get((g["city"], (g.get("location") or "").lower()), []) if o["id"] != g["id"]]
    page = head(title, desc, url, f'<script type="application/ld+json">{json.dumps(ld)}</script>\n<style>{PAGE_CSS}</style>') + f"""</head>
<body>
<header><div class="wrap"><a href="../">{NAME}</a>{THEME_PICK}</div></header>
<main class="wrap">
<div class="crumb"><a href="../">All projects</a> › <a href="../#{g['city'].lower()}">{e(g['city'])}</a></div>
<h1>{e(headline(g))}</h1>
<p class="lede">{e(sentence(g))}</p>
<dl>
<dt>City</dt><dd>{e(g['city'])}, {STATE[g['city']]}</dd>
{f"<dt>Location</dt><dd>{e(g['location'])}</dd>" if g.get('location') else ''}
<dt>{'Source' if permit else 'Board'}</dt><dd>{e(g['body'])}</dd>
<dt>{'Filed' if permit else 'Meeting'}</dt><dd>{fmt(g['meeting_date'])}{' (upcoming)' if g in upcoming else ''}</dd>
<dt>Approvals</dt><dd>{''.join(f'<span class="tag">{e(t)}</span>' for t in g['types'])}</dd>
{f"<dt>Applicant</dt><dd>{e(g['applicant'])}</dd>" if g.get('applicant') else ''}
</dl>
<h2>From the {'permit record' if permit else 'agenda'}</h2>
<blockquote>{e(g['title'])}</blockquote>
{f'<a class="btn" href="{e(g["source"])}">Open the source {"permit record" if permit else "agenda"}</a>' if g.get('source') else ''}
{('<h2>Other items at this address</h2><ul>' + ''.join(f'<li>{fmt(o["meeting_date"])}: {e(o["action"])}</li>' for o in same) + '</ul>') if same else ''}
</main>
<footer><div class="wrap">Pulled automatically from public meeting agendas and permit records and checked daily. Check the source before relying on it. <a href="../">{NAME}</a>{MAKER}</div></footer>
</body>
</html>
"""
    (out / "p" / f"{g['id']}.html").write_text(page)

# ---------- index ----------
def static_card(g):
    return (f'<article class="card lead"><div class="row">{e(g["city"])} · {e(g["body"])} · {fmt(g["meeting_date"])}</div>'
            f'<h3><a href="p/{g["id"]}.html">{e(headline(g))}</a></h3><p>{e(g["action"])}</p>'
            f'<div class="row">{e(g.get("location") or "")}</div></article>')

top = projects[:5]
faq = [
    ("What is the Twin Ports development tracker?",
     f"A free, searchable list and map of development activity in Duluth and Hermantown, Minnesota and Superior, Wisconsin, pulled from city planning and council agendas. It currently lists {len(projects)} commercial projects and {len(groups)} agenda items from the past year."),
    ("How often is it updated?",
     "Every day. Each morning it checks the cities' agenda sites, including agendas already posted for meetings in the next 45 days, so new filings usually appear here before the meeting."),
    ("Which boards does it cover?",
     "Duluth Planning Commission; Hermantown Planning & Zoning Commission and Hermantown Economic Development Authority; Superior Plan Commission, Common Council and Redevelopment Authority. For Superior it also reads Wisconsin DNR construction stormwater permits."),
    ("What are the newest commercial projects?",
     " ".join(f"{headline(g)}: {g['action'][0].lower() + g['action'][1:]}{' at ' + g['location'] if g.get('location') else ''}, {g['city']} ({fmt(g['meeting_date'])})." for g in top)),
    ("What does it miss?",
     "Projects that need no public hearing, zoning change or license only appear in building permits, which none of these cities publishes in bulk. A new shop on land already zoned for it may never appear on an agenda. In Superior, Wisconsin's construction stormwater permits fill part of the gap: any site of an acre or more needs one, hearing or not."),
    ("Can I use the data?",
     f"Yes. The full list is published as JSON ({SITE}data/items.json) and CSV ({SITE}data/items.csv). It comes from public records; check the linked source agenda before relying on an item."),
]
faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
ld = [
    {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": SITE,
     "description": "Development activity in Duluth, Hermantown and Superior from public meeting agendas, updated daily."},
    {"@context": "https://schema.org", "@type": "Dataset", "name": "Twin Ports development agenda items",
     "description": "Development-related items from Duluth, Hermantown (MN) and Superior (WI) planning and council agendas, with location, applicant, approval type and source agenda.",
     "url": SITE, "dateModified": today.isoformat(), "isAccessibleForFree": True, "license": "https://creativecommons.org/publicdomain/zero/1.0/",
     "spatialCoverage": ["Duluth, MN", "Hermantown, MN", "Superior, WI"],
     "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": SITE + "data/items.json"},
                      {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": SITE + "data/items.csv"}]},
    {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
]
desc = (f"{len(projects)} commercial projects in Duluth, Hermantown and Superior from a year of city planning agendas, "
        f"with a map, search and source links. Updated daily.")
tpl = open(tpl_p).read()
title = f"{NAME}: what's being built in Duluth, Hermantown and Superior"
page = (tpl.replace("<!--HEAD-->", meta(title, desc, SITE) + f'\n<script type="application/ld+json">{json.dumps(ld)}</script>')
       .replace("<title>Twin Ports development tracker</title>", f"<title>{e(title)}</title>")
       .replace("<!--STATIC-->", "".join(static_card(g) for g in projects[:40]))
       .replace("<!--FAQ-->", faq_html)
       .replace("/*DATA*/[]", json.dumps(items, separators=(",", ":")).replace("</", "<\\/"))
       .replace("/*WATER*/[]", open(water_p).read())
       .replace("/*BUILTISO*/", today.isoformat()))
(out / "index.html").write_text(page)

# ---------- assets, data, crawler files ----------
shutil.copytree(pathlib.Path(tpl_p).parent / "assets", out / "assets", dirs_exist_ok=True)
(out / "data").mkdir(exist_ok=True)
cols = ["id", "city", "body", "record", "meeting_date", "type", "kind", "lead", "applicant", "location", "lat", "lon", "action", "title", "source"]
(out / "data" / "items.json").write_text(json.dumps([{k: i.get(k) for k in cols} for i in items], indent=1))
buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=cols); w.writeheader(); w.writerows({k: i.get(k) for k in cols} for i in items)
(out / "data" / "items.csv").write_text(buf.getvalue())
urls = [(SITE, "daily", "1.0"), (SITE + "genesis.html", "monthly", "0.6")] + [(f"{SITE}p/{g['id']}.html", "weekly", "0.7") for g in projects]
(out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod><changefreq>{c}</changefreq><priority>{p}</priority></url>\n" for u, c, p in urls) + "</urlset>\n")
(out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n")
(out / "llms.txt").write_text(f"""# {NAME}

> Development activity in Duluth and Hermantown, Minnesota and Superior, Wisconsin, pulled daily from public city planning and council agendas: {len(projects)} commercial projects and {len(groups)} agenda items from the past year, including agendas posted for meetings in the next 45 days.

Each item gives the city, board, meeting date, approval type, applicant (businesses only), location and a link to the source agenda. Items are extracted automatically; the source agenda is authoritative.

## Data
- [All items, JSON]({SITE}data/items.json)
- [All items, CSV]({SITE}data/items.csv)
- [Sitemap of project pages]({SITE}sitemap.xml)

## Newest commercial projects
""" + "".join(f"- [{headline(g)}]({SITE}p/{g['id']}.html): {g['action']}{' at ' + g['location'] if g.get('location') else ''}, {g['city']}, {fmt(g['meeting_date'])}\n" for g in projects[:25]) + f"""
## Sources
- Duluth Planning Commission: https://duluth-mn.legistar.com/Calendar.aspx
- Hermantown Planning & Zoning, HEDA: https://hermantownmn.portal.civicclerk.com/
- Superior Plan Commission, Common Council, Redevelopment Authority: https://www.superiorwi.gov/AgendaCenter
- Superior construction stormwater permits (WI DNR): https://apps.dnr.wi.gov/swampereporting/Stormwater/SearchCS
""")
print(f"built {out}: index, {len(projects)} project pages, data, sitemap, robots, llms.txt", file=sys.stderr)

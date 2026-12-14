"""List and download City of Superior, WI agendas from its CivicPlus Agenda Center, and parse agenda items.
usage: superior_agendas.py OUT_DIR CATEGORY_NAME... > items.json"""
import datetime as dt, html, json, pathlib, re, subprocess, sys, time, urllib.request
BASE = "https://www.superiorwi.gov"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90).read()

def list_agendas(wanted):
    s = get(BASE + "/AgendaCenter").decode("utf-8", "replace")
    names = {k: html.unescape(v).split(" (")[0].strip() for k, v in re.findall(r'aria-controls="category-panel-(\d+)">([^<]+)</h2>', s)}
    parts = re.split(r'id="category-panel-(\d+)"', s); seen = set()
    for k in range(1, len(parts), 2):
        body = names.get(parts[k], "?")
        if not any(w.lower() in body.lower() for w in wanted): continue
        for d, i in re.findall(r'href="/AgendaCenter/ViewFile/Agenda/_(\d{8})-(\d+)"', parts[k + 1]):
            if (d, i) in seen: continue
            seen.add((d, i))
            yield body, dt.datetime.strptime(d, "%m%d%Y").date(), f"{BASE}/AgendaCenter/ViewFile/Agenda/_{d}-{i}"

ITEM = re.compile(r'^\s{0,8}(\d{1,2}\.\d{1,2})\s{2,}(\S.*)$')
SECTION = re.compile(r'^\s{0,4}\d{1,2}\s{2,}([A-Z][A-Z &/,-]+)\s*$')
SKIP_SECTIONS = ("ROLL CALL", "APPROVAL OF MINUTES", "RECURRING BUSINESS", "ADJOURNMENT", "CONSENT")
SKIP_TITLES = re.compile(r'minutes|director report|coordinator update|^reports?$', re.I)

def parse_front(text):
    """Agenda items from the agenda page only (packets append minutes and staff reports after it)."""
    front = re.split(r'Page \d+ of \d+', text)[0]
    section, cur = None, None
    for line in front.splitlines():
        m, sm = ITEM.match(line), SECTION.match(line)
        if sm:
            if cur: yield cur; cur = None
            section = sm.group(1).strip(); continue
        if m:
            if cur: yield cur
            cur = {"section": section, "num": m.group(1), "title": m.group(2).strip()}
        elif cur and line.strip() and re.match(r'^\s{6,}\S', line) and not re.match(r'^\s*(Notice|Meetings|PLAN COMMISSION|COMMON COUNCIL)', line.strip()):
            cur["title"] += " " + line.strip()
        elif cur and not line.strip():
            yield cur; cur = None
    if cur: yield cur

CITEM = re.compile(r'^\s{0,16}(\d{1,2}\.\d{1,2}(?:\.\d{1,2}){0,2})\.?\s+(\S.*)$')
DEV = re.compile(r'original .*licen[sc]e|doing business as|development agreement|rezon|conditional use|site plan|'
                 r'tax increment|\bTID\b|sale of .*(land|property|parcel)|(?:land|property) purchase|certified survey|'
                 r'zoning|annex|plat\b|new construction|redevelop', re.I)
NOISE = re.compile(r'minutes|special event|amend the premise|temporary|picnic|one-day|renewal|bartender|operator', re.I)

def parse_council(text):
    # the packet appends minutes, contracts and reports after the agenda: stop when the
    # top-level numbering restarts (e.g. 12. -> 1.) or at ADJOURN
    keep, last = [], 0
    for line in text.splitlines():
        top = re.match(r'^\s{0,4}(\d{1,2})\.?\s+([A-Z][A-Z’\'&,/ -]{3,})\s*$', line)
        if top:
            n = int(top.group(1))
            if n < last or top.group(2).startswith("ADJOURN"): break
            last = n
        keep.append(line)
    body = "\n".join(keep)
    cur = None
    for line in body.splitlines():
        if re.search(r'\[\d{8}R \d+\]|Regular Council Meeting|^\s*\d+\s*$', line) or re.match(r'^\s*[A-Z][a-z]+ \d{1,2}, \d{4}\s*$', line):
            continue
        m = CITEM.match(line)
        if m:
            if cur: yield cur
            cur = {"section": None, "num": m.group(1), "title": m.group(2).strip()}
        elif re.match(r'^\s{0,4}\d{1,2}\.\s+[A-Z]', line):
            if cur: yield cur
            cur = None
        elif cur and line.strip():
            cur["title"] += " " + line.strip()
    if cur: yield cur

def details(title):
    """Business, address and lead flag from a title."""
    dba = re.search(r'(?:doing business as|dba) ([^,(]+?)(?:,| located| at \d| \(|$)', title)
    applicant = re.search(r'(?:application for|agreement for) ([^,]+?)(?:,| doing business| dba| located| at \d)', title)
    addr = re.search(r'(?:located at|at|for) (\d+[\dX]*(?:-\d+)? (?:[NSEW]\.? )?[\w ]+?(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Boulevard|Blvd|Place|Lane|Ln|Way|Court|Ct)\b\.?)', title)
    party = re.search(r'(?:property to|agreement with|project to) ([A-Z][\w&.,\' -]+?(?:LLC|Inc\.?|Corporation|Company))', title)
    return {
        "applicant": (dba or applicant or party).group(1).strip(" ,") if (dba or applicant or party) else None,
        "location": addr.group(1).strip() if addr else None,
    }

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    today, items = dt.date.today(), []
    for body, d, url in list_agendas(sys.argv[2:]):
        if not (today - dt.timedelta(days=365) <= d <= today + dt.timedelta(days=45)): continue
        pdf = out / f"superior-{re.sub(r'[^a-z]+', '-', body.lower()).strip('-')}-{d}.pdf"
        if not pdf.exists() or d >= today: pdf.write_bytes(get(url)); time.sleep(0.5)
        txt = pdf.with_suffix(".txt")
        subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)], check=True)
        text = txt.read_text(errors="replace")
        council = "council" in body.lower()
        for it in (parse_council(text) if council else parse_front(text)):
            title = re.sub(r'\s+', ' ', it["title"])
            if (it["section"] or "").startswith(SKIP_SECTIONS) or SKIP_TITLES.search(title): continue
            if council and (not DEV.search(title) or NOISE.search(title) or re.match(r'(Plan Commission|Redevelopment Authority|REPORTS)', title)): continue
            items.append({"city": "Superior", "body": body, "meeting_date": d.isoformat(), "section": it["section"],
                          "file": f"{body} {d:%-m/%-d} #{it['num']}", "title": title, "source": url, **details(title)})
    # the same item recurs (agenda, then minutes, then council action): keep its first appearance
    items.sort(key=lambda i: i["meeting_date"]); seen, uniq = set(), []
    for it in items:
        key = (it.get("applicant"), it.get("location"), re.sub(r'\W+', '', it["title"].lower())[:60])
        if key in seen: continue
        seen.add(key); uniq.append(it)
    json.dump(uniq, sys.stdout, indent=1)

"""Hermantown, MN agendas from its CivicClerk portal (public OData API), parsed into items.
usage: hermantown_agendas.py OUT_DIR > items.json"""
import datetime as dt, json, pathlib, re, subprocess, sys, time, urllib.parse, urllib.request

API = "https://hermantownmn.api.civicclerk.com/v1"
PORTAL = "https://hermantownmn.portal.civicclerk.com/event/{id}/files"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
# board -> which published file holds the agenda (P&Z only publishes the packet, which starts with the agenda)
BOARDS = {"Planning & Zoning Commission": ("Agenda Packet", "Agenda"), "HEDA": ("Agenda",)}

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=180).read()

def events(start, end):
    url = f"{API}/Events?" + urllib.parse.urlencode({
        "$filter": f"startDateTime ge {start:%Y-%m-%d}T00:00:00Z and startDateTime le {end:%Y-%m-%d}T23:59:59Z",
        "$orderby": "startDateTime desc"})
    while url:
        d = json.loads(get(url)); yield from d["value"]; url = d.get("@odata.nextLink")

ITEM = re.compile(r"^\s{0,4}(\d{1,2}[A-Z]?|\d{1,2}\.\d{1,2})\.?\s+(\S.*)$")
SECTION = re.compile(r"^\s{0,4}\d{1,2}\.?\s+([A-Z][A-Z &/,–-]{3,})\s*$")
KEEP_SECTIONS = ("PUBLIC HEARING", "CONTINUING BUSINESS", "NEW BUSINESS", "OLD BUSINESS", "RESOLUTION", "MOTIONS")

def parse(text):
    """Agenda items before the first ADJOURN/RECESS (the packet's attachments follow)."""
    front = re.split(r"\n\s*(?:\d+\.?\s+)?(?:ADJOURN|RECESS)", text, maxsplit=1)[0]
    section, cur = None, None
    for line in front.splitlines():
        if not line.strip() or re.match(r"^\s*(PLANNING & ZONING COMMISSION|[A-Z][a-z]+ \d{1,2}, \d{4}|\d+)\s*$", line):
            continue
        sm = SECTION.match(line)
        if sm:
            if cur: yield cur
            section, cur = sm.group(1).strip(), None
            continue
        m = ITEM.match(line)
        if m:
            if cur: yield cur
            cur = {"section": section, "num": m.group(1), "title": m.group(2).strip()}
        elif cur:
            cur["title"] += " " + line.strip()
    if cur: yield cur

TYPES = [("text amendment", "Code / policy"), ("Ordinance", "Code / policy"), ("Commercial Industrial Development Permit", "Commercial/industrial development permit"),
         ("Special Use Permit", "Special use permit"), ("Conditional Use Permit", "Conditional use permit"),
         ("Interim Use Permit", "Interim use permit"), ("Variance", "Variance"), ("Rezon", "Rezoning"),
         ("Plat", "Plat / subdivision"), ("Subdivision", "Plat / subdivision"), ("Wetland", "Wetland replacement plan"),
         ("Comprehensive Plan", "Comprehensive plan amendment"), ("Ordinance", "Code / policy"),
         ("Resolution", "Resolution"), ("Vacation", "Vacation")]
LEAD = re.compile(r"commercial|industrial|apartment|\bunits?\b|retail|restaurant|hotel|\boffice\b|clinic|\bstore\b|warehouse|data center|distribution|"
                  r"contractor|business|drive-through|multi-family|multifamily|townhome|development agreement|TIF|"
                  r"tax increment|PayG", re.I)

BUILDING = re.compile(r"\d[\d,]* square foot|dealership|automotive|manufactur|sales and service|facility", re.I)
ACCESSORY = re.compile(r"accessory structure|garage|shed|single[- ]family|residence|dwelling", re.I)

def structure(it, body, date, url):
    t = re.sub(r"\s+", " ", it["title"]).strip()
    applicant = re.search(r"application by (.+?) for (?:a |an |the )?", t) or re.search(r"application for (?:a |an )?[A-Z][\w ()&/-]+? by (.+?) for ", t)
    quad = re.search(r"located in the (\w+ quadrant of [\w .]+? and [\w .]+?)\.", t)
    addr = re.search(r"(?:located at|property at|on a property at) (\d+[\w .-]*?(?:Road|Rd|Street|St|Avenue|Ave|Drive|Dr|Highway|Hwy|Lane|Ln|Way|Boulevard|Blvd|Court|Ct|Trail|Circle|Place))\b", t)
    typ = next((v for k, v in TYPES if k.lower() in t.lower()), "Other")
    zone = re.search(r"in an? ([A-Z][\w-]*,? [\w/ ]+?) zoning district", t)
    residential = bool(zone and zone.group(1).startswith("R")) and not re.search(r"apartment|units|multi", t, re.I)
    what = re.search(r"(?:for|associated with) the ((?:construction|development) of .+?)(?:\. | on a property| on approximately| on a \d| including| The |$)", t)
    # zoning district names ("BLM, Business and Light Manufacturing") say nothing about the project itself
    scan = re.sub(r"(?:zoning of|zoned|in an?|to) [A-Z][\w-]*, [A-Z][\w ,/&-]*?(?= zoning district|,| with|\.)", "", t)
    lead = (not residential) and (bool(LEAD.search(scan)) or bool(BUILDING.search(scan) and not ACCESSORY.search(scan)))
    if typ == "Rezoning":
        to = re.search(r"(?:proposed rezoning (?:of [^.]*?)?to|rezoning to) ([A-Z][\w-]*)", t)
        lead = bool(to and not to.group(1).startswith("R"))
    who = applicant.group(1).strip() if applicant else None
    paren = re.match(r"^[^()]+\((.+)\)$", who or "")
    if paren: who = paren.group(1).strip()  # "Jane Doe (Acme Co.)" -> the business
    return {
        "city": "Hermantown", "body": body, "meeting_date": date, "section": it["section"],
        "file": f"{body} {dt.date.fromisoformat(date):%-m/%-d} #{it['num']}", "title": t, "source": url,
        "type": typ, "applicant": who,
        "location": addr.group(1).strip() if addr else (quad.group(1)[0].upper() + quad.group(1)[1:] if quad else None),
        "action": (what.group(1)[0].upper() + what.group(1)[1:]) if what else (typ if applicant else t),
        "kind": "policy" if typ in ("Code / policy", "Comprehensive plan amendment") else "project",
        "lead": lead,
    }

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    today = dt.date.today(); items = []
    for e in events(today - dt.timedelta(days=365), today + dt.timedelta(days=45)):
        body = e.get("categoryName")
        if body not in BOARDS: continue
        files = {f.get("type"): f for f in e.get("publishedFiles") or []}
        f = next((files[k] for k in BOARDS[body] if k in files), None)
        if not f: continue
        date = e["startDateTime"][:10]
        pdf = out / f"hermantown-{re.sub(r'[^a-z]+', '-', body.lower()).strip('-')}-{date}-{f['fileId']}.pdf"
        if not pdf.exists() or date >= today.isoformat():
            pdf.write_bytes(get(f"{API}/Meetings/GetMeetingFileStream(fileId={f['fileId']},plainText=false)")); time.sleep(1)
        txt = pdf.with_suffix(".txt")
        subprocess.run(["pdftotext", "-layout", "-l", "6", str(pdf), str(txt)], check=True, stderr=subprocess.DEVNULL)
        for it in parse(txt.read_text(errors="replace")):
            if not (it["section"] or "").startswith(KEEP_SECTIONS): continue
            if re.search(r"minutes|approval of agenda|^PUBLIC DISCUSSION|elect officers|meeting dates|annual report|budget|audit|amount of bond|cancel .* meeting|work session", it["title"], re.I): continue
            items.append(structure(it, "HEDA" if body == "HEDA" else "Planning & Zoning", date, PORTAL.format(id=e["id"])))
    # the same application can be heard twice (tabled, then continued): keep its first appearance
    items.sort(key=lambda i: i["meeting_date"]); seen, uniq = set(), []
    for it in items:
        key = re.sub(r"\W+", "", it["title"].lower())[:120]
        if key in seen: continue
        seen.add(key); uniq.append(it)
    json.dump(uniq, sys.stdout, indent=1)
    print(f"hermantown: {len(uniq)} items", file=sys.stderr)

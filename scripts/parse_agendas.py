"""Parse Duluth Planning Commission agenda text into structured items."""
import json, pathlib, re, sys

FILE_START = re.compile(r'^ {6,14}(PL[A-Z]*[- ]?[\dA-Z-]*)\s{1,}(.*\S)?\s*$')
SKIP = re.compile(r'^\s*(City of Duluth|Planning Commission\.|[A-Z][A-Z ,&/]+$)')
TYPES = {
    "PLVAC": "Vacation", "PLCUP": "Concurrent/Conditional Use Permit", "PLUMA": "Rezoning (UDC map amendment)",
    "PLSUP": "Special Use Permit", "PLIUP": "Interim Use Permit", "PLVAR": "Variance", "PLSUB": "Subdivision / Plat",
    "PLMSP": "Minor Site Plan", "PLSP": "Site Plan", "PLEAW": "Environmental review", "PLTXT": "Text amendment",
    "PLOR": "Other", "PLPR": "Planning review (site plan)", "PLUTA": "Code text amendment",
    "PLCPA": "Comprehensive plan amendment", "PLPUD": "Planned Unit Development", "PLRSR": "Regulated shoreland", "PLWAP": "Wetland",
}
LEAD = re.compile(r'coffee|drive-through|bank|restaurant|retail|hotel|lodging|multifamily|apartment|townhome|brewery|store|clinic|office|pizza|smokehaus|grocery|commercial|mixed use|TIF', re.I)
ADMIN = re.compile(r'minutes|annual meeting|memo for commissions|election of officers|meeting schedule|bylaws', re.I)

def items(text):
    cur = None
    for line in text.splitlines():
        if not line.strip() or SKIP.match(line) and not FILE_START.match(line):
            continue
        if 'Attachments:' in line:
            if cur: yield cur; cur = None
            continue
        m = FILE_START.match(line)
        if m and (cur is None or re.match(r'PL[A-Z]', m.group(1))):
            if cur: yield cur
            cur = {"file": m.group(1).strip(), "title": (m.group(2) or "").strip()}
        elif cur:
            # wrapped line: left column may hold the rest of the file number
            m2 = re.match(r'^ {6,14}(-?[\dA-Z]{1,6}-?[\dA-Z]*)(?:\s{2,}(.*\S))?\s*$', line)
            if m2 and len(cur["file"]) < 16 and (cur["file"].endswith("-") or m2.group(1).startswith("-") or re.fullmatch(r'\d{3,4}', m2.group(1))):
                cur["file"] += m2.group(1)
                if m2.group(2): cur["title"] += " " + m2.group(2).strip()
            else:
                cur["title"] += " " + line.strip()
    if cur: yield cur

def structure(it, date):
    title = re.sub(r'\s+', ' ', it["title"]).strip()
    # number fragments like "0003*" that wrapped into the title belong to the file number
    frag = re.search(r'\s(\d{4})\*', title)
    if frag and it["file"].endswith("-"):
        it["file"] += frag.group(1); title = title.replace(frag.group(0), "")
    staff = re.search(r'\[([A-Z]{2,3})\]\s*$', title)
    title_clean = re.sub(r'\s*\[[A-Z]{2,3}\]\s*$', '', title)
    prefix = re.match(r'(PL[A-Z]+)', it["file"]).group(1) if re.match(r'PL[A-Z]+', it["file"]) else "PL"
    m = re.match(r'(?P<action>.*?)\s+(?:at|near|adjacent to|along)\s+(?P<addr>(?:\d|0\d0-|E |W |N |S |[A-Z][a-z]+ (?:St|Ave|Rd|Dr|Blvd)\b).*?)(?:\s+by\s+(?P<who>.+))?$', title_clean)
    if not m:
        m = re.match(r'(?P<action>.*?)(?P<addr>)(?:\s+by\s+(?P<who>.+))?$', title_clean)
    policy = prefix in ("PLUTA", "PLCPA", "PLEAW") or bool(re.search(r'\bby (the )?City of Duluth\b', title_clean))
    return {
        "kind": "policy" if policy else "project",
        "lead": (not policy) and bool(LEAD.search(title_clean)),
        "meeting_date": date, "file": it["file"], "title": title_clean,
        "type": TYPES.get(prefix, prefix), "action": m.group("action") if m else title_clean,
        "location": (m.group("addr") or "").strip() or None, "applicant": (m.group("who") or "").strip() or None,
        "staff": staff.group(1) if staff else None,
    }

if __name__ == "__main__":
    out = []
    for p in sorted(pathlib.Path(sys.argv[1]).glob("*-agenda.txt")):
        date = p.name[:10]
        for it in items(p.read_text()):
            if ADMIN.search(it["title"]) or it["file"].startswith("PL ") or re.fullmatch(r'PL-\d+', it["file"]):
                continue
            out.append(structure(it, date))
    json.dump(out, sys.stdout, indent=1)

"""Superior, WI construction site stormwater permits from the WI DNR runoff management search.
Any site that disturbs an acre or more needs one, whether or not the project goes before a city board,
and the application usually comes in a few weeks before ground breaks.
usage: wi_stormwater.py CACHE.json > items.json"""
import datetime as dt, html, json, pathlib, re, sys, time, urllib.request

BASE = "https://apps.dnr.wi.gov/swampereporting"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
# CS = coverage granted, NOI = notice of intent still pending coverage
SEARCHES = {"CS": "StormwaterCSApi", "NOI": "StormwaterNOIApi"}
MUNICIPALITY = "SUPERIOR - C"  # the city, not the Town of Superior
PUBLIC = re.compile(r"\b(City of|County|Town of|Village of|DOT|Dept|Department|DNR|School|University|UW|"
                    r"Water,? Light|Authority|State of|Federal|Army Corps)\b|^Wis\b", re.I)
NOT_BUILDING = re.compile(r"remediation|sediment|landfill|clean ?up|habitat|dredg|drainage|culvert|pipeline|transmission|utility", re.I)

def get(url, body=None):
    req = urllib.request.Request(url, data=body, headers={"User-Agent": UA, "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r: return r.read().decode("utf-8", "replace")
        except OSError:
            if attempt == 2: raise
            time.sleep(15 * (attempt + 1))

def search(api):
    q = {"ShowAll": False, "ReportOutput": "Table", "Region": "", "County": "Douglas", "PermitteeName": "", "FIN": "",
         "PermitNumber": "", "PermitStatus": "", "SiteName": "", "SiteAddress": "", "MCD": ""}
    table = json.loads(get(f"{BASE}/api/{api}/Search", json.dumps(q).encode()))["data"]["content"] or ""
    for row in re.findall(r"<tr>(.*?)</tr>", table, re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td>(.*?)</td>", row, re.S)]
        link = re.search(r'href="([^"]+/detail\w+/\d+)"', row)
        if link and len(cells) >= 6 and cells[5] == MUNICIPALITY:
            yield link.group(1)

def detail(path):
    """The detail page is a read-only form: every field is an <input id=... value=...>."""
    page = get("https://apps.dnr.wi.gov" + path)
    fields = {}
    for tag in re.findall(r"<input\b[^>]*>", page):
        k, v = re.search(r'\bid="([^"]+)"', tag), re.search(r'\bvalue="([^"]*)"', tag)
        if k and v: fields[k.group(1)] = html.unescape(v.group(1)).strip()
    return fields

def iso(mdy):
    try: return dt.datetime.strptime(mdy, "%m/%d/%Y").date().isoformat()
    except (TypeError, ValueError): return None

def item(path, f):
    filed = iso(f.get("ApplRecvdDate"))
    if not filed: return None
    who = re.sub(r"\s+Site$", "", f.get("PermitteeName", "")).strip() or None
    site = f.get("SiteName", "").strip()
    # "91 Main Street; SE NE Sec 10 T49N R14W" -> "91 Main Street"
    loc = re.split(r";|\bS[EW]\b|\bN[EW]\b|\bSec\b|, Superior", f.get("SiteAddress", ""))[0].strip(" ,") or None
    status = f.get("PermitStatusName", "").capitalize()
    lead = bool(who) and not PUBLIC.search(who) and not NOT_BUILDING.search(site)
    return {
        "city": "Superior", "body": "WI DNR stormwater permit", "record": "permit", "meeting_date": filed,
        "file": f.get("PermitNumber") or path.rsplit("/", 1)[-1],
        "title": f"Construction site stormwater permit for {site or 'a site'}"
                 f"{' at ' + f['SiteAddress'] if f.get('SiteAddress') else ''}, permittee {who or 'not given'}. "
                 f"Application received {f.get('ApplRecvdDate')}"
                 f"{', coverage effective ' + f['CovEffDate'] if f.get('CovEffDate') else ''}. Status: {status}.",
        "source": "https://apps.dnr.wi.gov" + path,
        "type": "Construction stormwater permit", "applicant": who, "location": loc,
        "action": site or "Construction site work",
        "kind": "project", "lead": lead,
    }

if __name__ == "__main__":
    cache_p = pathlib.Path(sys.argv[1])
    cache = json.loads(cache_p.read_text()) if cache_p.exists() else {}
    since = (dt.date.today() - dt.timedelta(days=365)).isoformat()
    items = []
    for kind, api in SEARCHES.items():
        for path in search(api):
            # a granted permit's fields don't change; a pending one is re-read until it is granted
            if path not in cache or kind == "NOI" or cache[path].get("PermitStatusName", "").startswith("PENDING"):
                cache[path] = detail(path); time.sleep(1)
            it = item(path, cache[path])
            if it and it["meeting_date"] >= since: items.append(it)
    cache_p.write_text(json.dumps(cache, indent=1, sort_keys=True))
    items.sort(key=lambda i: i["meeting_date"])
    json.dump(items, sys.stdout, indent=1)
    print(f"wi_stormwater: {len(items)} Superior permits filed since {since}", file=sys.stderr)

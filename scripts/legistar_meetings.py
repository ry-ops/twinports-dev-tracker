"""List Duluth Planning Commission meetings from the Legistar calendar (web UI; the API is blocked)."""
import html, http.cookiejar, json, re, sys, time, urllib.parse, urllib.request

BASE = "https://duluth-mn.legistar.com/"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

def fetch(url, data=None):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
            with opener.open(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except OSError:
            if attempt == 2: raise
            time.sleep(20 * (attempt + 1))

def hidden_fields(page):
    return {n: html.unescape(v) for n, v in re.findall(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', page)}

PLANNING_COMMISSION = ("Planning Commission.", "40759")

def search(period, body=PLANNING_COMMISSION):
    page = fetch(BASE + "Calendar.aspx")
    form = hidden_fields(page)
    form.update({
        "ctl00$ContentPlaceHolder1$lstYears": period,
        "ctl00_ContentPlaceHolder1_lstYears_ClientState": json.dumps({"logEntries": [], "value": period, "text": period, "enabled": True, "checkedIndices": [], "checkedItemsTextOverflows": False}),
        "ctl00$ContentPlaceHolder1$lstBodies": body[0],
        "ctl00_ContentPlaceHolder1_lstBodies_ClientState": json.dumps({"logEntries": [], "value": body[1], "text": body[0], "enabled": True, "checkedIndices": [], "checkedItemsTextOverflows": False}),
        "__EVENTTARGET": "", "__EVENTARGUMENT": "",
        "ctl00$ContentPlaceHolder1$btnSearch": "Search Calendar",
    })
    return fetch(BASE + "Calendar.aspx", urllib.parse.urlencode(form).encode())

def parse(page):
    out = []
    for row in re.findall(r'<tr class="rg(?:Alt)?Row"[^>]*>(.*?)</tr>', page, re.S):
        date = re.search(r'(\d{1,2}/\d{1,2}/\d{4})', row)
        body = re.search(r'DepartmentDetail\.aspx[^>]*>([^<]+)<', row)
        det = re.search(r'(MeetingDetail\.aspx\?ID=\d+&(?:amp;)?GUID=[0-9A-F-]+)', row)
        agenda = re.search(r'(View\.ashx\?M=A&(?:amp;)?ID=\d+&(?:amp;)?GUID=[0-9A-F-]+)', row)
        minutes = re.search(r'(View\.ashx\?M=M&(?:amp;)?ID=\d+&(?:amp;)?GUID=[0-9A-F-]+)', row)
        out.append({
            "date": date.group(1) if date else None,
            "body": html.unescape(body.group(1)).strip() if body else None,
            "detail": BASE + html.unescape(det.group(1)) if det else None,
            "agenda_pdf": BASE + html.unescape(agenda.group(1)) if agenda else None,
            "minutes_pdf": BASE + html.unescape(minutes.group(1)) if minutes else None,
        })
    return out

if __name__ == "__main__":
    periods = sys.argv[1:] or ["This Year", "Last Year"]
    meetings = []
    for p in periods:
        rows = parse(search(p))
        print(f"{p}: {len(rows)} rows", file=sys.stderr)
        meetings += [r for r in rows if r not in meetings]
    json.dump(meetings, sys.stdout, indent=1)

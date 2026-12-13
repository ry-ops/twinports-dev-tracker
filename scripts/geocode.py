"""Geocode item locations with the US Census geocoder (public, no key). Caches results."""
import json, pathlib, re, sys, time, urllib.parse, urllib.request
items = json.load(open(sys.argv[1])); cache_p = pathlib.Path(sys.argv[2])
cache = json.loads(cache_p.read_text()) if cache_p.exists() else {}
def addr(loc):
    if not loc or loc.startswith("010-") or "XX" in loc: return None
    loc = re.sub(r'^.*adjacent to ', '', loc)
    loc = re.sub(r'^(\d+)-\d+ ', r'\1 ', loc)
    loc = re.sub(r'^(\d+)[xX]+ ', lambda m: m.group(1) + '0' * (len(loc.split()[0]) - len(m.group(1))) + ' ', loc)  # "531x" -> "5310" (approximate)
    return loc if re.match(r'\d+ ', loc) else None
for it in items:
    a = addr(it.get("location"))
    if not a: continue
    city = {"Superior": "Superior, WI", "Hermantown": "Hermantown, MN"}.get(it.get("city"), "Duluth, MN")
    a = f"{a.rstrip('.')}, {city}"
    if a not in cache:
        q = urllib.parse.urlencode({"address": a, "benchmark": "Public_AR_Current", "format": "json"})
        r = json.load(urllib.request.urlopen("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?" + q, timeout=60))
        m = r["result"]["addressMatches"]
        cache[a] = [m[0]["coordinates"]["y"], m[0]["coordinates"]["x"]] if m else None
        time.sleep(0.3)
    if cache[a]: it["lat"], it["lon"] = cache[a]
cache_p.write_text(json.dumps(cache, indent=1))
json.dump(items, sys.stdout, indent=1)
print(f"geocoded {sum('lat' in i for i in items)}/{len(items)}", file=sys.stderr)

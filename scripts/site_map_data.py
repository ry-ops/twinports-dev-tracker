"""Assemble map layers for one site: parcels (ArcGIS JSON), TIGER water + roads, a PLSS ring.
usage: site_map_data.py parcels.json lots.json water.shp roads.shp bbox(lon0,lat0,lon1,lat1) > layers.json"""
import json, struct, sys
pf, lf, wshp, rshp, bb = sys.argv[1:6]
lon0, lat0, lon1, lat1 = map(float, bb.split(","))
def shp(path, want):
    b = open(path, "rb").read(); i = 100; n = 0
    while i < len(b):
        _, ln = struct.unpack(">ii", b[i:i + 8]); rec = b[i + 8:i + 8 + ln * 2]; i += 8 + ln * 2
        t = struct.unpack("<i", rec[:4])[0]
        if t != want: n += 1; continue
        x0, y0, x1, y1 = struct.unpack("<4d", rec[4:36])
        np_, npt = struct.unpack("<2i", rec[36:44])
        if not (x1 < lon0 or x0 > lon1 or y1 < lat0 or y0 > lat1):
            parts = list(struct.unpack(f"<{np_}i", rec[44:44 + 4 * np_])) + [npt]
            pts = struct.unpack(f"<{2 * npt}d", rec[44 + 4 * np_:44 + 4 * np_ + 16 * npt])
            yield n, [[[round(pts[2 * k], 6), round(pts[2 * k + 1], 6)] for k in range(a, z)] for a, z in zip(parts, parts[1:])]
        n += 1
def dbf(path, field):
    b = open(path, "rb").read(); nrec, hlen, rlen = struct.unpack("<IHH", b[4:12])
    fields, off, pos = [], 1, 32
    while b[pos] != 0x0D:
        name = b[pos:pos + 11].split(b"\0")[0].decode(); flen = b[pos + 16]
        fields.append((name, off, flen)); off += flen; pos += 32
    _, o, l = next(f for f in fields if f[0] == field)
    return [b[hlen + r * rlen + o:hlen + r * rlen + o + l].decode("latin-1").strip() for r in range(nrec)]
names = dbf(rshp.replace(".shp", ".dbf"), "FULLNAME")
roads = [{"name": names[n], "lines": parts} for n, parts in shp(rshp, 3)]
water = [r for _, parts in shp(wshp, 5) for r in parts]
parcels = [{"id": f["attributes"]["PARCELID"], "owner": f["attributes"]["OWNERNME1"], "addr": f["attributes"]["SITEADRESS"],
            "acres": f["attributes"]["GISACRES"], "rings": [[[round(x, 6), round(y, 6)] for x, y in r] for r in f["geometry"]["rings"]]}
           for f in json.load(open(pf))["features"]]
gl3 = [f for f in json.load(open(lf))["features"] if f["attributes"]["GOVLOT"] == "3"][0]["geometry"]["rings"]
json.dump({"bbox": [lon0, lat0, lon1, lat1], "parcels": parcels, "water": water, "roads": roads, "govlot3": gl3}, sys.stdout, separators=(",", ":"))
print(f"{len(parcels)} parcels, {len(water)} water rings, {len(roads)} roads", file=sys.stderr)

"""Extract water polygons within a bbox from TIGER AREAWATER shapefiles (no GIS libraries needed).
usage: water.py lon0 lat0 lon1 lat1 file.shp... > water.json   (list of rings of [lon,lat])"""
import json, struct, sys
lon0, lat0, lon1, lat1 = map(float, sys.argv[1:5])
def rings(path):
    b = open(path, "rb").read(); i = 100
    while i < len(b):
        _, ln = struct.unpack(">ii", b[i:i + 8]); rec = b[i + 8:i + 8 + ln * 2]; i += 8 + ln * 2
        if struct.unpack("<i", rec[:4])[0] != 5: continue
        x0, y0, x1, y1 = struct.unpack("<4d", rec[4:36])
        if x1 < lon0 or x0 > lon1 or y1 < lat0 or y0 > lat1: continue
        if (x1 - x0) * (y1 - y0) < 2e-6: continue  # skip ponds
        np_, npt = struct.unpack("<2i", rec[36:44])
        parts = list(struct.unpack(f"<{np_}i", rec[44:44 + 4 * np_])) + [npt]
        pts = struct.unpack(f"<{2 * npt}d", rec[44 + 4 * np_:44 + 4 * np_ + 16 * npt])
        for a, z in zip(parts, parts[1:]):
            yield [(pts[2 * k], pts[2 * k + 1]) for k in range(a, z)]
def simplify(r, tol=0.0004):
    out = [r[0]]
    for p in r[1:]:
        if abs(p[0] - out[-1][0]) > tol or abs(p[1] - out[-1][1]) > tol: out.append(p)
    return out
res = []
for f in sys.argv[5:]:
    for r in rings(f):
        s = simplify(r)
        if len(s) >= 4: res.append([[round(x, 4), round(y, 4)] for x, y in s])
json.dump(res, sys.stdout, separators=(",", ":"))
print(f"{len(res)} rings, {sum(map(len,res))} points", file=sys.stderr)

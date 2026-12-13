"""Normalize Superior items to the Duluth schema and merge.
usage: combine.py duluth.json superior.json [already-normalized.json ...] > all.json"""
import json, re, sys
duluth, sup = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
for d in duluth: d.setdefault("city", "Duluth")
def classify(t):
    tl = t.lower()
    if "licen" in tl: return "New business license"
    if "grant" in tl: return "Small business grant"
    if "tax increment" in tl: return "TIF district"
    if "development agreement" in tl or "sale of real property" in tl or "public hearing" in tl and "company" in tl: return "Development agreement / land sale"
    if "certified survey" in tl: return "Certified survey map"
    if "easement" in tl or "quit claim" in tl or "purchase" in tl: return "Land, easement or purchase"
    if "vacant to value" in tl: return "Vacant to Value (new construction)"
    if re.search(r'ordinance|zoning|code|guidelines|refreshment area', tl): return "Code / policy"
    return "Other"
POLICY = ("TIF district", "Code / policy")
for s in sup:
    t = s["title"]; typ = classify(t)
    action = re.split(r'(?: license application| application for| for )', t)[0] if typ == "New business license" else t
    subs = re.findall(r'(?:^| )[a-h]\. (.+?)(?= [a-h]\. |$)', t)
    if typ == "Small business grant" and subs and not s.get("applicant"):
        s["applicant"] = "; ".join(x.strip(" .") for x in subs)[:120]; action = "Small business grant application"
    if re.search(r'sale of real property to', t, re.I):
        action = "Sale of city land, with development agreement"
    action = re.sub(r'^Public Hearing a\. ', '', action)
    if len(action) > 120: action = action[:117].rsplit(' ', 1)[0] + '…'
    s.update({
        "type": typ, "action": action,
        "kind": "policy" if typ in POLICY or re.search(r'election of officers|revitalize|discussion$', t, re.I) else "project",
        "lead": typ in ("New business license", "Small business grant", "Development agreement / land sale", "Vacant to Value (new construction)")
                or bool(re.search(r'apartments|construction phase|new construction', t, re.I)),
    })
    if s["kind"] == "policy" or s.get("applicant") == "City of Superior" or re.search(r'discussion|budget', t, re.I): s["lead"] = False
extra = [i for f in sys.argv[3:] for i in json.load(open(f))]
json.dump(duluth + sup + extra, sys.stdout, indent=1)

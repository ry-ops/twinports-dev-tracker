"""Privacy pass before publishing: drop items filed by private individuals that aren't commercial
leads (a commercial lead keeps its applicant: it's business activity), and strip agents' names. usage: redact.py in.json > out.json"""
import json, re, sys

BUSINESS = re.compile(r"\bCo\.|\b(LLC|L\.L\.C|Inc|Corp|Corporation|Company|Co\.|PA|Partners|Group|Associates|Architects|Engineers|"
                      r"Construction|Builders|Properties|Holdings|Services|City|County|State|ISD|District|Church|Fellowship|"
                      r"Power|Society|Firm|Authority|Department|Trust|Bank|Hospital|University|College|School|Coffee|Pizza|"
                      r"Smokehaus|Design|Drafting|Bar|Grill|Pub|Tavern|Liquor|Market|Marketplace|Studio|Spa|Salon|Arena|"
                      r"Western|Brewing|Hotel|Clinic|Center|Development|Utilities|Railroad|Railway|Dirt|CHUM|Hanft|Equipment|Supply|"
                      r"Homes|Enterprises|Investments|Industries|Allete|LLP|Energy|Electric|Mechanical|Transports?|Tranports|Trucking|Lines|Logistics|"
                      r"Refining|Minerals|Toyota|Peterbilt|Kenworth|Marina|Terminal)\b", re.I)
PERSON = re.compile(r"^[A-Z][A-Za-z'’.-]+(?: [A-Z]\.?)?(?: [A-Z][A-Za-z'’.-]+)+(?: and [A-Z][A-Za-z'’.-]+(?: [A-Z][A-Za-z'’.-]+)*)?$")

PRIVATE_NAME = re.compile(r"^[A-Z][a-z]+(?: and [A-Z][a-z]+)? [A-Z][A-Za-z'’-]+$")  # "Jane Doe", "Jane and John Doe"

def is_person(name):
    return bool(name) and not BUSINESS.search(name) and bool(PERSON.match(name.strip()) or PRIVATE_NAME.match(name.strip()))

def person_in_title(t):
    m = re.search(r"\b(?:by|on behalf of(?: the)?)\s+([A-Z][^,.;\[]+?)\.?(?:\s+CSM|\s*$|,)", t)
    by = re.search(r"([A-Z][a-z]+ [A-Z][a-z]+)[’']s Request", t)
    return (m and is_person(m.group(1).strip())) or (by and is_person(by.group(1)))

items, out = json.load(open(sys.argv[1])), []
for it in items:
    for k in ("title", "action"):
        if it.get(k): it[k] = re.sub(r"\s*\(Agent:[^)]*\)", "", it[k])
    private = is_person(it.get("applicant")) or person_in_title(it.get("title", ""))
    if private and not it.get("lead"):
        continue
    # a commercial filing by a couple or one person (e.g. rezoning their land to business use):
    # keep the item, hide the names
    name = it.get("applicant") or ""
    if it.get("lead") and is_person(name) and PRIVATE_NAME.match(name):
        for k in ("title", "action"):
            if it.get(k): it[k] = it[k].replace(name, "the property owner")
        it["applicant"] = None
    out.append(it)
json.dump(out, sys.stdout, indent=1)
print(f"redact: kept {len(out)} of {len(items)}", file=sys.stderr)

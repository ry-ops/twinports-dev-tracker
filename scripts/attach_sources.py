"""Attach Duluth agenda links by meeting date. usage: attach_sources.py meetings.json items.json > out.json"""
import datetime as dt, json, sys
meetings, items = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
urls = {dt.datetime.strptime(m["date"], "%m/%d/%Y").date().isoformat(): m["agenda_pdf"] for m in meetings}
for i in items:
    if i.get("city", "Duluth") == "Duluth":
        i["source"] = urls.get(i["meeting_date"])
json.dump(items, sys.stdout, indent=1)

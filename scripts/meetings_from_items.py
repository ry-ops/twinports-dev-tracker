"""Fallback when Legistar can't be reached: rebuild the Duluth meeting list from the last published items."""
import datetime as dt, json, sys
seen = {}
for i in json.load(open(sys.argv[1])):
    if i.get("city") == "Duluth" and i.get("source"):
        seen[dt.date.fromisoformat(i["meeting_date"]).strftime("%m/%d/%Y")] = i["source"]
json.dump([{"date": d, "body": "Planning Commission", "detail": None, "agenda_pdf": u, "minutes_pdf": None} for d, u in seen.items()], sys.stdout, indent=1)

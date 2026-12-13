"""Fill the site template with item data."""
import datetime as dt, json, sys
tpl = open(sys.argv[1]).read(); items = json.load(open(sys.argv[2]))
data = json.dumps(items, separators=(",", ":")).replace("</", "<\\/")
water = open(sys.argv[4]).read() if len(sys.argv) > 4 else "[]"
out = tpl.replace("/*DATA*/[]", data).replace("/*WATER*/[]", water).replace("/*BUILT*/", dt.date.today().strftime("%B %-d, %Y"))
open(sys.argv[3], "w").write(out)

# Twin Ports development tracker

A map and list of development activity in Duluth and Hermantown, MN and Superior, WI, built from the cities' public meeting agendas.

**Site:** https://ry-ops.github.io/twinports-dev-tracker/

## What it reads

| City | Source | Boards |
|---|---|---|
| Duluth | [duluth-mn.legistar.com](https://duluth-mn.legistar.com/Calendar.aspx) | Planning Commission |
| Hermantown | [hermantownmn.portal.civicclerk.com](https://hermantownmn.portal.civicclerk.com/) (CivicClerk API) | Planning & Zoning Commission, Economic Development Authority (HEDA) |
| Superior | [superiorwi.gov/AgendaCenter](https://www.superiorwi.gov/AgendaCenter) | Plan Commission, Common Council, Redevelopment Authority |
| Superior | [WI DNR stormwater permit search](https://apps.dnr.wi.gov/swampereporting/Stormwater/SearchCS) | Construction site stormwater permits (sites of an acre or more), filed in the past year |

From each agenda it pulls the items about land use and new business: site plans, rezonings, variances, subdivisions, land sales, development agreements, TIF districts, small business grants and new business licenses. Items get an address, an applicant and a type, and are geocoded with the US Census geocoder. Every item links to the agenda it came from.

Commercial items are flagged as **leads** by keyword. The flagging is rough: check the source agenda before relying on an item.

## What it misses

Projects that need no public hearing or license, such as a shop on land already zoned for it, only show up in building permits. None of the cities publishes permits in bulk. For Superior, Wisconsin DNR construction stormwater permits cover part of the gap: any site that disturbs an acre or more needs one, hearing or not, and the application usually comes in weeks before ground breaks. Minnesota's equivalent (MPCA) isn't read yet; see `roadmap.md`.

## Privacy

Items filed by private individuals that aren't commercial leads (a homeowner's variance, say) are left out of the published site, and agents' names are removed from license items. See `scripts/redact.py`.

## Running it

Needs Python 3 (standard library only) and `pdftotext` (poppler-utils).

```sh
./run.sh          # writes public/index.html
```

A GitHub Action runs this daily, commits `data/items.json` when it changes, and deploys `public/` to GitHub Pages. It fails if any city comes back with no items, which usually means a city changed its website.

## Layout

- `scripts/legistar_meetings.py`, `download_agendas.py`, `parse_agendas.py`: Duluth
- `scripts/superior_agendas.py`: Superior
- `scripts/hermantown_agendas.py`: Hermantown
- `scripts/wi_stormwater.py`: Superior stormwater permits (WI DNR); `data/stormwater-wi.json` caches permit details
- `scripts/combine.py`, `geocode.py`, `attach_sources.py`, `redact.py`: merge, place, clean
- `scripts/build_site.py`, `site/template.html`: the page
- `scripts/water.py`, `site_map_data.py`: water outlines and parcel layers from US Census TIGER and Wisconsin parcel data (used for the map and `site/genesis.html`)

Data sources are public records. Not affiliated with any city.

## Site features

- Daily scan (11:17 UTC), including agendas already posted for meetings in the next 45 days.
- Search, city/type/commercial filters, activity by month; links like `#duluth` open one city.
- Maps use MapLibre GL 6.14.0 (loaded from jsDelivr only when the map scrolls into view) with keyless base maps:
  OpenStreetMap streets and USGS The National Map topo, imagery and imagery with labels. The same setup as getoutwi.com.
  The hero draws its own water outline from `data/water.json`, then fades a faint USGS topo map in behind it once the page has loaded.
- A static page per commercial project (`/p/<id>.html`) with structured data, plus `sitemap.xml`, `robots.txt`,
  `llms.txt`, and open data at `/data/items.json` and `/data/items.csv`, so search and answer engines can cite it.
- If Duluth's Legistar is unreachable, the build reuses the previous meeting list (`SKIP_LEGISTAR=1` forces this locally).

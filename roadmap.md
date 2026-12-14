# Roadmap

Ideas and outreach for future consideration, ranked by how much each would close the tracker's main gap: projects that never go before a city board.

## Why: what the agendas miss

On 2026-12-14, 10 Duluth projects listed on thedevelopmenttracker.com were checked against `data/items.json`. Only 1 was in it (the College St substation). The other 9 turned up in these records:

| Project | Where it can be found |
|---|---|
| Orthopaedic Associates clinic, 2301 Stanford Ave | MPCA construction stormwater permit (filed 2026-07-01) |
| Altec expansion, 1255 Port Terminal Dr | MPCA construction stormwater permit (filed 2026-10-08, Port Authority) |
| Flex warehouse, 2302 Nick Glumac Dr | Broker listing (Colliers) |
| Arrowhead Business Center, 3517 W Arrowhead Rd | Broker listing |
| Members Coop Credit Union remodel, 215 N 40th Ave W | Building permit only |
| Center for American Indian Resources expansion, 221 W 4th St | News coverage; building permit |
| Apartments, 1209 Commonwealth Ave | Building permit |
| Cottage Hill homes | Probably approved before the agenda window |
| The Parasol venue, 2301 W Superior St | Nothing public found yet |

The same MPCA search also listed about a dozen private Duluth builds the tracker didn't have: Seven Brew Coffee, Kaski HQ, Duluth Knife Co., Twin Ports Testing, Geyen Building, Cirrus, Wescom, Tanner's Express and others.

## Done

- **Superior stormwater permits** (`scripts/wi_stormwater.py`, added 2026-12-14). It reads WI DNR construction site permits for the City of Superior filed in the past year, about six a year. It only catches sites of an acre or more.

## Next

### 1. Minnesota stormwater permits (Duluth, Hermantown)
MPCA's search at webapp.pca.state.mn.us/csw/permits is backed by a JSON API (`services.pca.state.mn.us/api/v1/csw/permit`). It returns owner, contractor, coordinates, acreage and estimated start date. But it sits behind a bot wall that blocked a second request, so don't scrape it. Ask MPCA for a bulk feed instead (letter A), and check whether gisdata.mn.gov ("What's In My Neighborhood") already includes construction stormwater permits.

### 2. Building permits by records request
These are the biggest gap: 4 or 5 of the 9 missed projects. Ask both cities for a standing monthly list of issued commercial permits (letters B and C). Parse whatever format arrives.

### 3. "Submit a project" form
Add a GitHub issue template or a form for brokers, architects and owners. Before a tip goes on the map, check it against a public record so every item still links to a source.

### 4. Local organizations (from the sites reviewed 2026-12-14)
None of these publishes a structured, dated feed. Use them for tips and cross-checks, not as sources.
- **Superior BID** (superiorbid.com): WordPress news posts, the latest dated 2026-11-30. Check `/feed/` for RSS. Its board minutes and business directory are worth a look. Contact: Kelly Peterson, executive director, 715-394-3557.
- **The Development Association** (wegrowbiz.org): a small, undated available-properties list and an annual report. Ask for a list of revolving loan fund recipients and new-business announcements. Contact: info@wegrowbiz.org, 715-392-4749.
- **Superior Business Center** (superiorbusinesscenter.com/tenant-directory): an undated tenant list across three incubator sites. Save a copy each quarter and compare to spot new businesses.
- **Positively Superior** magazine: feature stories (Port Town Tavern, Noodles & Company). Treat as leads to confirm.
- **City Construction Projects page** (superiorwi.gov/515): public works only, no dates. Skip.

### 5. Lower priority
- **Duluth Seaway Port Authority board agendas:** they would have caught the Altec expansion.
- **Broker listings** (Colliers, NAI, Follmer): check by hand. LoopNet's terms forbid scraping.
- **MN liquor license database** (app.dps.mn.gov/AGEDIS5): cross-checks and closures.
- **WI DFI monthly new-entity file** ($5/month) and **eCRV property sales:** noisy. eCRV also names private buyers, which conflicts with the privacy rules in `redact.py`.
- **Douglas County and St. Louis County food licenses:** ask for new licenses by records request.

## Letters

Fill in the bracketed parts before sending. They are written to be sent once and then repeated monthly where noted.

### A. MPCA: bulk construction stormwater data

> **To:** csw.pca@state.mn.us (cc datadesk.mpca@state.mn.us)
> **Subject:** Bulk access to construction stormwater permit data
>
> Hello,
>
> I run a free, non-commercial website that maps development activity in Duluth and Hermantown from public records ([site URL]). Your construction stormwater permit search would help residents see projects before construction starts.
>
> Rather than run automated searches against the public search page, I'd like to get this data the way you prefer. Is there a bulk download, an open data feed or a documented API for construction stormwater permits? Ideally it would include project name, owner, site address or coordinates, acreage, coverage date and estimated start date. I'd only need St. Louis County, refreshed daily or weekly.
>
> If a data request is the better route, please treat this as a request under the Minnesota Government Data Practices Act for those fields for St. Louis County permits issued since January 1, 2025, in CSV or Excel format.
>
> Thank you,
> [Name] · [email] · [phone]

### B. City of Duluth: issued commercial building permits

> **To:** City of Duluth, Construction Services & Inspections ([email from duluthmn.gov/csi]); cc the city's data practices contact
> **Subject:** Data request: monthly list of issued commercial building permits
>
> Hello,
>
> Under the Minnesota Government Data Practices Act (Minn. Stat. ch. 13), I request a list of commercial (non-single-family) building permits issued from [start date] to [end date]. For each permit, please include permit number, issue date, site address, permit type and work description, project valuation, and owner or contractor business name.
>
> An export from your permitting system (CSV or Excel) is ideal. A PDF report is fine. If possible, I'd like the same report each month going forward, and I'm glad to pick it up from a standing link if that's easier.
>
> I'm asking for a free public website that maps development activity in Duluth ([site URL]). Please let me know of any costs before you fill the request.
>
> Thank you,
> [Name] · [email] · [phone]

### C. City of Superior: issued commercial building permits

> **To:** City of Superior, Building Inspection Division (715-395-7288; [email]); cc the city clerk
> **Subject:** Public records request: monthly list of issued commercial building permits
>
> Hello,
>
> Under Wisconsin's public records law (Wis. Stat. §§ 19.31–19.39), I request a list of commercial, industrial and multifamily building permits issued by the City of Superior from [start date] to [end date]. For each permit, please include permit number, issue date, site address, permit type and work description, estimated cost, and owner or contractor business name.
>
> A spreadsheet export is ideal; a PDF report is fine. If possible, I'd like the same list each month going forward.
>
> This is for a free public website that maps development activity in the Twin Ports ([site URL]). Please let me know of any fees before you process the request.
>
> Thank you,
> [Name] · [email] · [phone]

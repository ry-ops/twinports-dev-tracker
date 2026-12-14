"""Download agenda PDFs for meetings within the last N days and convert them to text."""
import datetime as dt, json, pathlib, subprocess, sys, time, urllib.request
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
meetings = json.load(open(sys.argv[1])); out = pathlib.Path(sys.argv[2]); days = int(sys.argv[3]) if len(sys.argv) > 3 else 365
out.mkdir(parents=True, exist_ok=True)
today = dt.date.today()
for m in meetings:
    d = dt.datetime.strptime(m["date"], "%m/%d/%Y").date()
    if not m["agenda_pdf"] or not (today - dt.timedelta(days=days) <= d <= today + dt.timedelta(days=45)):
        continue
    pdf = out / f"{d.isoformat()}-agenda.pdf"
    if not pdf.exists() or d >= today:
        try:
            req = urllib.request.Request(m["agenda_pdf"], headers={"User-Agent": UA})
            pdf.write_bytes(urllib.request.urlopen(req, timeout=60).read()); time.sleep(1)
        except OSError as err:
            print(f"skip {d}: {err}", file=sys.stderr)
            if not pdf.exists(): continue
    subprocess.run(["pdftotext", "-layout", str(pdf), str(pdf.with_suffix(".txt"))], check=True)
    print(d, pdf.stat().st_size)

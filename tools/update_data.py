"""Refresh break-in data from LAPD open data. Standard library only.
Usage: python tools/update_data.py            (download the latest)
       python tools/update_data.py file.csv   (use an export you already have)
Leaves the existing data alone if anything looks wrong."""
import csv, datetime as dt, io, json, pathlib, re, sys, urllib.request
OUT = pathlib.Path(__file__).resolve().parent.parent / "data"
URL = "https://data.lacity.org/api/views/k7nn-b2ep/rows.csv?accessType=DOWNLOAD"
FIRST = (2025, 1)      # LAPD's new system was still rolling out before this
KEEP = 24              # most recent full months to keep
STREET = {"Street/Parkway", "Highway / Road / Alley / Street", "Sidewalk", "Alley"}
NEED = ["CaseNo", "Date OCC", "NIBR Code", "Premise Desc", "LOCATION", "LAT", "LON"]

def when(t):
    for f in ("%Y %b %d %I:%M:%S %p", "%m/%d/%Y %I:%M:%S %p", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try: return dt.datetime.strptime(t.strip(), f)
        except ValueError: pass

def main():
    src = open(sys.argv[1], encoding="utf-8-sig", newline="") if len(sys.argv) > 1 else io.TextIOWrapper(
        urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "good-spot"}), timeout=600), encoding="utf-8-sig", newline="")
    rows = csv.DictReader(src)
    missing = [c for c in NEED if c not in (rows.fieldnames or [])]
    if missing: sys.exit(f"LAPD changed the file. Missing columns: {missing}")
    seen, recs = set(), []
    for r in rows:
        if r["NIBR Code"].strip() != "23F" or r["CaseNo"] in seen: continue
        seen.add(r["CaseNo"]); t = when(r["Date OCC"])
        if t: recs.append((t, r))
    if not recs: sys.exit("No break-ins found. Data left unchanged.")
    last = max(t for t, _ in recs); y, m = last.year, last.month      # newest month is partial
    end = y * 12 + m - 1; start = max(FIRST[0] * 12 + FIRST[1] - 1, end - KEEP)
    blocks, reports, dropped = {}, [], 0
    for t, r in recs:
        k = t.year * 12 + t.month - 1
        if not start <= k < end: continue
        try: la, lo = float(r["LAT"]), float(r["LON"])
        except ValueError: la = lo = 0
        if not (33.6 < la < 34.4 and -118.75 < lo < -118.1): dropped += 1; continue
        key = (re.sub(r"\s+", " ", r["LOCATION"]).strip(), la, lo)
        reports.append((key, k - start, t.weekday(), t.hour, int(r["Premise Desc"].strip() in STREET)))
        blocks[key] = 0
    old = json.loads((OUT / "meta.json").read_text()) if (OUT / "meta.json").exists() else None
    if old and len(reports) / (end - start) < .6 * old["mapped"] / old["months"]:
        sys.exit("Far fewer reports than last time. Data left unchanged.")
    for i, k in enumerate(sorted(blocks)): blocks[k] = i
    with open(OUT / "blocks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "lat", "lon"]); w.writerows(sorted(blocks))
    with open(OUT / "reports.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow("bmwhs"); w.writerows((blocks[k], *x) for k, *x in reports)
    name = lambda k: dt.date(k // 12, k % 12 + 1, 1).strftime("%B %Y")
    d = dt.date.today() if len(sys.argv) < 2 else last.date()
    meta = dict(months=end - start, **{"from": name(start), "to": name(end - 1)}, exported=f"{d:%B} {d.day}, {d.year}", mapped=len(reports), dropped=dropped)
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1)); print(meta)
main()

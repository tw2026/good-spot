"""Refresh the list of big games. Standard library only, no key needed.
Games come from ESPN's public scoreboards. If they fail, the last known games are kept.
Concerts and theater are links to each venue's calendar: see "url" in data/venues.json."""
import datetime as dt, json, pathlib, re, sys, urllib.parse, urllib.request
OUT = pathlib.Path(__file__).resolve().parent.parent / "data"
DAYS = 28
LEAGUES = ["basketball/nba", "basketball/wnba", "hockey/nhl", "baseball/mlb", "soccer/usa.1", "soccer/usa.nwsl",
           "football/college-football", "basketball/mens-college-basketball"]
VENUES = [(v["name"], re.compile(v["match"], re.I)) for v in json.loads((OUT / "venues.json").read_text())]
UTC = dt.timezone.utc

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "good-spot"}), timeout=60) as r:
        return json.load(r)

def venue(name): return next((n for n, m in VENUES if m.search(name or "")), None)
def iso(t): return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ")
def parse(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))

def games(now, fetch=get):
    out, ok = [], 0
    for lg in LEAGUES:
        for w in range(0, DAYS, 7):
            a, b = now + dt.timedelta(days=w - (w == 0)), now + dt.timedelta(days=w + 6)
            q = {"dates": f"{a:%Y%m%d}-{b:%Y%m%d}", "limit": 1000}
            if "college" in lg: q["groups"] = 50 if "basket" in lg else 80
            try: d = fetch(f"https://site.api.espn.com/apis/site/v2/sports/{lg}/scoreboard?" + urllib.parse.urlencode(q))
            except Exception as e: print("skip", lg, w, repr(e)[:120]); continue
            ok += 1
            for e in d.get("events", []):
                c = (e.get("competitions") or [{}])[0]; v = venue((c.get("venue") or {}).get("fullName"))
                st = ((e.get("status") or {}).get("type") or {}).get("name", "")
                if not v or c.get("timeValid") is False or re.search("POSTPONED|CANCEL", st): continue
                team = {t.get("homeAway"): (t.get("team") or {}) for t in c.get("competitors", [])}
                nm = lambda k: team.get(k, {}).get("shortDisplayName") or team.get(k, {}).get("displayName")
                n = f"{nm('home')} vs {nm('away')}" if nm("home") and nm("away") else e.get("name")
                out.append(dict(n=n, v=v, t=iso(parse(e["date"])), k="game"))
    return out if ok >= len(LEAGUES) * DAYS // 14 else None      # at least half the requests worked

def merge(old, g, now):
    src = dict(old.get("sources", {}))
    if g is None: g = old.get("events", [])
    else: src["game"] = iso(now)
    out = []
    for e in sorted(g, key=lambda e: e["t"]):
        if parse(e["t"]) < now - dt.timedelta(hours=6): continue
        if any(o["v"] == e["v"] and abs(parse(o["t"]) - parse(e["t"])) < dt.timedelta(hours=2) for o in out): continue
        out.append(e)
    return dict(sources=src, events=out)

def main():
    now = dt.datetime.now(UTC); f = OUT / "events.json"; old = json.loads(f.read_text()) if f.exists() else {}
    g = games(now); new = merge(old, g, now)
    f.write_text(json.dumps(new, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(new["events"]), "games", new["sources"])
    if g is None: sys.exit("The schedules didn't load. Kept the last known games.")
if __name__ == "__main__": main()

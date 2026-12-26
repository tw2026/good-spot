"""Refresh the list of big games and shows. Standard library only.
Games come from ESPN's public scoreboards (no key needed).
Shows come from Ticketmaster if a free key is saved as TICKETMASTER_KEY.
If a source fails, its last known events are kept."""
import datetime as dt, json, os, pathlib, re, sys, time, urllib.parse, urllib.request
OUT = pathlib.Path(__file__).resolve().parent.parent / "data"
DAYS = 28
LEAGUES = ["basketball/nba", "basketball/wnba", "hockey/nhl", "baseball/mlb", "soccer/usa.1", "soccer/usa.nwsl",
           "football/college-football", "basketball/mens-college-basketball"]
SKIP = re.compile(r"\b(parking|vip|suites?|(arena|stadium|backstage|vip) tours?|upgrade|add-on|package|voucher|test event)\b", re.I)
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

def shows(now, key, fetch=get):
    out = []
    for w in range(0, DAYS, 4):
        a, b = now + dt.timedelta(days=w), now + dt.timedelta(days=w + 4); page = 0
        while page < 5:
            q = dict(apikey=key, latlong="34.07,-118.32", radius=14, unit="miles", size=200, page=page, sort="date,asc",
                     startDateTime=f"{a:%Y-%m-%dT%H:%M:%SZ}", endDateTime=f"{b:%Y-%m-%dT%H:%M:%SZ}")
            try: d = fetch("https://app.ticketmaster.com/discovery/v2/events.json?" + urllib.parse.urlencode(q))
            except Exception as e: print("Ticketmaster failed:", type(e).__name__, getattr(e, "code", "")); return None
            for e in d.get("_embedded", {}).get("events", []):
                v = venue((e.get("_embedded", {}).get("venues") or [{}])[0].get("name")); s = e.get("dates", {}).get("start", {})
                st = e.get("dates", {}).get("status", {}).get("code", "")
                if not v or not s.get("dateTime") or s.get("timeTBA") or s.get("noSpecificTime") or SKIP.search(e["name"]) or st in ("cancelled", "canceled", "postponed"): continue
                out.append(dict(n=e["name"].strip(), v=v, t=iso(parse(s["dateTime"])), k="show"))
            page += 1; time.sleep(.3)
            if page >= d.get("page", {}).get("totalPages", 1): break
    return out

def merge(old, g, s, now):
    src = dict(old.get("sources", {})); keep = lambda k: [e for e in old.get("events", []) if e["k"] == k]
    if g is None: g = keep("game")
    else: src["game"] = iso(now)
    if s is None: s = keep("show")
    else: src["show"] = iso(now)
    out = []
    for e in sorted(g, key=lambda e: e["t"]) + sorted(s, key=lambda e: e["t"]):      # games first, so a ticket listing for the same game is dropped
        if parse(e["t"]) < now - dt.timedelta(hours=6): continue
        if any(o["v"] == e["v"] and abs(parse(o["t"]) - parse(e["t"])) < dt.timedelta(hours=2) for o in out): continue
        out.append(e)
    return dict(sources=src, events=sorted(out, key=lambda e: e["t"]))

def main():
    now = dt.datetime.now(UTC); f = OUT / "events.json"; old = json.loads(f.read_text()) if f.exists() else {}
    key = os.environ.get("TICKETMASTER_KEY", "").strip()
    if not key: print("No TICKETMASTER_KEY, so only games are updated.")
    g, s = games(now), shows(now, key) if key else None
    new = merge(old, g, s, now); f.write_text(json.dumps(new, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(new["events"]), "events", new["sources"])
    if g is None and s is None: sys.exit("No source worked. Kept the last known events.")
if __name__ == "__main__": main()

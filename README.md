# Good Spot

Find street parking in Los Angeles with fewer reported car break-ins.

## Put it online (GitHub Pages, free, about 10 minutes, on a computer)

1. Make a free account at github.com, then create a new **public** repository called `park-la`.
2. Choose **uploading an existing file** and drag in everything inside this folder. Commit.
   On a Mac, press Cmd+Shift+. first so the hidden `.github` folder shows up.
3. Go to **Settings > Pages**. Under Branch pick `main` and `/ (root)`, then Save.
4. After a minute or two your link appears there: `https://YOURNAME.github.io/park-la/`

## Put it on your phone

- **iPhone:** open the link in Safari, tap Share, then Add to Home Screen.
- **Android:** open the link in Chrome, then menu > Add to Home screen or Install app.
- Allow location when it asks, so "Park near me now" works.

## Automatic data updates

`.github/workflows/update.yml` checks LAPD's open data every Wednesday.
To run it now: **Actions > Refresh break-in data > Run workflow**. If it can't save, go to
**Settings > Actions > General > Workflow permissions** and choose Read and write.
If LAPD changes its file or the numbers look wrong, it stops and keeps the old data.
By hand: `python tools/update_data.py export.csv`

GitHub pauses scheduled runs after about 60 days without activity in the repository. It emails you first.

## Live open spots

The app asks LA's open data (`data.lacity.org`, dataset `e7h6-4a3e`) which metered spaces are vacant, straight from the phone.
Only blocks with city sensors have it. It checks every two minutes while a plan for the current hour is on screen.

## Games and shows

- **Games** need no setup or key. `.github/workflows/events.yml` refreshes `data/events.json` every morning.
  To check it now: **Actions > Refresh games > Run workflow**.
- **Concerts and theater** aren't tracked automatically. When you plan near a venue, the app links to its calendar.
  Venues and links are in `data/venues.json`. Edit a `url` there if a link stops working.

## Garages

`data/garages.json` is a hand-picked list of larger public garages and lots. Each line is one place.
Edit a line to fix a price, delete it to remove a place, or copy one to add another, then commit.
Sources: City of LA parking lot report (Dec 2023), LADOT rates adopted June 2025, and venue parking pages.

## Your own web address (optional)

1. Buy a domain.
2. **First, on GitHub:** Settings > Pages > Custom domain. Enter it and save.
3. **Then, at the registrar's DNS page,** remove any parking records and add:
   - four `A` records for `@`: 185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153
   - one `CNAME` record for `www` pointing to `YOURNAME.github.io`
4. When GitHub's DNS check passes, turn on **Enforce HTTPS** (up to 24 hours). Location only works over HTTPS.

Uploading a new version? Don't delete the `CNAME` file GitHub adds.

## What to know

- Counts are reports, not odds. Never promise that a spot is safe.
- Meter limits and prices come from LADOT and may not match the sign. Hours, sweeping and permits aren't included.
- Only the City of LA is covered. Location stays on the phone; the app has no accounts or tracking. Live spots send only meter IDs to the city's site.
- "Ask" only works in the Claude version. On your own site it would need a server and an API key.

## Credits

Made by Thierry Wijaya (thierryw@uci.edu, linkedin.com/in/thierry-wijaya).

LAPD NIBRS Offenses Dataset and LADOT Metered Parking Inventory (City of Los Angeles). Streets (c) OpenStreetMap
contributors, ODbL, via github.com/jordanhilado/floodfill. Neighborhoods: Los Angeles Times Mapping L.A.
Map drawing: MapLibre GL JS (BSD). Map tiles: OpenFreeMap, (c) OpenMapTiles, OpenStreetMap data. Font: Manrope (OFL).

"""Work out the exact go-live second for this reel (09:00, 11:00, 18:00 or 21:00 IST) -> GITHUB_OUTPUT `at` (unix time).
It does not sleep: post_reel.py uploads everything first, then waits for `at` and goes live on all platforms at once.
SLOT=HH:MM (passed by kick.yml) pins the slot; if it already passed, go live right away.
Without SLOT (manual run): the nearest slot not more than 45 min in the past. POST_NOW=true -> right away.
"""
import datetime as dt, os, time
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SLOTS = [(9, 0), (11, 0), (18, 0), (21, 0)]
now = dt.datetime.now(IST)
pin = os.environ.get("SLOT", "").strip()
if pin:
    h, m = map(int, pin.split(":"))
    best = now.replace(hour=h, minute=m, second=0, microsecond=0)
else:
    best = min(s for day in (0, 1) for h, m in SLOTS
               for s in [(now + dt.timedelta(days=day)).replace(hour=h, minute=m, second=0, microsecond=0)]
               if s - now > dt.timedelta(minutes=-45))
wait = (best - now).total_seconds()
if os.environ.get("POST_NOW") == "true" or wait <= 0 or wait > 3 * 3600:
    at = time.time(); print(f"go live right away (slot {best:%H:%M}, wait would be {wait / 60:.0f} min)")
else:
    at = best.timestamp(); print(f"go live at {best:%H:%M:%S} IST ({wait / 60:.0f} min from now)")
if os.environ.get("GITHUB_OUTPUT"):
    with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write(f"at={int(at)}\n")

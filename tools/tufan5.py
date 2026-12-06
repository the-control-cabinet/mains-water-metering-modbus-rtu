# tufan5.py - shower peak flow as metered, per day (read-only). Prints to the terminal (don't write analysis files into /config/www: it's served without a login)
# The shower's real flow is set by the plumbing (~18-20 L/min); if the metered peak halves, the meter under-read.
import sqlite3, datetime as dt, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
U = 'sensor.utility_room_esp32_utility_room_'
mid = lambda s: (db.execute("select id from statistics_meta where statistic_id=?", (s,)).fetchone() or [None])[0]
def col(s, c): return {int(t): v for t, v in db.execute("select start_ts, %s from statistics where metadata_id=?" % c, (mid(U + s),)) if v is not None}
F, R, PK = col('mains_water_flow', 'max'), col('meter_flow_uncorrected', 'max'), col('last_draw_peak_flow', 'max')
out = ['day         hours>=8  corrected max (top 3 hours)        raw meter max (same hours)   last-draw peak max']
days = sorted({dt.datetime.fromtimestamp(t).date() for t in F})
for d in days:
    hs = sorted([t for t in F if dt.datetime.fromtimestamp(t).date() == d and F[t] >= 8], key=lambda t: -F[t])
    top = hs[:3]
    pk = [PK[t] for t in PK if dt.datetime.fromtimestamp(t).date() == d]
    out.append('%s   %3d     %-34s %-28s %s' % (d, len(hs), ' '.join('%.1f' % F[t] for t in top), ' '.join('%.2f' % R[t] if t in R else '-' for t in top),
               '%.1f' % max(pk) if pk else '-'))
print('\n'.join(out))

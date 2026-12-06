# tufan4.py - does the mid-Nov gap sit in the shower-flow hours? Read-only. Prints to the terminal (don't write analysis files into /config/www: it's served without a login)
# Splits each day's metered litres into hours whose corrected flow peaked >= 12 L/min (showers, baths, outside
# tap) and all other hours, then fits Yorkshire Water = a x high + b x other per period (a, b = how much more
# the water company saw per metered litre in each kind of hour).
import sqlite3, datetime as dt, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
U = 'sensor.utility_room_esp32_utility_room_'
mid = lambda s: (db.execute("select id from statistics_meta where statistic_id=?", (s,)).fetchone() or [None])[0]
used = [(t, s) for t, s in db.execute("select start_ts, sum from statistics where metadata_id=? and sum is not null order by start_ts", (mid(U + 'mains_water_used'),))]
fmax = {int(t): v for t, v in db.execute("select start_ts, max from statistics where metadata_id=?", (mid(U + 'mains_water_flow'),))}
ywm = (db.execute("select id from statistics_meta where statistic_id like 'yorkshire_water:daily_consumption%'").fetchone() or [None])[0]
yw = {}
for t, s in db.execute("select start_ts, state from statistics where metadata_id=?", (ywm,)):
    if s is not None: d = dt.datetime.fromtimestamp(t).date(); yw[d] = yw.get(d, 0) + s
hi, lo, hh = {}, {}, {}
for (t0, s0), (t1, s1) in zip(used, used[1:]):
    v = s1 - s0
    if v < 0 or v > 2000: continue
    d = dt.datetime.fromtimestamp(t1).date()       # sum at the end of hour t1 covers hour t1
    if (fmax.get(int(t1)) or 0) >= 12: hi[d] = hi.get(d, 0) + v; hh[d] = hh.get(d, 0) + 1
    else: lo[d] = lo.get(d, 0) + v
out = ['day         TUF_high  TUF_other  high_h |  YW    gap   gap/high']
for d in sorted(set(hi) | set(lo)):
    if d < dt.date(2026, 10, 23): continue
    h, l, y = hi.get(d, 0), lo.get(d, 0), yw.get(d)
    g = None if y is None else y - h - l
    out.append('%s   %6.0f    %6.0f    %3d   | %5s  %5s  %5s' % (d, h, l, hh.get(d, 0), '-' if y is None else '%.0f' % y,
               '-' if g is None else '%.0f' % g, '-' if g is None or h < 50 else '%.2f' % (g / h)))
def fit(a, b):
    rows = [(hi.get(d, 0), lo.get(d, 0), yw[d]) for d in yw if a <= d <= b and (d in hi or d in lo)]
    if len(rows) < 4: return 'n=%d' % len(rows)
    # least squares y = A*h + B*l (no intercept)
    shh = sum(h * h for h, l, y in rows); sll = sum(l * l for h, l, y in rows); shl = sum(h * l for h, l, y in rows)
    shy = sum(h * y for h, l, y in rows); sly = sum(l * y for h, l, y in rows); det = shh * sll - shl * shl
    A = (shy * sll - sly * shl) / det; B = (sly * shh - shy * shl) / det
    res = [y - A * h - B * l for h, l, y in rows]
    return 'YW = %.2f x high + %.2f x other   (n=%d, residual sd %.0f L)' % (A, B, len(rows), st.pstdev(res))
out += ['', 'fits (1.00 = the meter matched the water company for that kind of hour):',
        '  23 Oct-1 Nov : ' + fit(dt.date(2026, 10, 23), dt.date(2026, 11, 1)),
        '  2-10 Nov     : ' + fit(dt.date(2026, 11, 2), dt.date(2026, 11, 10)),
        '  11-17 Nov    : ' + fit(dt.date(2026, 11, 11), dt.date(2026, 11, 17)),
        '  18-23 Nov    : ' + fit(dt.date(2026, 11, 18), dt.date(2026, 11, 23)),
        '  24-30 Nov    : ' + fit(dt.date(2026, 11, 24), dt.date(2026, 11, 30))]
print('\n'.join(out))

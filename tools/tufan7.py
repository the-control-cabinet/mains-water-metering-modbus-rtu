# tufan7.py - reverse flow: the meter's own negative and positive totalisers per day vs the gap (read-only)
import sqlite3, datetime as dt
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
U = 'sensor.utility_room_esp32_utility_room_'
out = []
def meta(s):
    return db.execute("select id, unit_of_measurement, has_sum, mean_type from statistics_meta where statistic_id=?", (s,)).fetchone() if True else None
def lastval(s):
    try: m = db.execute("select id, unit_of_measurement from statistics_meta where statistic_id=?", (s,)).fetchone()
    except Exception: m = None
    if not m: return {}, None
    d = {}
    for t, st_, mx, mn, sm in db.execute("select start_ts, state, max, min, sum from statistics where metadata_id=? order by start_ts", (m[0],)):
        v = st_ if st_ is not None else mx
        if v is not None: d[dt.datetime.fromtimestamp(t).date()] = (v, mn if mn is not None else v)
    return d, m[1]
NEG, nu = lastval(U + 'meter_stats_total_negative'); POS, pu = lastval(U + 'meter_stats_total_positive')
out.append('units: total_negative %s, total_positive %s (the meter keeps these itself; m3 on most TUF-2000M setups)' % (nu, pu))
m = db.execute("select id from statistics_meta where statistic_id=?", (U + 'mains_water_used',)).fetchone()
last = {}
for t, s in db.execute("select start_ts, sum from statistics where metadata_id=? and sum is not null order by start_ts", (m[0],)):
    last[dt.datetime.fromtimestamp(t).date()] = s
ywm = db.execute("select id from statistics_meta where statistic_id like 'yorkshire_water:daily_consumption%'").fetchone()
yw = {}
for t, s in db.execute("select start_ts, state from statistics where metadata_id=?", (ywm[0],)):
    if s is not None: d = dt.datetime.fromtimestamp(t).date(); yw[d] = yw.get(d, 0) + s
out.append('(negative total taken from each day\'s minimum)')
out.append('day         neg_total  neg_change   pos_total  pos_change | ESP litres  YW litres  gap')
days = sorted(set(NEG) | set(POS))
prev = {}
for d in days:
    if d < dt.date(2026, 10, 22): continue
    n = NEG.get(d, (None, None))[1]; p = POS.get(d, (None, None))[0]   # negative: the day's MIN is its latest value
    dn = None if n is None or 'n' not in prev else n - prev['n']
    dp = None if p is None or 'p' not in prev else p - prev['p']
    pd_ = d - dt.timedelta(days=1)
    e = last[d] - last[pd_] if d in last and pd_ in last else None
    y = yw.get(d)
    g = lambda x, f: '-' if x is None else f % x
    out.append('%s  %9s  %9s  %9s  %9s | %8s  %8s  %6s' % (d, g(n, '%.3f'), g(dn, '%+.3f'), g(p, '%.3f'), g(dp, '%+.3f'), g(e, '%.0f'), g(y, '%.0f'),
               g(y - e if y is not None and e is not None else None, '%.0f')))
    if n is not None: prev['n'] = n
    if p is not None: prev['p'] = p
m2 = db.execute("select id from statistics_meta where statistic_id=?", (U + 'meter_stats_total_negative',)).fetchone()
if m2:
    rows = db.execute("select start_ts, state, mean, min, max, sum from statistics where metadata_id=? order by start_ts", (m2[0],)).fetchall()
    out.append('')
    out.append('negative totaliser raw statistics rows (first 3, every 48th, last 3): start, state, mean, min, max, sum')
    for i, r in enumerate(rows):
        if i < 3 or i % 48 == 0 or i >= len(rows) - 3:
            out.append('  %s  %s' % (dt.datetime.fromtimestamp(r[0]).strftime('%d %b %H:%M'), r[1:]))
print('\n'.join(out))

# tufan3.py - is there water moving at night that the flow meter doesn't count? Read-only. Prints to the terminal (don't write analysis files into /config/www: it's served without a login)
# Night = 02:00-05:00. Hourly long-term statistics (mean and min) of the meter's Reynolds number, its raw
# (uncorrected) flow and the corrected flow; hours with any corrected draw are skipped.
import sqlite3, datetime as dt, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
U = 'sensor.utility_room_esp32_utility_room_'
def h(sid, col):
    m = db.execute("select id from statistics_meta where statistic_id=?", (U + sid,)).fetchone()
    return {} if not m else {int(t): v for t, v in db.execute("select start_ts, %s from statistics where metadata_id=?" % col, (m[0],))}
REm, REn, REx = h('meter_stats_reynolds_number', 'mean'), h('meter_stats_reynolds_number', 'min'), h('meter_stats_reynolds_number', 'max')
RAWm, RAWx = h('meter_flow_uncorrected', 'mean'), h('meter_flow_uncorrected', 'max')
Fx = h('mains_water_flow', 'max')
UPm = h('meter_stats_ts2_upstream_strength', 'mean')
out = ['night 02:00-05:00, quiet hours only (corrected flow max = 0)',
       'date        quiet_h  Re_mean  Re_min  Re_max | raw_mean  raw_max (L/min) | strength']
days = sorted({dt.datetime.fromtimestamp(t).date() for t in REm})
for d in days:
    hs = [int(dt.datetime(d.year, d.month, d.day, hh).timestamp()) for hh in (2, 3, 4)]
    q = [t for t in hs if t in REm and (Fx.get(t) or 0) == 0]
    if not q: out.append('%s  no quiet night hours' % d); continue
    m = lambda D, f=st.mean: (lambda w: f(w) if w else None)([D[t] for t in q if D.get(t) is not None])
    g = lambda x, p: '-' if x is None else p % x
    out.append('%s   %d     %6s  %6s  %6s | %7s  %7s | %5s' % (d, len(q), g(m(REm), '%.0f'), g(m(REn, min), '%.0f'), g(m(REx, max), '%.0f'),
               g(m(RAWm), '%.3f'), g(m(RAWx, max), '%.3f'), g(m(UPm), '%.1f')))
print('\n'.join(out))

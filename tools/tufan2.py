# tufan2.py - TUF-2000M: long-term (hourly statistics) view back to October, read-only. Prints to the terminal (don't write analysis files into /config/www: it's served without a login)
import sqlite3, datetime as dt, statistics as st, math
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
out = []
def P(*a): out.append(' '.join(str(x) for x in a))
U = 'sensor.utility_room_esp32_utility_room_'
def meta(sid):
    r = db.execute("select id, unit_of_measurement from statistics_meta where statistic_id=?", (sid,)).fetchone()
    return r if r else (None, None)
def hourly(sid, col='mean'):
    mid, _ = meta(sid)
    if not mid: return {}
    return {int(ts): v for ts, v in db.execute("select start_ts, %s from statistics where metadata_id=? and %s is not null" % (col, col), (mid,))}
P('== statistics available (hours, first)')
cands = ['mains_water_used', 'mains_water_flow', 'meter_flow_uncorrected', 'meter_stats_ts2_upstream_strength', 'meter_stats_ts2_downstream_strength',
         'meter_stats_reynolds_number', 'meter_stats_travel_time_ratio', 'meter_stats_fluid_sound_speed', 'last_draw_volume', 'core_last_draw_raw_volume_uncorrected']
for c in cands:
    mid, unit = meta(U + c)
    if mid:
        n, t1 = db.execute("select count(*), min(start_ts) from statistics where metadata_id=?", (mid,)).fetchone()
        P('  %-45s %5d h from %s  [%s]' % (c, n, dt.datetime.fromtimestamp(t1).strftime('%d %b'), unit))
    else: P('  %-45s none' % c)
yw = db.execute("select id, statistic_id, unit_of_measurement from statistics_meta where statistic_id like 'yorkshire_water:%'").fetchall()
for mid, sid, unit in yw:
    n, t1 = db.execute("select count(*), min(start_ts) from statistics where metadata_id=?", (mid,)).fetchone()
    P('  YW %-40s %5d rows from %s [%s]' % (sid.split(':')[1].rsplit('_', 1)[0] + '_<ref>', n, dt.datetime.fromtimestamp(t1).strftime('%d %b') if t1 else '-', unit))
ywc = next((m for m, s, u in yw if 'daily_consumption' in s), None)

# daily TUF litres from the sum of mains_water_used (last sum of the day - last sum of the previous day)
mid, unit = meta(U + 'mains_water_used')
tuf = {}
if mid:
    last = {}
    for ts, s in db.execute("select start_ts, sum from statistics where metadata_id=? and sum is not null order by start_ts", (mid,)):
        last[dt.datetime.fromtimestamp(ts).date()] = s
    ds = sorted(last)
    for a, b in zip(ds, ds[1:]): tuf[b] = (last[b] - last[a]) * (1000 if unit and unit.lower().startswith('m') else 1)
ywd = {}
if ywc:
    for ts, s, sm in db.execute("select start_ts, state, sum from statistics where metadata_id=? order by start_ts", (ywc,)):
        d = dt.datetime.fromtimestamp(ts).date()
        if s is not None: ywd[d] = ywd.get(d, 0) + s
F = hourly(U + 'mains_water_flow', 'max'); FM = hourly(U + 'mains_water_flow')
RAW = hourly(U + 'meter_flow_uncorrected'); UP = hourly(U + 'meter_stats_ts2_upstream_strength'); DN = hourly(U + 'meter_stats_ts2_downstream_strength')
RE = hourly(U + 'meter_stats_reynolds_number', 'max'); REm = hourly(U + 'meter_stats_reynolds_number')
nid, nu = meta('sensor.back_garden_outdoor_temp_sensor_temperature')
OUT = {int(t): ((v - 32) * 5 / 9 if nu and nu.endswith('F') else v) for t, v in db.execute("select start_ts, mean from statistics where metadata_id=? and mean is not null", (nid,))} if nid else {}
P(''); P('== daily: TUF vs Yorkshire Water, and the meter in hours with a real draw (corrected flow max >= 8 L/min)')
P('  corr/raw = mean corrected flow / mean raw meter flow in those hours (the correction the table applied)')
P('  day         TUF L   YW L  TUF/YW | busy_h  corr/raw  up    down   Re_max   | outdoor')
days = sorted(set(tuf) | set(ywd))
for d in days:
    if d < dt.date(2026, 10, 15): continue
    hs = [t for t in F if dt.datetime.fromtimestamp(t).date() == d and F[t] is not None and F[t] >= 8]
    cr = [FM[t] / RAW[t] for t in hs if t in FM and t in RAW and RAW[t] and RAW[t] > 0.05]
    m = lambda dd: (lambda w: st.mean(w) if w else None)([dd[t] for t in hs if t in dd and dd[t] is not None])
    o = [OUT[t] for t in OUT if dt.datetime.fromtimestamp(t).date() == d]
    g = lambda x, p='%.1f': '-' if x is None else p % x
    t_, y_ = tuf.get(d), ywd.get(d)
    P('  %s  %6s  %5s  %5s | %4d   %6s  %5s  %5s  %7s | %5s' % (d, g(t_, '%.0f'), g(y_, '%.0f'), g(t_ / y_ if t_ and y_ else None, '%.2f'),
      len(hs), g(st.mean(cr) if cr else None, '%.2f'), g(m(UP)), g(m(DN)), g(m(RE), '%.0f'), g(st.mean(o) if o else None)))
print('\n'.join(out))

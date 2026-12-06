# tufan6.py - utility room humidity / dew point vs the meter's November shortfall (read-only). Prints to the terminal (don't write analysis files into /config/www: it's served without a login)
import sqlite3, datetime as dt, statistics as st, math
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
ids = [r[0] for r in db.execute("select statistic_id from statistics_meta where statistic_id like 'sensor.%utility%humid%' or statistic_id like 'sensor.%utility_room%temperature' or statistic_id like 'sensor.temp_rh_sensor_utility%'")]
out = ['utility room statistics found: ' + ', '.join(ids)]
rh = next((i for i in ids if 'humid' in i), None); tt = next((i for i in ids if 'temperature' in i and 'esp32' not in i and 'cold' not in i), None)
out.append('using humidity: %s   temperature: %s' % (rh, tt))
def daily(sid, col):
    m = db.execute("select id, unit_of_measurement from statistics_meta where statistic_id=?", (sid,)).fetchone()
    if not m: return {}
    f = (lambda v: (v - 32) * 5 / 9) if (m[1] or '').endswith('F') else (lambda v: v)
    d = {}
    for t, v in db.execute("select start_ts, %s from statistics where metadata_id=? and %s is not null" % (col, col), (m[0],)):
        d.setdefault(dt.datetime.fromtimestamp(t).date(), []).append(f(v) if 'temp' in sid else v)
    return d
R, Rx, T = daily(rh, 'mean') if rh else {}, daily(rh, 'max') if rh else {}, daily(tt, 'mean') if tt else {}
def dew(t, h):
    a, b = 17.62, 243.12; g = math.log(h / 100) + a * t / (b + t); return b * g / (a - g)
out.append('day         RH_mean  RH_max  room_T  dew_point  hours_dew>=10C')
for d in sorted(set(R) | set(T)):
    if d < dt.date(2026, 10, 20): continue
    r, rx, t = R.get(d), Rx.get(d), T.get(d)
    hrs = sum(1 for a, b in zip(r or [], t or []) if a and dew(b, a) >= 10) if r and t else 0
    out.append('%s   %5s   %5s   %5s   %6s     %d' % (d, '%.0f' % st.mean(r) if r else '-', '%.0f' % max(rx) if rx else '-',
               '%.1f' % st.mean(t) if t else '-', '%.1f' % dew(st.mean(t), st.mean(r)) if r and t else '-', hrs))
print('\n'.join(out))

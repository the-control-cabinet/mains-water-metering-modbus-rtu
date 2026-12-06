# tufan.py - TUF-2000M signal investigation (read-only). Prints to the terminal (don't write analysis files into /config/www: it's served without a login)
import sqlite3, datetime as dt, bisect, statistics as st, math
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
out = []
def P(*a): out.append(' '.join(str(x) for x in a))
F = lambda t: dt.datetime.fromtimestamp(t).strftime('%d %b %H:%M')
now = dt.datetime.now().timestamp()
U = 'utility_room_esp32_utility_room_'
ids = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like ? order by entity_id", ('%' + U + '%',))]
def ser(eid, t0=0, num=True):
    r = []
    for ts, s in db.execute("""select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id
                               where m.entity_id=? and s.last_updated_ts>=? order by s.last_updated_ts""", (eid, t0)):
        if s is None: continue
        if not num: r.append((ts, s)); continue
        try: r.append((ts, float(s)))
        except ValueError: pass
    return r
def at(S, t):
    k = bisect.bisect_right([x[0] for x in S], t) - 1
    return S[k][1] if k >= 0 else None
def find(*keys, dom='sensor.'):
    for e in ids:
        if e.startswith(dom) and all(k in e for k in keys): return e
    return None
P('== 1. utility board entities in the recorder (states kept ~10 days)')
for e in ids:
    n, t1 = db.execute("select count(*), min(s.last_updated_ts) from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=?", (e,)).fetchone()
    lts = db.execute("select count(*) from statistics st join statistics_meta sm on st.metadata_id=sm.id where sm.statistic_id=?", (e,)).fetchone()[0]
    last = db.execute("select s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? order by s.last_updated_ts desc limit 1", (e,)).fetchone()
    P('  %-75s %6d states from %s, LTS %4d h, now %s' % (e, n, F(t1) if t1 else '-', lts, last[0] if last else '-'))
E = {
 'ratio': find('travel_time_ratio'), 'sound': find('sound_speed'), 'q': find('signal_quality') or find('quality'),
 'up': find('upstream'), 'down': find('downstream'), 'err': find('error'), 'flow': find('mains_water_flow'),
 'raw': find('meter_flow') or find('raw'), 'press': find('mains_pressure') or find('pressure'),
 'tmain': find('cold_mains_temperature'), 'draw': find('water_draw_active', dom='binary_sensor.'),
}
P(''); P('== 2. entities used'); [P('  %-6s %s' % (k, v)) for k, v in E.items()]
t0 = now - 11 * 86400
S = {k: (ser(v, t0, k not in ('err', 'draw')) if v else []) for k, v in E.items()}
room = next((r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'sensor.%utility_room%temperature' and entity_id not like '%esp32%' and entity_id not like '%cold%'")), None)
outd = 'sensor.back_garden_outdoor_temp_sensor_temperature'
S['room'] = ser(room, t0) if room else []; S['out'] = ser(outd, t0)
P('  room   %s' % room); P('  out    %s' % outd)

# draws
dr = []
for i, (ts, s) in enumerate(S['draw']):
    if s == 'on':
        end = next((t for t, v in S['draw'][i + 1:] if v != 'on'), None)
        if end and end - ts >= 20: dr.append((ts, end))
def win(key, a, b):
    return [v for t, v in S[key] if a <= t <= b]
P(''); P('== 3. draws of 20 s or more (last 11 days): during the draw = mean of readings from 15 s after the start')
P('  start          dur_s  L/min  ratio%  sound m/s  Q     up    down  | mains_end  press_min | room  outdoor')
rows = []
for a, b in dr:
    g = lambda k: (lambda w: st.mean(w) if w else None)(win(k, a + 15, b))
    fl, ra, so, q, up, dn = g('flow'), g('ratio'), g('sound'), g('q'), g('up'), g('down')
    tm = at(S['tmain'], b); pm = min(win('press', a, b), default=None)
    rm, od = at(S['room'], a), at(S['out'], a)
    rows.append(dict(t=a, d=b - a, fl=fl, ra=ra, so=so, q=q, tm=tm, pm=pm, rm=rm, od=od))
    f = lambda x, p='%.1f': '-' if x is None else p % x
    P('  %s  %5.0f  %5s  %6s  %8s  %5s %5s %5s  | %6s  %7s  | %5s %5s' % (F(a), b - a, f(fl), f(ra, '%.2f'), f(so, '%.0f'), f(q, '%.0f'), f(up, '%.0f'), f(dn, '%.0f'), f(tm), f(pm, '%.2f'), f(rm), f(od)))

P(''); P('== 4. hourly at REST (no draw in the hour): mean ratio, sound speed, Q; cold mains probe, room, outdoor')
P('  hour          ratio%  sound   Q    | probe  room  out')
h = t0 - t0 % 3600
while h < now:
    busy = any(a < h + 3600 and b > h for a, b in dr)
    if not busy:
        f = lambda k: (lambda w: st.mean(w) if w else None)(win(k, h, h + 3600))
        ra, so, q = f('ratio'), f('sound'), f('q')
        if ra is not None or so is not None:
            g = lambda x, p='%.1f': '-' if x is None else p % x
            P('  %s  %6s  %6s  %4s  | %5s  %4s  %4s' % (F(h), g(ra, '%.2f'), g(so, '%.0f'), g(q, '%.0f'), g(at(S['tmain'], h + 1800)), g(at(S['room'], h + 1800)), g(at(S['out'], h + 1800))))
    h += 3600

def corr(xs, ys):
    p = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(p) < 5: return None, len(p)
    mx, my = st.mean(x for x, _ in p), st.mean(y for _, y in p)
    sx = math.sqrt(sum((x - mx) ** 2 for x, _ in p)); sy = math.sqrt(sum((y - my) ** 2 for _, y in p))
    if sx == 0 or sy == 0: return None, len(p)
    r = sum((x - mx) * (y - my) for x, y in p) / (sx * sy)
    slope = sum((x - mx) * (y - my) for x, y in p) / sx ** 2
    return (r, slope), len(p)
P(''); P('== 5. correlations across draws (r, slope per unit, n)')
for yk, yn in (('ra', 'ratio %'), ('so', 'sound m/s'), ('q', 'Q')):
    for xk, xn in (('tm', 'mains temp'), ('fl', 'flow L/min'), ('pm', 'pressure min'), ('rm', 'room temp'), ('od', 'outdoor'), ('t', 'time (per day)'), ('d', 'duration s')):
        xs = [r[xk] / 86400 if xk == 't' else r[xk] for r in rows]; ys = [r[yk] for r in rows]
        c, n = corr(xs, ys)
        if c: P('  %-10s vs %-15s r=%+.2f  slope %+.3f  n=%d' % (yn, xn, c[0], c[1], n))
P('  (water: sound speed rises ~4 m/s per K near 10 C; a sound-speed change with no temperature change points at coupling or mounting)')

P(''); P('== 6. daily: TUF litres vs Yorkshire Water, mean draw ratio / sound speed / mains temp')
yw = [r for r in db.execute("select statistic_id, id from statistics_meta where statistic_id like 'yorkshire_water:%'")]
used = E['flow'] and next((r for r in db.execute("select id from statistics_meta where statistic_id like ?", ('%' + U + '%water_used%',))), None)
def daily(mid):
    d = {}
    for ts, s in db.execute("select start_ts, sum from statistics where metadata_id=? order by start_ts", (mid,)):
        if s is None: continue
        day = dt.datetime.fromtimestamp(ts).date(); d.setdefault(day, [s, s]); d[day][1] = s
    return d
D_t = {}
if used:
    dd = daily(used[0]); ks = sorted(dd)
    for i, k in enumerate(ks[1:], 1): D_t[k] = dd[k][1] - dd[ks[i - 1]][1]
D_y = {}
for sid, mid in yw:
    for ts, s, sm in db.execute("select start_ts, state, sum from statistics where metadata_id=? order by start_ts", (mid,)):
        day = dt.datetime.fromtimestamp(ts).date()
        v = s if s is not None else None
        if v is not None: D_y[day] = D_y.get(day, 0) + v
P('  YW statistics: %s' % ([s.split(':')[0] + ':…' for s, _ in yw] or 'none found'))
P('  day         TUF L    YW L   ratio | draws  draw ratio%  sound  mains')
for day in sorted(set(list(D_t)[-40:]) | set(list(D_y)[-40:])):
    if day < (dt.date.today() - dt.timedelta(days=40)): continue
    rr = [r for r in rows if dt.datetime.fromtimestamp(r['t']).date() == day]
    m = lambda k: (lambda w: st.mean(w) if w else None)([r[k] for r in rr if r[k] is not None])
    t, y = D_t.get(day), D_y.get(day)
    g = lambda x, p='%.1f': '-' if x is None else p % x
    P('  %s  %6s  %6s  %5s | %4d  %7s  %6s  %5s' % (day, g(t, '%.0f'), g(y, '%.0f'), g(t / y if t and y else None, '%.2f'), len(rr), g(m('ra'), '%.2f'), g(m('so'), '%.0f'), g(m('tm'))))
print('\n'.join(out))

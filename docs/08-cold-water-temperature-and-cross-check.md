# 08 · Cold Water, the Travel-Time Window and the Smart-Meter Cross-Check

[← Back to README](../README.md)

**Status (16 Nov 2026): the corrected meter reads well below the water company's smart meter as the mains water gets colder. Diagnosis: the install sits near the edge of the meter's travel-time window, and every draw brings the coldest water. Plan: a one-off spacing and pipe-settings check, then a correction fitted against the travel-time ratio and the daily cross-check.**

## 1. Cross-check against the smart meter

A cross-check package (daily TUF totals at 23:59:50 with a 14-day history attribute, and the % difference for the latest date the water company has published) compares this meter with the utility's own smart meter.

| Day | This meter | Smart meter | Difference |
|---|---|---|---|
| 12 Nov | ~480 L | 958 L | **~50 % low** |

The corrected daily totals also fell from ~600 to ~300 L/day over the period as the mains water cooled, with no matching change in household use. Earlier shortfalls were 12-42 %.

## 2. What the meter's own diagnostics show

| Condition | Travel-time ratio | Note |
|---|---|---|
| At rest (room-temperature water in the pipe) | ~102.7 % | Inside the meter's ~100 ± 3 % window |
| During every cold draw (15:30, 18:40, 22:20 on 14-15 Nov) | **108-109 %**, decaying over ~1 h | Outside the window |
| Meter's own sound-speed estimate, cold | 1,367 m/s | Below real water (~1,425 m/s at 5 °C) |

Flow is only measured during draws, which is exactly when the water is coldest and the ratio furthest out of its window.

## 3. Why temperature matters, and what an NTC can and can't fix

Colder water changes the speed of sound, which changes the refraction angle through the pipe wall, so the beam lands off the receiving transducer. That has two effects:

1. **Signal degradation** (ratio out of window, lower quality): physical, so a temperature measurement **can't** fix it. Only the transducer geometry can.
2. **Calculation error** (the meter's assumed sound speed): may be correctable in software **if** it is consistent against temperature.

Re-spacing for each season is not normal practice: a 5-20 °C mains shift changes the sound speed by about 4 %, a few percent error on a well set-up meter. The size of the error here suggests the install sits near the edge of its window to begin with.

## 4. Plan (in order)

1. One-off check: the meter's recommended spacing vs the actual spacing; pipe settings (outside diameter, wall thickness, copper, no lining); re-grease and re-seat the transducers; the low-flow cut-off (small draws lost as zero). Aim to centre the window (warm ~98-99 %, cold ~104-105 %).
2. Then fit a correction against the **travel-time ratio** (itself a temperature proxy measured during every draw), checked against the daily cross-check.
3. A strap-on NTC on the cold main as an independent check (also the cold-feed value for the heating repo's hot water estimate).

## 5. Mains pressure under flow

The README's "about 0.07 bar sag" applies to small draws. At shower flows (7-9 L/min) the mains sags **~0.5-0.6 bar** (≈3.0 → ≈2.4 bar), and recovers to ≈2.9 bar at rest.

## 6. Packages added (13 Nov)

- [`config/homeassistant/water_meter_crosscheck.yaml`](../config/homeassistant/water_meter_crosscheck.yaml): "TUF daily totals" (recorded 23:59:50, 14-day history) and "Water meter cross-check" (% difference for the date of the smart meter's latest reading, which arrives ~4 days late). The utility integration's entity IDs contain the account reference; it is replaced with `<yw_account_ref>` here.
- [`config/homeassistant/water_tariff.yaml`](../config/homeassistant/water_tariff.yaml): tariff helpers (water and sewerage £/m³, return factor, standing charges), defaults automation and an April reminder. Every cost sensor reads these, so a tariff change is one edit. The 2026/27 metered rates were confirmed from the bill page; the supplier's own app/integration costs used last year's water rate and foul-only sewerage, so they under-state.

## 7. Shower sub-metering fixes (12-13 Nov)

- **Shower running:** motion starts it, flow keeps it running (the motion sensor lost people standing still in the shower: a 6 L "shower").
- **Humidity confirmation** threshold +10 → +6 points; running stays on only with confirmation, recent motion or within the first 8 min; usage recorded only when confirmed; status sensor (Off / Starting (awaiting humidity) / Running (confirmed)); back-to-back showers keep separate records with the earlier dry-room humidity baseline.
- First full capture read about half the true flow, consistent with this meter's cold-water shortfall (§1-3).

## 8. Addendum (18-19 Nov 2026): the cross-check fixed, and five days of figures

**Package fix (18 Nov, live):** the cross-check returned the *text* "unknown" when there was nothing to compare, which Home Assistant logged as an invalid state on every reload. It now returns no value instead; the smart meter's `reading_date` is cut to `YYYY-MM-DD` before matching; and the nightly TUF snapshot skips a night with no numeric total instead of recording 0 L. Published: [`config/homeassistant/water_meter_crosscheck.yaml`](../config/homeassistant/water_meter_crosscheck.yaml) (account reference replaced with `<yw_account_ref>`).

**TUF as a share of the smart meter's daily figure:**

| Day | TUF ÷ smart meter |
|---|---|
| 13 Nov | 43 % |
| 14 Nov | 37 % |
| 15 Nov | 43 % |
| 16 Nov | 39 % (cross-check −61.0 %) |
| 17 Nov | 52 % (cross-check −48.1 %) |

**17 Nov in detail (from the history):** the 20 L/min cap engaged for 36 s in total; the drift guard never fired; dropouts lasted at most 6 s. The meter's reverse total grew by 163 L, but that is **at-rest jitter around zero**, not lost water (it does make the meter's own today/month totals meaningless). Every draw was counted, but **under-read**, while the travel-time ratio sat at 104-108 % during the morning showers.

**Conclusion unchanged:** the shortfall is a **scale** error that grows as the water cools (§1-3), not missed draws. **Next:** a cold-water bucket test (10 L, three flow rates × three fills, noting the meter's draw volume and raw totaliser each time) to refit the correction table; then the one-off spacing and pipe-settings check; then the temperature/ratio-based correction.

## 9. Addendum (4 Dec 2026): the cold mains probe, what the meter error really followed, and what the probe feeds

**Probe fitted.** A 10k B3977 strap-on NTC on the incoming copper **upstream of the stopcock and the TS-2 transducers** (closest to the incoming supply, at least 20 cm from the transducers), with paste and foam tape. Wiring on screw terminals only: 3V3 -10k- GPIO4 -NTC- GND, and 100 nF from GPIO4 to 3V3 (in parallel with the 10k; to 3V3 rather than GND for lack of a junction, which passes 3V3 ripple, but the jitter at rest is ±0.1-0.15 K, fine). Firmware: median of 5 one-second readings, 0.1 K delta, open/short guard. At rest the pipe drifts towards the ~22 °C room (14.1 °C after fitting); during a draw it reaches the mains in about 30 s (9.4-9.6 °C on 4 Dec).

**The November error wasn't temperature.** Daily TUF total (corrected) ÷ the Yorkshire Water smart meter:

| Period | TUF ÷ YW | Notes |
|---|---|---|
| 23 Oct-1 Nov | 0.87-1.12 | |
| 2-17 Nov | slid 0.78 → **0.42-0.52** (11-17 Nov) | ratio 108-109 %, sound speed ~1,367 m/s in draws |
| 18-23 Nov | recovered 0.73 → 0.98 | nothing touched (gel, clamp, menu, pipe) |
| 24-30 Nov | **1.02-1.12 (mean 1.054)** | ratio 104.3-104.7 %, sound speed 1,406-1,411 m/s |

Late November was **colder** (outdoor 1-4 °C) than mid-November (3-6 °C), yet the error went away. So a temperature-driven correction isn't supported by the data (and there's no temperature spread in the good period to fit one). The mid-November slide and recovery remain unexplained; the travel-time ratio is the best live indicator of when the meter is out of its window.
- **Site scale staged, not flashed:** 0.949 (= 1/1.054) applied to the corrected flow, plus the ratio and sound speed in long-term statistics. Decision about 10 Dec with more water-company days; until then the ratio and sound speed are kept in long-term statistics through `customize` (no reflash). If the ratio leaves 103-106 % or the cross-check drifts beyond ±10 % for 3+ days: bucket test.

**What the probe feeds ([`cold_mains.yaml`](../config/homeassistant/cold_mains.yaml)):**
- **Mains water temperature**, taken at the end of draws of 60 s or more (the pipe has flushed by then), smoothed half-way to each new reading, kept across restarts. 60 s rather than 90 s so cistern refills count (a ~0.3-0.5 °C warm bias accepted).
- **Hot water estimate:** sets the cylinders' cold feed helper (litres at 40 °C, % charge) to 0.1 °C after each draw, after restarts and if the helper is reset ([heating-plant-monitoring-esphome doc 14](https://github.com/the-control-cabinet/heating-plant-monitoring-esphome/blob/main/docs/14-hot-water-stratification.md)). First value 8.8 °C against the fixed 14 °C used before.
- **Hot water energy stored** (both cylinders, above the mains), **used and reheated today**, and the **heat, gas and cost of each master en-suite shower**.
- **Alerts:** cold water still ≥ 20 °C after 2 min of flow (HSE L8, a summer check); incoming main below 3 °C for 10 min (frost).
- **Daily digest:** a hot water line (mains, stored, used, reheated).
- **Next (needs a few days of data):** hidden-flow detection: at rest the pipe should warm towards the room; if it stays cold for hours, water is moving below the meter's cut-off (cistern fill valve, a weeping expansion relief valve, a filling-loop top-up).

**Lessons.**
- Don't fit a correction to the variable you happen to have just measured: the data showed the error followed something else.
- A strap-on probe reads the mains only while water flows; take the value at the end of a draw, not at rest.
- Home Assistant loads only `*.yaml` from a packages folder: a file saved without the extension is silently ignored.


## 10. Addendum (4-6 Dec 2026): where the November shortfall was, a long-draw health sensor, and what was ruled out

**Where the missing water was ([`tools/tufan.py`](../tools/tufan.py) to [`tufan7.py`](../tools/tufan7.py)).** Hour by hour against the smart meter, the shortfall on 11-17 Nov sat in the **shower-flow hours**: the meter caught only ~30-50 % of shower water while small draws and nights stayed close. So it was an under-read **inside the meter at fast flows**, not missing water.

**Ruled out:**
- **Temperature:** the colder late-November spell read correctly (§9).
- **A continuous trickle** below the cut-off: nights stayed flat, and the error sat in shower hours.
- **Condensation on the pipe:** after draws the cold main nears the dew point (lag the cold main), but humidity and dew point don't line up with the shortfall days.
- **Air, handling, reverse flow:** the transducers weren't touched; the meter's own negative totaliser only grows from its zero offset (about −0.1 L/min at rest), no reverse draws.
- The 11 Nov plumber visit (cylinders depressurised to fit the vessels, no outside work, stopcock untouched) sits at the start of the slide; it may have disturbed air or deposits in the pipe, but that isn't proven.
- A master en-suite toilet that overflows into the bowl for 30-60 s after each flush is real water, but far too small to explain the gap (fill valve float on the to-do list).
- The cause stays open, so the meter now watches itself:

**The meter's own health in fast, settled flow ([`water_meter_health.yaml`](../config/homeassistant/water_meter_health.yaml)).** The travel-time ratio and sound speed swing with water temperature at rest (102.7 %, ~1,436 m/s at deep rest; 105-106.5 %, ~1,385 m/s just after a draw), so only long draws count: sampled every 30 s, at least 60 s into a draw, at 12 L/min or more, published at the end if there were 6+ samples. Since 24 Nov every long draw has read **104.2-104.4 %** (~1,411 m/s, quality 77-79); in November's bad week it was **108-109 %**. Alert (A047) above 106 % or below 102.5 %. v3 (5 Dec): `last_samples` no longer reset by short draws; on 6 Dec two showers published 104.0 and 104.15 % from 10 and 18 samples.

**Dashboard:** the Water Stats card gains *Cold feed (after draw)* and *TT ratio (long draws)* ([`water-stats-card.yaml`](../config/dashboards/water-stats-card.yaml)). `cold_mains.yaml` v7 keeps the signal quality in long-term statistics too.

**Lessons.**
- Find the hours of the error before its cause: hour-by-hour against a reference put the gap in fast flow.
- A meter's diagnostics are only comparable at like conditions; choose the window (long, fast, settled) before setting an alarm band.
- Analysis scripts should print, not write into `/config/www`, which Home Assistant serves without a login.

## 11. Addendum (10 Dec 2026): the site scale tried and reverted, and a watch on the ratio

**The factor.** On 4 Dec, 24-30 Nov gave the meter 1.054× the water company's smart meter, so a 0.949 site scale was staged. On 10 Dec the water company had published nothing after 30 Nov (its integration had also stopped logging in on 9 Dec; re-authenticated). The recheck on the same days gave 0.948, so v2 was flashed at 12:17 with 0.949. Minutes later the refresh brought in 1-8 Dec:

| Days | Meter ÷ water company |
|---|---|
| 24-30 Nov | 1.02-1.11 (≈5 % high) |
| 1-8 Dec | 0.88-1.06, mean ≈0.95 (≈5 % low) |
| 15 days together | 0.997 |

The meter's own ratio (104.2-104.4 %) and sound speed (1410-1414 m/s) stayed flat across the swing, so its diagnostics don't explain it. **No constant factor is supported: v2.1 (12:26) runs with no site scale**, keeping the statistics changes. Some of the daily scatter is day-boundary alignment; flow below the ~0.4 L/min cut-off (a cistern fill valve trickling, for instance) varying week to week is a candidate. Refit after 3-4 weeks of paired days, with mains temperature.

**A watch on the ratio.** Short draws on 10 Dec read 105.7 → 108.6 % and 1389 → 1346 m/s through the afternoon, the signature of the November under-read (108-109 %, ~1367 m/s). But each was a one-minute trickle, and the slow Modbus poll makes short-draw diagnostics unreliable; the A047 long-draw health sensor (showers) is the judge.

**Lessons.**
- Check a correction against fresh reference data before flashing it; one week's factor can flip the next week.
- An integration that silently stops logging in looks like a supplier delay: check its status sensor first.

"""Research-only event selection, outside the controller information boundary."""
import csv
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
from fetch_system_data import SOURCES
from weather_forecast import WeatherForecast

EST = timezone(timedelta(hours=-5), 'EST')
ROOT = Path(__file__).resolve().parent


def prepare(raw=ROOT / 'system_data' / 'raw'):
    manifest = json.loads((raw.parent / 'source_manifest.json').read_text())
    for name, entry in manifest.items():
        if hashlib.sha256((raw / name).read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError(f'Offline source hash mismatch: {name}')
    start = datetime(2026, 1, 23, tzinfo=EST)
    end = datetime(2026, 2, 11, tzinfo=EST)
    rows = json.loads((raw / 'eia_load.json').read_text())['response']['data']
    hours = []
    for r in rows:
        t = datetime.fromisoformat(r['period']).replace(tzinfo=timezone.utc).astimezone(EST)
        if start < t <= end:
            if r['respondent'] != 'ISNE' or r['type'] != 'D' or r['value-units'] != 'megawatthours':
                raise ValueError('Unexpected EIA series/unit')
            hours.append((t - timedelta(hours=1), float(r['value'])))
    hours.sort()
    if len(hours) != 19 * 24 or len({t for t, _ in hours}) != len(hours):
        raise ValueError('Expected complete 456 unique hourly event intervals')
    if any(hours[i + 1][0] - hours[i][0] != timedelta(hours=1) for i in range(len(hours) - 1)):
        raise ValueError('Non-contiguous EIA intervals')
    peak = int(np.argmax([v for _, v in hours]))
    candidates = [(i, sum(v for _, v in hours[i:i+6])) for i in range(max(0, peak-5), min(peak+1, len(hours)-5))]
    chosen = max(candidates, key=lambda pair: (pair[1], -pair[0]))[0]
    window = hours[chosen:chosen+6]
    ws = window[0][0]
    # NOAA LCD timestamps are local standard time; January Boston uses EST.
    # FM-15 regular hourly reports, SI Celsius; reject suspect/non-numeric reports.
    obs = []
    with (raw / 'noaa_lcd_2026.csv').open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            if row['REPORT_TYPE'] != 'FM-15' or not row['DATE'].startswith('2026-01-'):
                continue
            try:
                value = float(row['HourlyDryBulbTemperature'])
                t = datetime.fromisoformat(row['DATE']).replace(tzinfo=EST)
            except ValueError:
                continue
            if ws - timedelta(hours=2) <= t <= ws + timedelta(hours=8):
                obs.append((t, value))
    obs.sort()
    unique = dict(obs)
    obs = sorted(unique.items())
    x = np.array([(t-ws).total_seconds()/3600 for t, _ in obs])
    if len(obs) < 7 or x[0] > .125 or x[-1] < 5.875 or max(np.diff(x)) > 2:
        raise ValueError('Insufficient weather coverage; no extrapolation allowed')
    temperatures = np.interp((np.arange(24)+.5)/4, x, [v for _, v in obs])
    day = [(t, v) for t, v in hours if t.date() == ws.date()]
    if len(day) != 24:
        raise ValueError('Full peak day needed for normalization')
    day_mean = float(np.mean([v for _, v in day]))
    regional_mw = np.repeat([v for _, v in window], 4)
    metadata = {
        'event': 'New England prolonged cold, 2026-01-23 through 2026-02-10',
        'event_hours': len(hours), 'timezone': 'EST (UTC-05:00), all clocks interval START unless stated',
        'event_peak_interval_start': hours[peak][0].isoformat(),
        'event_peak_interval_end': (hours[peak][0]+timedelta(hours=1)).isoformat(),
        'eia_peak_hourly_average_mw': hours[peak][1], 'iso_recap_peak_mw': 20182,
        'peak_series_difference_mw': hours[peak][1]-20182,
        'peak_series_difference_note': 'Different published series; cause not established. EIA values retained without rescaling.',
        'window_start': ws.isoformat(), 'window_end': (ws+timedelta(hours=6)).isoformat(),
        'selection': 'Among all six-hour windows containing the event peak interval, maximize observed demand energy; ties earliest. Selected before local optimization.',
        'candidate_windows': [{'start': hours[i][0].isoformat(), 'energy_mwh': e} for i, e in candidates],
        'weather_context': 'Boston Logan station proxy; heating demand persists at these subfreezing observations. No minimum-temperature-only or HP-output-based selection.',
        'weather_station': 'Boston Logan / USW00014739', 'weather_raw_unit': 'Celsius (LCD v2 SI)',
        'weather_time_assumption': 'LCD local standard timestamps interpreted as EST in January. This station is a proxy, not a New England spatial mean.',
        'weather_processing': 'Linear interpolation of FM-15 hourly observations at 24 quarter-hour midpoints; interval weather approximation, not measured 15-minute weather. Retrospective perfect forecast.',
        'weather_observations': [{'time': t.isoformat(), 'temperature_c': v} for t, v in obs],
        'temperature_c': temperatures.tolist(), 'regional_window_mw': regional_mw.tolist(),
        'peak_day_mean_mw': day_mean,
        'raw_load_unit': 'Hourly energy MWh / 1 h = hourly average MW; EIA hour-ending UTC converted to EST interval starts',
        'load_processing': 'Repeat each hourly average four times. Preserves hourly energy; unknown within-hour peak cannot be recovered.',
        'sources': SOURCES,
        'iso_event_report': 'https://isonewswire.com/2026/03/05/winter-2025-2026-recap-grid-stays-reliable-during-prolonged-cold/',
        'noaa_documentation': 'https://www.ncei.noaa.gov/oa/local-climatological-data/v2/doc/lcdv2_DOCUMENTATION.pdf',
        'recs': {'vintage': 2020, 'month': 'January', 'region': 'New England', 'pdf_page': 4,
                 'households_million': 5.88, 'total_billion_kwh': 3.7, 'space_heating_billion_kwh': .8,
                 'hours_in_month': 744, 'nonheating_mean_kw_per_house': (3.7-.8)*1e9/(5.88*1e6*744)},
    }
    return WeatherForecast(tuple(float(v) for v in temperatures)), metadata

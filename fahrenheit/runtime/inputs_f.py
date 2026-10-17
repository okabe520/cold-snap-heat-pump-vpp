"""Frozen weather/background inputs, converted once to deg F (no re-interpolation).

H0      : data/frozen_inputs.json (48 x 15 min, Jan 25 12:00-24:00 EST)
H3..H9  : research/WEATHER_PHASE_SWEEP.csv (48 points per scenario)
Outdoor temperature T_F = 1.8 T_C + 32 exactly; background kW/house unchanged.
"""
from pathlib import Path
import csv, json, hashlib
import numpy as np
from units import c_to_f
from background_load import BackgroundLoad, data_grounded_background

ROOT = Path(__file__).resolve().parents[2]
SWEEP_CASES = ('H0', 'H3', 'H4', 'H5', 'H7', 'H8', 'H9')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _sweep_rows():
    with (ROOT / 'research/WEATHER_PHASE_SWEEP.csv').open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def h0_inputs():
    data = json.loads((ROOT / 'data/frozen_inputs.json').read_text(encoding='utf-8'))
    tout_c = np.array(data['temperature_c'], dtype=float)
    assert tout_c.shape == (48,)
    background = data_grounded_background(data['metadata'])
    return {'case': 'H0', 'tout_c': tout_c, 'tout_f': c_to_f(tout_c), 'background': background,
            'start': data['metadata']['window_start'],
            'timestamps': None, 'source': 'data/frozen_inputs.json', 'source_sha256': sha256(ROOT / 'data/frozen_inputs.json')}


def sweep_inputs(case):
    rows = sorted([r for r in _sweep_rows() if r['scenario'] == case], key=lambda r: int(r['step']))
    assert len(rows) == 48, case
    tout_c = np.array([float(r['Tout_C']) for r in rows])
    bg = np.array([float(r['background_kw_per_house']) for r in rows[:24]])
    return {'case': case, 'tout_c': tout_c, 'tout_f': c_to_f(tout_c),
            'background': BackgroundLoad(np.arange(25) * .25, bg),
            'start': rows[0]['absolute_timestamp_EST'],
            'timestamps': [r['absolute_timestamp_EST'] for r in rows],
            'cold_minimum_EST': rows[0]['cold_minimum_interval_EST'],
            'source': 'research/WEATHER_PHASE_SWEEP.csv', 'source_sha256': sha256(ROOT / 'research/WEATHER_PHASE_SWEEP.csv')}


def case_inputs(case):
    """H0 for the original reference; the sweep tape is used for H3..H9.

    The sweep CSV also contains an H0 tape; it must equal the frozen H0 input.
    """
    if case == 'H0':
        a = h0_inputs()
        b = sweep_inputs('H0')
        assert np.array_equal(a['tout_c'], b['tout_c']), 'H0 weather differs between sources'
        assert np.allclose(a['background'].power, b['background'].power, atol=1e-12, rtol=0), 'H0 background differs'
        a['timestamps'] = b['timestamps']
        return a
    return sweep_inputs(case)

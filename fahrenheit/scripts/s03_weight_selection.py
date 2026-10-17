"""Step D gate: programmatic alpha selection ONLY if the historical rule is reproducible.

The task requires reusing the historical alpha_sweep.py selection rule exactly:
representative candidates {.2,.4,.6,.8}; normalize Comfort RMS and portfolio
peak-reduction "by the historical rule"; equal-weight Euclidean distance to the
ideal point (min RMS, max reduction); smallest distance wins.

alpha_sweep.py is NOT in this repository (EXCLUDED_CATEGORIES.md lists "Alpha
sweep" as excluded from the archive), so the historical normalization cannot be
verified. Per the stop condition, no alpha is frozen. This script records the
evidence and, purely as a non-binding diagnostic, evaluates plausible
normalization variants on (a) the old settings - to see which variants
reproduce the historical alpha=0.4 - and (b) the new 70 F settings.
"""
import sys, csv, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'fahrenheit/results/C_alpha_sweep'
CANDIDATES = (0.2, 0.4, 0.6, 0.8)

found = sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob('*alpha_sweep*.py')
               if '.git' not in p.parts and 'fahrenheit' not in p.parts)   # archive only, not this port
excluded = 'Alpha sweep' in (ROOT / 'EXCLUDED_CATEGORIES.md').read_text(encoding='utf-8')

with (OUT / 'ALPHA_SWEEP.csv').open(encoding='utf-8') as f:
    rows = list(csv.DictReader(f))


def variant(rows, settings, reduction_key, scope):
    data = {float(r['alpha']): (float(r['comfort_rms_f']), float(r[reduction_key])) for r in rows if r['settings'] == settings}
    pool = data if scope == 'all_six' else {a: data[a] for a in CANDIDATES}
    rms_lo, rms_hi = min(v[0] for v in pool.values()), max(v[0] for v in pool.values())
    red_lo, red_hi = min(v[1] for v in pool.values()), max(v[1] for v in pool.values())
    dist = {}
    for a in CANDIDATES:
        rms, red = data[a]
        x = (rms - rms_lo) / (rms_hi - rms_lo); y = (red - red_lo) / (red_hi - red_lo)
        dist[a] = math.hypot(x - 0.0, y - 1.0)
    best = min(dist, key=dist.get)
    return {'normalization': f'min-max over {scope}', 'reduction_metric': reduction_key,
            'distances': {str(k): v for k, v in dist.items()}, 'would_select': best}


diagnostics = {}
for settings in ('old_settings_in_F', 'new_70F'):
    diagnostics[settings] = [variant(rows, settings, key, scope)
                             for key in ('portfolio_peak_reduction_percent', 'heating_peak_reduction_percent')
                             for scope in ('four_candidates', 'all_six')]
reproduce = [d for d in diagnostics['old_settings_in_F'] if d['would_select'] == 0.4]
status = {
    'step': 'D programmatic weight selection',
    'status': 'STOPPED - historical selection rule not reproducible from this repository',
    'historical_alpha_sweep_py_found': found,
    'archive_lists_alpha_sweep_as_excluded': excluded,
    'missing_information': 'The exact normalization of Comfort RMS and peak reduction (scope of min/max or other scaling), '
                           'and which peak-reduction metric (portfolio incl. background vs heating-only) was used.',
    'alpha_frozen': None,
    'formal_experiments_run': False,
    'diagnostic_only_not_a_selection': diagnostics,
    'variants_reproducing_historical_alpha_0_4_on_old_settings': [(d['normalization'], d['reduction_metric']) for d in reproduce],
    'to_continue': 'Provide alpha_sweep.py (or its normalization rule), or explicitly approve one variant; '
                   'then run s04_formal_experiments.py with the frozen alpha.',
}
(OUT / 'WEIGHT_SELECTION_STATUS.json').write_text(json.dumps(status, indent=2), encoding='utf-8')
print(json.dumps(status, indent=2))

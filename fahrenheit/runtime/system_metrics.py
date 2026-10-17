"""Peak and energy reductions are distinct; negative reductions are valid."""
import numpy as np


def pair_metrics(baseline, smart, durations):
    bp, sp = float(max(baseline)), float(max(smart))
    be, se = float(baseline @ durations), float(smart @ durations)
    return {'baseline_peak_kw_per_house': bp, 'smart_peak_kw_per_house': sp,
            'peak_reduction_kw_per_house': bp-sp,
            'peak_reduction_percent': 100*(bp-sp)/bp if bp else None,
            'baseline_energy_kwh_per_house': be, 'smart_energy_kwh_per_house': se,
            'energy_change_kwh_per_house': se-be,
            'energy_change_percent': 100*(se-be)/be if be else None,
            'baseline_peak_interval_index': int(np.argmax(baseline)),
            'smart_peak_interval_index': int(np.argmax(smart))}


def system_metrics(result, local_results=()):
    durations = np.diff(result.time_edges_hours)
    return {'heat_pump': pair_metrics(result.hp_baseline, result.hp_smart, durations),
            'system': pair_metrics(result.system_baseline, result.system_smart, durations),
            'background_energy_kwh_per_house': float(result.background @ durations),
            'comfort_violations': sum(int(r.metrics[mode]['comfort_violated']) for r in local_results for mode in ('baseline', 'optimized')),
            'comfort_count_note': 'Counts baseline/smart archetype trajectories with any violation (25 boundaries each).',
            'scope': 'Hypothetical residential portfolio per-house equivalent. Not a reconstruction of whole ISO-NE demand.'}

"""Post-aggregation background provider. Never imported by frozen control code."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class BackgroundLoad:
    time_edges_hours: np.ndarray
    power: np.ndarray
    unit: str = 'kW/household'
    scale: str = 'population_average_household'

    def __post_init__(self):
        t, p = np.array(self.time_edges_hours, dtype=float, copy=True), np.array(self.power, dtype=float, copy=True)
        if t.ndim != 1 or p.ndim != 1 or len(t) != len(p)+1 or not np.isfinite(t).all() or not np.isfinite(p).all() or np.any(np.diff(t) <= 0) or np.any(p < 0):
            raise ValueError('Invalid background time grid/power')
        t.setflags(write=False); p.setflags(write=False)
        object.__setattr__(self, 'time_edges_hours', t)
        object.__setattr__(self, 'power', p)


def data_grounded_background(metadata):
    # Regional data supplies dimensionless shape only. Magnitude is residential
    # non-space-heating January RECS, not the 20-GW regional system magnitude.
    normalized = np.array(metadata['regional_window_mw']) / metadata['peak_day_mean_mw']
    return BackgroundLoad(np.arange(25)*.25, normalized*metadata['recs']['nonheating_mean_kw_per_house'])

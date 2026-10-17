"""Pure observer: inputs are already completed HP aggregate and background."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class SystemResult:
    time_edges_hours: np.ndarray
    background: np.ndarray
    hp_baseline: np.ndarray
    hp_smart: np.ndarray
    system_baseline: np.ndarray
    system_smart: np.ndarray
    unit: str = 'kW/household'
    scale: str = 'population_average_household'


def evaluate_system(aggregate, background):
    if background.unit != 'kW/household' or background.scale != 'population_average_household':
        raise ValueError('Background and weighted HP aggregate must have the same household scale and kW unit')
    if not np.array_equal(aggregate.time_edges_hours, background.time_edges_hours):
        raise ValueError('Time grids differ')
    b, s = np.array(aggregate.baseline_power_kw, copy=True), np.array(aggregate.smart_power_kw, copy=True)
    if b.shape != background.power.shape or s.shape != b.shape or not np.isfinite(b).all() or not np.isfinite(s).all() or np.any(b < 0) or np.any(s < 0):
        raise ValueError('Invalid HP trajectories')
    arrays = [np.array(aggregate.time_edges_hours, copy=True), background.power.copy(), b, s,
              background.power+b, background.power+s]
    for array in arrays:
        array.setflags(write=False)
    return SystemResult(*arrays)

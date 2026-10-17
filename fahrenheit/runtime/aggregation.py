"""Statistics only. No model, optimizer, state, or controller is available here."""
from dataclasses import dataclass
import math
import numpy as np


def _readonly(values):
    array = np.array(values, dtype=float, copy=True)
    array.setflags(write=False)
    return array


@dataclass(frozen=True)
class PowerRecord:
    archetype_id: str
    population_weight: float
    adoption_rate: float
    time_edges_hours: np.ndarray
    baseline_power_kw: np.ndarray
    smart_power_kw: np.ndarray

    def __post_init__(self):
        for name in ('time_edges_hours', 'baseline_power_kw', 'smart_power_kw'):
            object.__setattr__(self, name, _readonly(getattr(self, name)))
        if not math.isfinite(self.population_weight) or self.population_weight < 0:
            raise ValueError('Invalid population weight')
        if not math.isfinite(self.adoption_rate) or not 0 <= self.adoption_rate <= 1:
            raise ValueError('Adoption must be in [0,1]')
        if self.baseline_power_kw.ndim != 1 or self.baseline_power_kw.size == 0:
            raise ValueError('Power must be a nonempty one-dimensional trajectory')
        if self.smart_power_kw.shape != self.baseline_power_kw.shape:
            raise ValueError('Baseline and smart trajectories must align')
        if self.time_edges_hours.shape != (len(self.baseline_power_kw) + 1,):
            raise ValueError('Time edges must contain N+1 boundaries')
        if not np.all(np.isfinite(self.time_edges_hours)) or not np.all(np.diff(self.time_edges_hours) > 0):
            raise ValueError('Time edges must be finite and strictly increasing')
        for array in (self.baseline_power_kw, self.smart_power_kw):
            if not np.all(np.isfinite(array)) or np.any(array < 0):
                raise ValueError('Power must be finite and nonnegative')


@dataclass(frozen=True)
class AggregateResult:
    time_edges_hours: np.ndarray
    baseline_power_kw: np.ndarray
    smart_power_kw: np.ndarray  # weighted effective power (including adoption)
    effective_power_kw: dict
    weighted_adoption_rate: float
    number_of_archetypes: int


def effective_power(record):
    return (1 - record.adoption_rate) * record.baseline_power_kw + record.adoption_rate * record.smart_power_kw


def aggregate_power(records):
    records = tuple(records)
    if not records:
        raise ValueError('At least one completed power record is required')
    if len({r.archetype_id for r in records}) != len(records):
        raise ValueError('Duplicate archetype IDs')
    if not math.isclose(sum(r.population_weight for r in records), 1.0, rel_tol=0, abs_tol=1e-12):
        raise ValueError('Population weights must sum to 1')
    grid = records[0].time_edges_hours
    if any(not np.array_equal(r.time_edges_hours, grid) for r in records):
        raise ValueError('All trajectories must share identical coincident time edges')
    baseline = np.zeros(len(grid) - 1)
    smart = np.zeros(len(grid) - 1)
    effective = {}
    for record in records:
        local_effective = _readonly(effective_power(record))
        effective[record.archetype_id] = local_effective
        baseline += record.population_weight * record.baseline_power_kw
        smart += record.population_weight * local_effective
    return AggregateResult(_readonly(grid), _readonly(baseline), _readonly(smart), effective,
                           sum(r.population_weight * r.adoption_rate for r in records), len(records))

"""Additive population configuration. All archetype values are PLACEHOLDERS."""
from dataclasses import dataclass, field, replace
from typing import Callable
import math
from config import ExperimentConfig, DummyParameters
from controls import TrackingControlSpace
from house_model import DummyHouseModel


@dataclass(frozen=True)
class HouseArchetype:
    archetype_id: str
    name: str
    short_label: str
    parameters: DummyParameters
    population_weight: float = 0.25
    smart_control_adoption_rate: float = 1.0
    config: ExperimentConfig = field(default_factory=ExperimentConfig)
    model_factory: Callable = DummyHouseModel
    control_factory: Callable = TrackingControlSpace
    metadata: str = 'PLACEHOLDER: not a fitted regional housing stock archetype'


def default_archetypes():
    """Central parameter differences; each factory creates a fresh local model."""
    standard = DummyParameters()
    return (
        HouseArchetype('A', 'Poorly insulated house + standard heat pump', 'A: Poor insulation',
                       replace(standard, heat_loss_kw_per_k=0.32, thermal_capacitance_kwh_per_k=3.0)),
        HouseArchetype('B', 'Typical house + standard heat pump', 'B: Typical', standard),
        HouseArchetype('C', 'Well insulated house + standard heat pump', 'C: Well insulated',
                       replace(standard, heat_loss_kw_per_k=0.13, thermal_capacitance_kwh_per_k=5.0)),
        HouseArchetype('D', 'Typical house + higher-performance heat pump', 'D: Higher COP',
                       replace(standard, cop_at_minus8=3.0, cop_slope_per_c=0.04, cop_min=1.8, cop_max=4.0)),
    )


def validate_archetypes(archetypes):
    if not archetypes:
        raise ValueError('At least one archetype is required')
    ids = [a.archetype_id for a in archetypes]
    if len(set(ids)) != len(ids):
        raise ValueError('Archetype IDs must be unique')
    for a in archetypes:
        if not math.isfinite(a.population_weight) or a.population_weight < 0:
            raise ValueError('Population weights must be finite and nonnegative')
        if not math.isfinite(a.smart_control_adoption_rate) or not 0 <= a.smart_control_adoption_rate <= 1:
            raise ValueError('Adoption rates must be finite and in [0, 1]')
    if not math.isclose(sum(a.population_weight for a in archetypes), 1.0, rel_tol=0, abs_tol=1e-12):
        raise ValueError('Population weights must sum to 1; no implicit normalization')
    times = {(a.config.steps, a.config.dt_hours) for a in archetypes}
    if len(times) != 1:
        raise ValueError('Coincident aggregation requires a common aligned time grid')

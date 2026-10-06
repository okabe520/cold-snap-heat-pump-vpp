"""Opaque-state house interface and a deliberately simple placeholder model."""
from dataclasses import dataclass
from typing import Any, Protocol
import math
from config import DummyParameters
from controls import TrackingAction


@dataclass(frozen=True)
class OutdoorConditions:
    temperature_c: float


@dataclass(frozen=True)
class StepResult:
    next_state: Any
    indoor_temperature: float  # end of interval, deg C
    heat_pump_power: float  # interval-average electrical kW


class HouseModel(Protocol):
    """Each rollout gets a fresh state; step must not retain hidden rollout state.

    step receives interval-average weather and a held control action. Models with
    internal substeps must return interval-average electrical power, not thermal
    power or an instantaneous sample. Additional latent states remain opaque.
    """
    def initial_state(self) -> Any: ...
    def indoor_temperature(self, state: Any) -> float: ...
    def step(self, state: Any, control_action: Any,
             outdoor_conditions: OutdoorConditions) -> StepResult: ...


@dataclass(frozen=True)
class DummyState:
    temperature_c: float


class DummyHouseModel:
    def __init__(self, config, parameters=None):
        self.config = config
        self.parameters = parameters or DummyParameters()
        p = self.parameters
        if min(p.thermal_capacitance_kwh_per_k, p.heat_loss_kw_per_k,
               p.max_electric_power_kw, p.cop_min) <= 0:
            raise ValueError("Positive physical placeholder parameters required")

    def initial_state(self):
        return DummyState(self.config.initial_temperature_c)

    def indoor_temperature(self, state):
        return state.temperature_c

    def step(self, state, control_action: TrackingAction, outdoor_conditions):
        p = self.parameters
        tin = state.temperature_c
        tout = outdoor_conditions.temperature_c
        ref = control_action.reference_temperature_c
        cop = min(p.cop_max, max(p.cop_min, p.cop_at_minus8 + p.cop_slope_per_c * (tout + 8)))
        # Placeholder feed-forward heat-loss estimate + proportional feedback.
        thermal_request = p.heat_loss_kw_per_k * (ref - tout) + p.controller_gain_kw_thermal_per_k * (ref - tin)
        electric_power = min(p.max_electric_power_kw, max(0.0, thermal_request / cop))
        thermal_power = cop * electric_power
        # Exact first-order update for constant heat/weather over one interval:
        # C dT/dt = Q - U(T - Tout). No unstable Euler integration.
        decay = math.exp(-p.heat_loss_kw_per_k * self.config.dt_hours / p.thermal_capacitance_kwh_per_k)
        equilibrium = tout + thermal_power / p.heat_loss_kw_per_k
        next_temp = equilibrium + (tin - equilibrium) * decay
        next_state = DummyState(next_temp)
        return StepResult(next_state, next_temp, electric_power)

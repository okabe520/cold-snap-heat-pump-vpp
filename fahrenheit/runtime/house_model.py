"""Fahrenheit-native port of the frozen placeholder Dummy house model.

Same structure as runtime/house_model.py (midterm-final):
  COP      = clip(cop_anchor + slope * (Tout - anchor), cop_min, cop_max)
  Q_req    = U (Tref - Tout) + K (Tref - Tin)                [kW thermal]
  P_el     = clip(Q_req / COP, 0, P_max)                    [kW electric]
  C dT/dt  = COP*P_el - U (T - Tout)  (exact first-order update over dt)
With U, K, C in kW/F, kW/F, kWh/F and slope in 1/F this is algebraically
identical to the Celsius model. No coefficient is refitted.
"""
from dataclasses import dataclass
from typing import Any
import math
from controls import TrackingAction


@dataclass(frozen=True)
class OutdoorConditions:
    temperature_f: float


@dataclass(frozen=True)
class StepResult:
    next_state: Any
    indoor_temperature: float  # end of interval, deg F
    heat_pump_power: float  # interval-average electrical kW


@dataclass(frozen=True)
class DummyState:
    temperature_f: float


class DummyHouseModel:
    def __init__(self, config, parameters):
        self.config = config
        self.parameters = parameters
        p = self.parameters
        if min(p.thermal_capacitance_kwh_per_f, p.heat_loss_kw_per_f,
               p.max_electric_power_kw, p.cop_min) <= 0:
            raise ValueError("Positive physical placeholder parameters required")

    def initial_state(self):
        return DummyState(self.config.initial_temperature_f)

    def indoor_temperature(self, state):
        return state.temperature_f

    def step(self, state, control_action: TrackingAction, outdoor_conditions):
        p = self.parameters
        tin = state.temperature_f
        tout = outdoor_conditions.temperature_f
        ref = control_action.reference_temperature_f
        cop = min(p.cop_max, max(p.cop_min, p.cop_at_anchor + p.cop_slope_per_f * (tout - p.cop_anchor_f)))
        thermal_request = p.heat_loss_kw_per_f * (ref - tout) + p.controller_gain_kw_thermal_per_f * (ref - tin)
        electric_power = min(p.max_electric_power_kw, max(0.0, thermal_request / cop))
        thermal_power = cop * electric_power
        decay = math.exp(-p.heat_loss_kw_per_f * self.config.dt_hours / p.thermal_capacitance_kwh_per_f)
        equilibrium = tout + thermal_power / p.heat_loss_kw_per_f
        next_temp = equilibrium + (tin - equilibrium) * decay
        return StepResult(DummyState(next_temp), next_temp, electric_power)

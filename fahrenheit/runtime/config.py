"""Fahrenheit-native experiment settings. ALL physical values remain PLACEHOLDERS.

The Dummy parameters are NOT refitted: every value is derived from the frozen
Celsius archive (runtime/config.py and runtime/population_models.py at tag
midterm-final) through runtime-independent exact unit conversion.
"""
from dataclasses import dataclass, replace
import numpy as np
from units import c_to_f, per_k_to_per_f


@dataclass(frozen=True)
class ExperimentConfig:
    dt_hours: float = 0.25
    steps: int = 24
    comfort_min_f: float = 68.0
    comfort_max_f: float = 72.0
    preferred_f: float = 70.0            # comfort reference in the objective
    comfort_scale_f: float = 2.0         # comfort normalization (deviation scale)
    baseline_reference_f: float = 70.0   # Fixed setpoint and MPC initial guess
    initial_temperature_f: float = 70.0
    control_min_f: float = 66.0
    control_max_f: float = 74.0
    cooling_setpoint_f: float = c_to_f(26.0)   # 78.8 F; ignored by Dummy physics
    ramp_limit_per_step: float | None = None
    terminal_min_f: float | None = None
    feasibility_tolerance: float = 1e-6
    solver_ftol: float = 1e-9
    solver_maxiter: int = 600

    def __post_init__(self):
        if self.steps <= 0 or self.dt_hours <= 0:
            raise ValueError("Positive horizon and timestep required")
        if not self.comfort_min_f <= self.initial_temperature_f <= self.comfort_max_f:
            raise ValueError("Initial temperature outside comfort envelope")
        if not self.comfort_min_f <= self.preferred_f <= self.comfort_max_f:
            raise ValueError("Preferred temperature outside comfort envelope")
        if not self.control_min_f <= self.baseline_reference_f <= self.control_max_f:
            raise ValueError("Baseline reference outside control bounds")
        if self.comfort_scale_f <= 0:
            raise ValueError("Comfort scale must be positive")
        if self.cooling_setpoint_f <= self.control_max_f:
            raise ValueError("Cooling setpoint must exceed every heating candidate")
        if self.ramp_limit_per_step is not None and self.ramp_limit_per_step <= 0:
            raise ValueError("Ramp limit must be positive or None")
        if self.terminal_min_f is not None and not self.comfort_min_f <= self.terminal_min_f <= self.comfort_max_f:
            raise ValueError("Terminal minimum outside comfort envelope")


def celsius_equivalent_settings():
    """The frozen Celsius midterm settings expressed exactly in F (equivalence runs only)."""
    return ExperimentConfig(comfort_min_f=c_to_f(20.0), comfort_max_f=c_to_f(22.0),
                            preferred_f=c_to_f(21.0), comfort_scale_f=1.8,
                            baseline_reference_f=c_to_f(21.0), initial_temperature_f=c_to_f(21.0),
                            control_min_f=c_to_f(19.0), control_max_f=c_to_f(23.0))


# Frozen Celsius Dummy parameters, copied verbatim from the midterm-final archive.
@dataclass(frozen=True)
class DummyParametersC:
    thermal_capacitance_kwh_per_k: float = 4.0
    heat_loss_kw_per_k: float = 0.22
    controller_gain_kw_thermal_per_k: float = 3.0
    max_electric_power_kw: float = 8.0
    cop_at_minus8: float = 2.5
    cop_slope_per_c: float = 0.07
    cop_min: float = 1.4
    cop_max: float = 3.5


CELSIUS_ARCHETYPE_OVERRIDES = {
    'A': dict(heat_loss_kw_per_k=0.32, thermal_capacitance_kwh_per_k=3.0),
    'B': dict(),
    'C': dict(heat_loss_kw_per_k=0.13, thermal_capacitance_kwh_per_k=5.0),
    'D': dict(cop_at_minus8=3.0, cop_slope_per_c=0.04, cop_min=1.8, cop_max=4.0),
}

COP_ANCHOR_C = -8.0
COP_ANCHOR_F = c_to_f(COP_ANCHOR_C)   # 17.6 F


@dataclass(frozen=True)
class DummyParameters:
    """Fahrenheit-native placeholder parameters (per-degF where temperature-dependent)."""
    thermal_capacitance_kwh_per_f: float
    heat_loss_kw_per_f: float
    controller_gain_kw_thermal_per_f: float
    max_electric_power_kw: float
    cop_at_anchor: float              # COP at outdoor COP_ANCHOR_F (= -8 C)
    cop_slope_per_f: float
    cop_min: float
    cop_max: float
    cop_anchor_f: float = COP_ANCHOR_F

    @classmethod
    def from_celsius(cls, p: DummyParametersC):
        return cls(thermal_capacitance_kwh_per_f=per_k_to_per_f(p.thermal_capacitance_kwh_per_k),
                   heat_loss_kw_per_f=per_k_to_per_f(p.heat_loss_kw_per_k),
                   controller_gain_kw_thermal_per_f=per_k_to_per_f(p.controller_gain_kw_thermal_per_k),
                   max_electric_power_kw=p.max_electric_power_kw,
                   cop_at_anchor=p.cop_at_minus8,
                   cop_slope_per_f=per_k_to_per_f(p.cop_slope_per_c),
                   cop_min=p.cop_min, cop_max=p.cop_max)


def celsius_archetype_parameters():
    base = DummyParametersC()
    return {k: replace(base, **v) for k, v in CELSIUS_ARCHETYPE_OVERRIDES.items()}


def fahrenheit_archetype_parameters():
    return {k: DummyParameters.from_celsius(p) for k, p in celsius_archetype_parameters().items()}

"""Central experiment settings. ALL physical/controller values are PLACEHOLDERS."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class ExperimentConfig:
    dt_hours: float = 0.25
    steps: int = 24
    comfort_min_c: float = 20.0
    comfort_max_c: float = 22.0
    baseline_reference_c: float = 21.0
    initial_temperature_c: float = 21.0
    control_min_c: float = 19.0
    control_max_c: float = 23.0
    # None disables ramp constraints; otherwise applies also from baseline to u[0].
    ramp_limit_per_step: float | None = None
    # Optional end-condition sensitivity; default matches the requested envelope only.
    terminal_min_c: float | None = None
    feasibility_tolerance: float = 1e-6
    solver_ftol: float = 1e-9
    solver_maxiter: int = 600
    weather_anchor_hours: tuple = (0.0, 1.5, 3.0, 4.5, 6.0)
    weather_anchor_c: tuple = (-8.0, -10.0, -12.0, -15.0, -13.0)

    def __post_init__(self):
        if self.steps <= 0 or self.dt_hours <= 0:
            raise ValueError("Positive horizon and timestep required")
        if not self.comfort_min_c <= self.initial_temperature_c <= self.comfort_max_c:
            raise ValueError("Initial temperature outside comfort envelope")
        if self.ramp_limit_per_step is not None and self.ramp_limit_per_step <= 0:
            raise ValueError("Ramp limit must be positive or None")
        if self.terminal_min_c is not None and not self.comfort_min_c <= self.terminal_min_c <= self.comfort_max_c:
            raise ValueError("Terminal minimum outside comfort envelope")


@dataclass(frozen=True)
class DummyParameters:
    """PLACEHOLDER PARAMETERS: not calibrated to any real New England home."""
    thermal_capacitance_kwh_per_k: float = 4.0
    heat_loss_kw_per_k: float = 0.22
    controller_gain_kw_thermal_per_k: float = 3.0
    max_electric_power_kw: float = 8.0
    cop_at_minus8: float = 2.5
    cop_slope_per_c: float = 0.07
    cop_min: float = 1.4
    cop_max: float = 3.5


def make_weather(config):
    """Synthetic interval-average weather; midpoint samples, no weather API."""
    from house_model import OutdoorConditions
    midpoints = (np.arange(config.steps) + 0.5) * config.dt_hours
    values = np.interp(midpoints, config.weather_anchor_hours, config.weather_anchor_c)
    return tuple(OutdoorConditions(float(t)) for t in values)

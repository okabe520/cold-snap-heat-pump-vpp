"""The sole path from optimizer controls to model-generated temperatures/power."""
from dataclasses import dataclass
import numpy as np
from house_model import HouseModel
from controls import ControlSpace


@dataclass(frozen=True)
class SimulationResult:
    controls: np.ndarray  # N x action dimension
    indoor_temperature: np.ndarray  # N+1 boundaries, includes t=0
    heat_pump_power: np.ndarray  # N interval averages


def run_simulation(control_trajectory, weather, house_model: HouseModel,
                   control_space: ControlSpace):
    vectors = np.asarray(control_trajectory, dtype=float)
    expected = (len(weather), len(control_space.lower))
    if vectors.shape != expected or not np.all(np.isfinite(vectors)):
        raise ValueError(f"Expected finite control array {expected}")
    state = house_model.initial_state()
    temps = [house_model.indoor_temperature(state)]
    powers = []
    for vector, conditions in zip(vectors, weather):
        result = house_model.step(state, control_space.decode(vector), conditions)
        state = result.next_state  # never inspect opaque internals
        temps.append(result.indoor_temperature)
        powers.append(result.heat_pump_power)
    if not np.all(np.isfinite(temps)) or not np.all(np.isfinite(powers)) or min(powers) < 0:
        raise ValueError("Model returned invalid temperature or electrical power")
    return SimulationResult(vectors.copy(), np.array(temps), np.array(powers))

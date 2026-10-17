"""Fixed / Simple rules (deg F); no model-specific equations or forecasts."""
import math
from dynamic_contract import ControlAction,ContractError


class FixedController:
    def __init__(self,heating_setpoint,hvac_available=True,cooling_setpoint=78.8):
        self.action=ControlAction(heating_setpoint,hvac_available,cooling_setpoint)
    def act(self,observation,current_weather):return self.action


class SimpleController(FixedController):
    """Constant setback below the preferred temperature (same rule as the Celsius archive)."""
    def __init__(self,setback_f,preferred_f,max_setback_f,hvac_available=True,cooling_setpoint=78.8):
        if not math.isfinite(setback_f) or not 0<=setback_f<=max_setback_f:raise ContractError(f'Simple setback in [0,{max_setback_f}] F required')
        super().__init__(preferred_f-setback_f,hvac_available,cooling_setpoint)

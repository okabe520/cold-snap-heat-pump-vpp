"""Current Fixed / Simple rules; no model-specific equations or forecasts."""
import math
from dynamic_contract import ControlAction,ContractError


class FixedController:
    def __init__(self,heating_setpoint=21.,hvac_available=True,cooling_setpoint=26.):
        self.action=ControlAction(heating_setpoint,hvac_available,cooling_setpoint)
    def act(self,observation,current_weather):return self.action


class SimpleController(FixedController):
    def __init__(self,setback_c=.485,hvac_available=True,cooling_setpoint=26.):
        if not math.isfinite(setback_c) or not 0<=setback_c<=1:raise ContractError('Simple setback in [0,1] C required')
        # Exactly the sealed Simple rule, not a new controller formulation.
        super().__init__(21.-setback_c,hvac_available,cooling_setpoint)

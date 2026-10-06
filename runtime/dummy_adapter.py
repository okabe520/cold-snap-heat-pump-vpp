"""ONLY bridge aware of legacy Dummy API. No physical equation is copied."""
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace
from dynamic_contract import ModelCapabilities,Observation,ModelOutput,WeatherFeatures,WeatherForecast,UnsupportedCapability,ContractError
from house_model import DummyHouseModel,OutdoorConditions
from controls import TrackingAction


class DummyHouseModelAdapter:
    def __init__(self,config,parameters=None,model=None):
        self.legacy_model=model if model is not None else DummyHouseModel(config,parameters)
        self.capabilities=ModelCapabilities(state_dimension=1,timestep_hours=config.dt_hours,supports_native_rollout=True)

    def clone_state(self,state):return deepcopy(state)
    def observe(self,state):return Observation(self.legacy_model.indoor_temperature(state))
    def step(self,state,action,weather):
        weather.validate(self.capabilities)
        if not action.hvac_available:raise UnsupportedCapability('Dummy has no availability OFF physics; current availability is fixed ON')
        old=self.legacy_model.step(state,TrackingAction(action.heating_setpoint),OutdoorConditions(weather.get('outdoor_temperature')))
        # No compressor/fan/backup decomposition can be inferred from this toy.
        return ModelOutput(old.next_state,old.indoor_temperature,old.heat_pump_power,{})

    def native_rollout(self,initial_state,vectors,forecast,control_config,initial_observation_bounds=()):
        # Fast adapter boundary around the FROZEN simulation engine. The core
        # has validated controls/features/units; physics remains in old model.
        from simulation import run_simulation
        from dynamic_rollout import DynamicTrajectory
        adapter=self
        class Snapshot:
            def initial_state(self):return adapter.clone_state(initial_state)
            def indoor_temperature(self,state):
                value=adapter.legacy_model.indoor_temperature(state)
                for bound in initial_observation_bounds:
                    if abs(value-bound)<=1e-10:return bound
                return value
            def step(self,state,action,weather):return adapter.legacy_model.step(state,action,weather)
        names=control_config.optimized_fields
        index=names.index('heating_setpoint') if 'heating_setpoint' in names else None
        fixed=control_config.fields['heating_setpoint'].value
        space=SimpleNamespace(lower=control_config.lower,
            decode=lambda v:TrackingAction(float(v[index]) if index is not None else float(fixed)))
        weather=tuple(OutdoorConditions(w.get('outdoor_temperature')) for w in forecast.intervals)
        old=run_simulation(vectors,weather,Snapshot(),space)
        return DynamicTrajectory(old.controls,(),old.indoor_temperature,old.heat_pump_power,tuple({} for _ in weather))


class DummyInitialStateProvider:
    def provide(self,model):
        if not isinstance(model,DummyHouseModelAdapter):raise ContractError('Dummy initializer is only for its adapter')
        return model.clone_state(model.legacy_model.initial_state())


def temperature_weather(values,timestep_hours=.25):
    return WeatherForecast(tuple(WeatherFeatures(('outdoor_temperature',),(float(v),),('degC',)) for v in values),timestep_hours)

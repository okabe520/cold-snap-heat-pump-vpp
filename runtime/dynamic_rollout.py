"""Opaque-state rollout; interval controls/power, boundary temperatures."""
from dataclasses import dataclass
import math
import numpy as np
from dynamic_contract import ContractError,UnsupportedCapability


@dataclass(frozen=True)
class DynamicTrajectory:
    controls: np.ndarray
    states: tuple
    indoor_temperature: np.ndarray
    heating_electric_power: np.ndarray
    diagnostics: tuple


def validate_context(model,control_config,forecast):
    cap=model.capabilities
    if not cap.supports_state_clone:raise UnsupportedCapability('Independent candidate state cloning is required for MPC')
    if cap.temperature_semantics!='end_boundary':raise UnsupportedCapability('Current boundary comfort constraints require end_boundary temperature; adapt average outputs first')
    control_config.validate(cap);forecast.validate(cap)


def rollout(model,initial_state,control_trajectory,forecast,control_config,initial_observation_bounds=(),record_states=True):
    validate_context(model,control_config,forecast)
    vectors=np.asarray(control_trajectory,dtype=float)
    if vectors.shape!=(len(forecast.intervals),len(control_config.optimized_fields)):raise ContractError('Control trajectory shape does not match forecast/configuration')
    if not np.isfinite(vectors).all() or np.any(vectors<control_config.lower) or np.any(vectors>control_config.upper):raise ContractError('Control trajectory values/bounds invalid')
    if model.capabilities.supports_native_rollout and not record_states:
        native=getattr(model,'native_rollout',None)
        if not callable(native):raise UnsupportedCapability('Native rollout capability declared without implementation')
        output=native(initial_state,vectors,forecast,control_config,initial_observation_bounds)
        if output.indoor_temperature.shape!=(len(forecast.intervals)+1,) or output.heating_electric_power.shape!=(len(forecast.intervals),):raise ContractError('Native rollout output shape mismatch')
        if not np.isfinite(output.indoor_temperature).all() or not np.isfinite(output.heating_electric_power).all() or np.any(output.heating_electric_power<0):raise ContractError('Invalid native rollout output')
        return output
    state=model.clone_state(initial_state)
    initial=model.observe(state).indoor_temperature
    if not math.isfinite(initial):raise ContractError('Nonfinite initial observation')
    # Retain frozen MPC's observation-only machine-scale boundary correction.
    # This never modifies opaque state or any physical step output.
    for bound in initial_observation_bounds:
        if abs(initial-bound)<=1e-10:initial=bound;break
    temperatures=[initial];power=[];states=[model.clone_state(state)] if record_states else [];diagnostics=[]
    for vector,weather in zip(vectors,forecast.intervals):
        output=model.step(state,control_config._decode_validated(vector),weather)
        state=output.next_state
        temperatures.append(output.indoor_temperature);power.append(output.heating_electric_power)
        if record_states:states.append(model.clone_state(state))
        diagnostics.append(dict(output.diagnostics))
    return DynamicTrajectory(vectors.copy(),tuple(states),np.array(temperatures),np.array(power),tuple(diagnostics))


def batch_rollout(model,initial_state,candidates,forecast,control_config):
    if model.capabilities.supports_batch_rollout:
        return model.batch_rollout(model.clone_state(initial_state),candidates,forecast,control_config)
    # Functional fallback; no new optimizer or parallel state sharing.
    return tuple(rollout(model,initial_state,u,forecast,control_config) for u in candidates)

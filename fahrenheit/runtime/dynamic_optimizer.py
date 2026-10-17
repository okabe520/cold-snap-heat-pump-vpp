"""Frozen SLSQP formulation (Fahrenheit-native port) with standard rollout/output names only.

Only interface boundaries differ from optimizer.py and comfort_objective.py.
No physical coefficients, weather column indices, or state elements are read.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import minimize
from objective_math import comfort_cost,objective_value
from dynamic_rollout import rollout,validate_context
from dynamic_contract import ContractError


@dataclass(frozen=True)
class ObjectiveConfiguration:
    power_field: str='heating_electric_power'
    alpha: float|None=.4
    p_ref_kw: float=1.
    def __post_init__(self):
        if self.power_field!='heating_electric_power':raise ContractError('Objective requires total heating_electric_power')
        if self.alpha is not None and (not np.isfinite(self.alpha) or not 0<=self.alpha<=1):raise ContractError('Invalid alpha')
        if not np.isfinite(self.p_ref_kw) or self.p_ref_kw<=0:raise ContractError('Positive fixed reference power required')


@dataclass(frozen=True)
class DynamicSolution:
    simulation: object
    peak_bound_kw: float
    solver_message: str
    iterations: int
    model_rollouts: int
    min_constraint_slack: float
    j_peak: float
    j_comfort: float
    objective: float
    success: bool=True
    x: object=None


def optimize_trajectory(config,forecast,model,initial_state,control_config,objective_config,rolling=False,initial_guess=None):
    validate_context(model,control_config,forecast)
    if forecast.timestep_hours!=config.dt_hours:raise ContractError('Optimization/model timestep mismatch')
    n=len(forecast.intervals);dim=len(control_config.optimized_fields)
    if dim==0:raise ContractError('Optimization requires at least one optimized continuous field')
    alpha=objective_config.alpha;p_ref=objective_config.p_ref_kw
    pure_peak=alpha is None or alpha==1
    has_epigraph=pure_peak or alpha>0
    boundaries=(config.comfort_min_f,config.comfort_max_f) if rolling else ()
    def simulate(u,record_states=False):return rollout(model,initial_state,u,forecast,control_config,boundaries,record_states)
    baseline=np.tile(control_config.baseline_vector,(n,1)) if initial_guess is None else np.asarray(initial_guess,dtype=float).reshape(n,dim)
    initial=simulate(baseline)
    x0=np.r_[baseline.ravel(),max(initial.heating_electric_power)] if has_epigraph else initial.controls.ravel()
    bounds=list(zip(np.tile(control_config.lower,n),np.tile(control_config.upper,n)))
    if has_epigraph:bounds.append((0.,None))
    cached=None;simulation=None;count=0
    def evaluate(x):
        nonlocal cached,simulation,count
        controls=x[:-1] if has_epigraph else x
        if cached is None or not np.array_equal(controls,cached):
            simulation=simulate(controls.reshape(n,dim));cached=controls.copy();count+=1
        return simulation
    def objective(x):
        if pure_peak:return float(x[-1])
        sim=evaluate(x)
        if not has_epigraph:return comfort_cost(sim.indoor_temperature[1:],config.preferred_f,config.comfort_scale_f)
        return objective_value(alpha,float(x[-1]),p_ref,sim.indoor_temperature[1:],config.preferred_f,config.comfort_scale_f)
    def constraints(x):
        sim=evaluate(x)
        parts=[sim.indoor_temperature-config.comfort_min_f,config.comfort_max_f-sim.indoor_temperature]
        if has_epigraph:parts.insert(0,x[-1]-sim.heating_electric_power)
        if config.ramp_limit_per_step is not None:
            changes=np.diff(np.vstack([control_config.baseline_vector,sim.controls]),axis=0).ravel()
            parts += [config.ramp_limit_per_step-changes,config.ramp_limit_per_step+changes]
        if config.terminal_min_f is not None:parts.append(np.array([sim.indoor_temperature[-1]-config.terminal_min_f]))
        return np.concatenate(parts)
    solved=minimize(objective,x0,method='SLSQP',bounds=bounds,
                    constraints={'type':'ineq','fun':constraints},
                    options={'ftol':config.solver_ftol,'maxiter':config.solver_maxiter})
    slack=float(min(constraints(solved.x)))
    if not solved.success or slack < -config.feasibility_tolerance:raise RuntimeError(f'Optimization failed: {solved.message}; minimum slack={slack:.3g}')
    controls=solved.x[:-1] if has_epigraph else solved.x
    final=simulate(controls.reshape(n,dim),record_states=True)
    peak=float(solved.x[-1]) if has_epigraph else float(max(final.heating_electric_power))
    jp=peak/p_ref;jc=comfort_cost(final.indoor_temperature[1:],config.preferred_f,config.comfort_scale_f)
    value=peak if alpha is None else alpha*jp+(1-alpha)*jc
    return DynamicSolution(final,peak,str(solved.message),int(solved.nit),count,slack,jp,jc,float(value),bool(solved.success),solved.x.copy())


class DynamicMPCController:
    def __init__(self,config,predictive_model,control_config,objective_config):
        if config.steps!=24 or config.dt_hours!=.25 or config.terminal_min_f is not None or config.ramp_limit_per_step is not None:
            raise ContractError('Current MPC retains 24 x 15min, no ramp or terminal constraint')
        if predictive_model.capabilities.timestep_hours!=config.dt_hours:raise ContractError('Model/control timestep mismatch')
        control_config.validate(predictive_model.capabilities)
        self.config=config;self.model=predictive_model;self.controls=control_config;self.objective=objective_config

    def plan(self,current_state,weather_forecast):
        weather_forecast.validate(self.model.capabilities,24)
        return optimize_trajectory(self.config,weather_forecast,self.model,current_state,self.controls,self.objective,rolling=True)

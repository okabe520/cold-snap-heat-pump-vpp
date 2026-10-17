"""Shared execution engine for independent houses and all three controllers (deg F)."""
from dataclasses import dataclass
from typing import Callable
import math
import numpy as np
from dynamic_contract import WeatherForecast,ContractError
from dynamic_rollout import DynamicTrajectory,validate_context
from dynamic_optimizer import DynamicMPCController,ObjectiveConfiguration
from dynamic_controllers import FixedController,SimpleController
from aggregation import PowerRecord,aggregate_power
from system_evaluation import evaluate_system
from standard_evaluation_view import HeatingEvaluationView


@dataclass(frozen=True)
class HouseInstance:
    house_id: str
    config: object
    plant_factory: Callable
    predictive_factory: Callable
    initial_state_provider: object
    control_config: object
    population_weight: float=.25
    adoption_rate: float=1.
    p_ref_kw: float=1.


@dataclass(frozen=True)
class HouseExecution:
    house: HouseInstance
    trajectory: DynamicTrajectory
    plans: tuple
    initial_state: object


def execute_house(house,strategy,weather_tape,alpha,setback_f=None,steps=24,resources=None):
    if strategy not in ('Fixed','Simple','MPC'):raise ContractError('Unknown controller strategy')
    plant=house.plant_factory();predictive=house.predictive_factory()
    if plant is predictive:raise ContractError('Plant and prediction instances must be independent')
    if resources is not None:resources.append((plant,predictive))
    cfg=house.config;controls=house.control_config
    actual=WeatherForecast(weather_tape.intervals[:steps],weather_tape.timestep_hours)
    validate_context(plant,controls,actual)
    controls.validate(predictive.capabilities)
    if len(actual.intervals)!=steps:raise ContractError('Insufficient actual weather')
    if strategy=='MPC':
        if len(weather_tape.intervals)<steps+23:raise ContractError('Insufficient full rolling forecasts')
        for i in range(steps):WeatherForecast(weather_tape.intervals[i:i+24],cfg.dt_hours).validate(predictive.capabilities,24)
    state=house.initial_state_provider.provide(plant);initial=plant.clone_state(state)
    temperatures=[plant.observe(state).indoor_temperature];states=[plant.clone_state(state)]
    if not math.isfinite(temperatures[0]) or not cfg.comfort_min_f-cfg.feasibility_tolerance<=temperatures[0]<=cfg.comfort_max_f+cfg.feasibility_tolerance:
        raise ContractError('Initial state observation is nonfinite or outside hard comfort')
    vectors=[];power=[];diagnostics=[];plans=[]
    fixed_values={name:field.value for name,field in controls.fields.items() if field.mode.value=='fixed'}
    controller=DynamicMPCController(cfg,predictive,controls,ObjectiveConfiguration(alpha=alpha,p_ref_kw=house.p_ref_kw)) if strategy=='MPC' else (
        FixedController(cfg.baseline_reference_f,fixed_values['hvac_available'],fixed_values.get('cooling_setpoint')) if strategy=='Fixed' else
        SimpleController(setback_f,cfg.preferred_f,cfg.preferred_f-cfg.comfort_min_f,fixed_values['hvac_available'],fixed_values.get('cooling_setpoint')))
    for i,weather in enumerate(actual.intervals):
        if strategy=='MPC':
            plan=controller.plan(predictive.clone_state(state),WeatherForecast(weather_tape.intervals[i:i+24],cfg.dt_hours))
            vector=plan.simulation.controls[0].copy();action=controls.decode(vector);plans.append(plan)
        else:
            action=controller.act(plant.observe(state),weather)
            vector=np.array([getattr(action,name) for name in controls.optimized_fields])
            action=controls.decode(vector)  # enforce fixed fields for every controller
        output=plant.step(state,action,weather);state=output.next_state
        if abs(plant.observe(state).indoor_temperature-output.indoor_temperature)>cfg.feasibility_tolerance:
            raise ContractError('End-boundary output differs from next-state observation')
        if strategy=='MPC':
            if abs(output.indoor_temperature-plan.simulation.indoor_temperature[1])>cfg.feasibility_tolerance or abs(output.heating_electric_power-plan.simulation.heating_electric_power[0])>cfg.feasibility_tolerance:
                raise ContractError('Plant/prediction first step differs; current experiment requires matching models')
        if not cfg.comfort_min_f-cfg.feasibility_tolerance<=output.indoor_temperature<=cfg.comfort_max_f+cfg.feasibility_tolerance:raise ContractError('Actual hard comfort violated')
        vectors.append(vector);temperatures.append(output.indoor_temperature);power.append(output.heating_electric_power)
        states.append(plant.clone_state(state));diagnostics.append(dict(output.diagnostics))
    trajectory=DynamicTrajectory(np.array(vectors),tuple(states),np.array(temperatures),np.array(power),tuple(diagnostics))
    return HouseExecution(house,trajectory,tuple(plans),initial)


def run_population(houses,strategy,weather_tape,background_factory,alpha,setback_f=None):
    houses=tuple(houses)
    if not houses or len({h.house_id for h in houses})!=len(houses):raise ContractError('Unique house IDs required')
    if not math.isclose(sum(h.population_weight for h in houses),1.,abs_tol=1e-12,rel_tol=0):raise ContractError('Weights must sum to 1')
    if any(h.config.dt_hours!=houses[0].config.dt_hours or h.config.steps!=houses[0].config.steps for h in houses):raise ContractError('Population grids must align')
    events=[];resources=[];results=[];fixed=[]
    for h in houses:
        events.append({'event':'local_started','id':h.house_id})
        fixed.append(execute_house(h,'Fixed',weather_tape,alpha,resources=resources))
        results.append(fixed[-1] if strategy=='Fixed' else execute_house(h,strategy,weather_tape,alpha,setback_f,resources=resources))
        events.append({'event':'local_completed','id':h.house_id})
    if len({id(m) for pair in resources for m in pair})!=2*len(resources):raise ContractError('Factories reused model instances across houses')
    events.append({'event':'all_locals_completed'})
    records=[PowerRecord(h.house_id,h.population_weight,h.adoption_rate,np.arange(h.config.steps+1)*h.config.dt_hours,
                         b.trajectory.heating_electric_power,r.trajectory.heating_electric_power) for h,b,r in zip(houses,fixed,results)]
    aggregate=aggregate_power(records);events.append({'event':'aggregation_completed'})
    background=background_factory();events.append({'event':'background_constructed'})
    system=evaluate_system(aggregate,background)
    return {'local':tuple(results),'fixed':tuple(fixed),'aggregate':aggregate,'system':system,
            'standard_system':HeatingEvaluationView.from_legacy(system),'events':events}

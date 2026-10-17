"""Model-neutral units, controls, named weather, opaque states and observations.

Fahrenheit-native variant: every canonical temperature unit is degF.
"""
from dataclasses import dataclass,field
from enum import Enum
from typing import Any,Protocol,Mapping,Sequence
import math
import numpy as np


class ContractError(ValueError):pass
class UnsupportedCapability(ContractError):pass


class FieldMode(str,Enum):
    OPTIMIZED='optimized'
    FIXED='fixed'
    DISABLED='disabled'
    UNSUPPORTED='unsupported'


@dataclass(frozen=True)
class ControlAction:
    heating_setpoint: float
    hvac_available: bool=True
    cooling_setpoint: float|None=78.8

    def __post_init__(self):
        if not math.isfinite(self.heating_setpoint):raise ContractError('Finite heating setpoint in F required')
        if type(self.hvac_available) is not bool:raise ContractError('HVAC availability must be boolean')
        if self.cooling_setpoint is not None:
            if not math.isfinite(self.cooling_setpoint) or self.cooling_setpoint<=self.heating_setpoint:
                raise ContractError('Cooling setpoint must be finite and above heating setpoint')


@dataclass(frozen=True)
class ControlField:
    mode: FieldMode
    value: Any=None
    bounds: tuple|None=None


@dataclass(frozen=True)
class ModelCapabilities:
    state_dimension: int|None
    required_weather_features: tuple=('outdoor_temperature',)
    weather_units: tuple=(('outdoor_temperature','degF'),)
    supported_control_fields: tuple=('heating_setpoint',)
    required_control_fields: tuple=('heating_setpoint','hvac_available')
    fixed_only_control_fields: tuple=(('hvac_available',True),)
    ignored_control_fields: tuple=('cooling_setpoint',)
    optional_outputs: tuple=()
    optional_output_units: tuple=()
    timestep_hours: float=.25
    temperature_semantics: str='end_boundary'
    power_semantics: str='interval_average'
    supports_state_clone: bool=True
    supports_batch_rollout: bool=False
    supports_native_rollout: bool=False
    supports_hvac_availability: bool=False
    supports_power_breakdown: bool=False
    supports_cop: bool=False
    supports_backup_power: bool=False
    control_units: tuple=(('heating_setpoint','degF'),('cooling_setpoint','degF'),('hvac_available','bool'))
    output_units: tuple=(('indoor_temperature','degF'),('heating_electric_power','kW'))

    def __post_init__(self):
        if self.state_dimension is not None and self.state_dimension<=0:raise ContractError('Positive state dimension or unknown required')
        if not math.isfinite(self.timestep_hours) or self.timestep_hours<=0:raise ContractError('Invalid timestep')
        if self.temperature_semantics not in ('end_boundary','interval_average'):raise ContractError('Unknown temperature semantics')
        if self.power_semantics!='interval_average':raise ContractError('Core requires interval-average kW')
        if dict(self.output_units)!={'indoor_temperature':'degF','heating_electric_power':'kW'}:raise ContractError('Core output units must be degF and kW')
        if not set(self.required_weather_features)<=set(dict(self.weather_units)):raise ContractError('Required weather units missing')
        canonical_weather={'outdoor_temperature':'degF','wind_speed':'m/s','solar_direct':'W/m2','solar_diffuse':'W/m2','relative_humidity':'1'}
        for name,unit in self.weather_units:
            if name in canonical_weather and unit!=canonical_weather[name]:raise ContractError(f'Canonical weather unit required for {name}: {canonical_weather[name]}')
        canonical_controls={'heating_setpoint':'degF','cooling_setpoint':'degF','hvac_available':'bool'}
        for name,unit in self.control_units:
            if name in canonical_controls and unit!=canonical_controls[name]:raise ContractError(f'Canonical control unit required for {name}: {canonical_controls[name]}')


@dataclass(frozen=True)
class WeatherFeatures:
    feature_names: tuple
    values: tuple
    units: tuple

    def __post_init__(self):
        object.__setattr__(self,'feature_names',tuple(self.feature_names))
        object.__setattr__(self,'values',tuple(float(v) for v in self.values))
        object.__setattr__(self,'units',tuple(self.units))
        if len(set(self.feature_names))!=len(self.feature_names):raise ContractError('Duplicate weather feature names')
        if not self.feature_names or len(self.feature_names)!=len(self.values) or len(self.values)!=len(self.units):raise ContractError('Weather names, values and units must align')
        if not all(math.isfinite(v) for v in self.values):raise ContractError('Finite weather values required')

    def get(self,name):
        try:return self.values[self.feature_names.index(name)]
        except ValueError as e:raise ContractError(f'Missing weather feature: {name}') from e

    def validate(self,capabilities):
        actual=dict(zip(self.feature_names,self.units));expected=dict(capabilities.weather_units)
        for name in capabilities.required_weather_features:
            if name not in actual:raise ContractError(f'Missing required weather feature: {name}')
            if actual[name]!=expected[name]:raise ContractError(f'Weather unit mismatch for {name}: expected {expected[name]}, got {actual[name]}')
        for name in set(actual)&set(expected):
            if actual[name]!=expected[name]:raise ContractError(f'Weather unit mismatch for {name}: expected {expected[name]}, got {actual[name]}')


@dataclass(frozen=True)
class WeatherForecast:
    intervals: tuple
    timestep_hours: float=.25

    def __post_init__(self):
        object.__setattr__(self,'intervals',tuple(self.intervals))
        if not self.intervals:raise ContractError('Forecast cannot be empty')
        if not math.isfinite(self.timestep_hours) or self.timestep_hours<=0:raise ContractError('Invalid forecast timestep')
        if any(not isinstance(w,WeatherFeatures) for w in self.intervals):raise ContractError('Named WeatherFeatures required')
        signature=(self.intervals[0].feature_names,self.intervals[0].units)
        if any((w.feature_names,w.units)!=signature for w in self.intervals):raise ContractError('Forecast feature schema must be consistent')

    @property
    def shape(self):return (len(self.intervals),len(self.intervals[0].feature_names))

    def validate(self,capabilities,steps=None):
        if steps is not None and len(self.intervals)!=steps:raise ContractError(f'Forecast requires {steps} intervals')
        if self.timestep_hours!=capabilities.timestep_hours:raise ContractError('Forecast/model timestep mismatch')
        for w in self.intervals:w.validate(capabilities)


@dataclass(frozen=True)
class Observation:
    indoor_temperature: float
    # Power is an interval output, so at an initial boundary it is unknown.
    heating_electric_power: float|None=None
    diagnostics: Mapping[str,Any]=field(default_factory=dict)


@dataclass(frozen=True)
class ModelOutput:
    next_state: Any
    indoor_temperature: float
    heating_electric_power: float
    diagnostics: Mapping[str,Any]=field(default_factory=dict)

    def __post_init__(self):
        if not math.isfinite(self.indoor_temperature):raise ContractError('Finite model temperature in F required')
        if not math.isfinite(self.heating_electric_power) or self.heating_electric_power<0:raise ContractError('Finite nonnegative total heating power in kW required')
        # Diagnostics can omit components. If ALL four are supplied, require
        # them to sum to the total; never substitute a compressor value.
        keys=('hp_electric_power','fan_electric_power','backup_electric_power','backup_fan_electric_power')
        provided=[self.diagnostics[k] for k in keys if k in self.diagnostics and self.diagnostics[k] is not None]
        if any(not math.isfinite(v) or v<0 for v in provided):raise ContractError('Invalid power component')
        if len(provided)==4 and not math.isclose(sum(provided),self.heating_electric_power,rel_tol=1e-8,abs_tol=1e-8):raise ContractError('Heating component sum differs from total')


class DynamicHouseModel(Protocol):
    capabilities: ModelCapabilities
    def clone_state(self,state:Any)->Any:...
    def observe(self,state:Any)->Observation:...
    def step(self,state:Any,action:ControlAction,weather:WeatherFeatures)->ModelOutput:...


class NativeRolloutModel(Protocol):
    # Optional accelerated candidate path; same standard output contract.
    def native_rollout(self,initial_state,controls,forecast,control_config,initial_observation_bounds=()):...


class InitialStateProvider(Protocol):
    def provide(self,model:DynamicHouseModel)->Any:...


@dataclass(frozen=True)
class ExternalInitialState:
    state: Any
    def provide(self,model):return model.clone_state(self.state)


@dataclass(frozen=True)
class HistoryRecord:
    observation: Observation
    control_action: ControlAction
    weather_features: WeatherFeatures


class StateEstimator(Protocol):
    def estimate(self,history:Sequence[HistoryRecord],model:DynamicHouseModel)->Any:...


@dataclass(frozen=True)
class IdentityStateEstimator:
    # Explicit state identity only; never invent latent state from measured Tin.
    supplied_state: Any
    def estimate(self,history,model):return model.clone_state(self.supplied_state)


class ControlConfiguration:
    def __init__(self,fields):
        self.fields=dict(fields)
        expected={'heating_setpoint','hvac_available','cooling_setpoint','power_limit','compressor_command'}
        if set(self.fields)!=expected:raise ContractError('Control configuration must explicitly classify all reserved fields')
        for name,c in self.fields.items():
            if not isinstance(c.mode,FieldMode):raise ContractError('Control field mode must be explicit FieldMode')
            if c.mode==FieldMode.OPTIMIZED:
                if name not in ('heating_setpoint','cooling_setpoint'):raise UnsupportedCapability('Binary/direct power controls are not supported by current continuous solver')
                if c.bounds is None or len(c.bounds)!=2 or not all(math.isfinite(v) for v in c.bounds) or c.bounds[0]>=c.bounds[1]:raise ContractError('Finite increasing optimized bounds required')
                if c.value is None or not c.bounds[0]<=c.value<=c.bounds[1]:raise ContractError('Baseline value must lie within optimized bounds')
            elif c.mode==FieldMode.FIXED and c.value is None:raise ContractError('Fixed field requires a value')
        if self.fields['heating_setpoint'].mode not in (FieldMode.FIXED,FieldMode.OPTIMIZED):raise ContractError('Heating setpoint is mandatory')
        if self.fields['hvac_available'].mode!=FieldMode.FIXED or type(self.fields['hvac_available'].value) is not bool:raise UnsupportedCapability('Availability must remain fixed boolean for this solver')
        for name in ('power_limit','compressor_command'):
            if self.fields[name].mode not in (FieldMode.DISABLED,FieldMode.UNSUPPORTED):raise UnsupportedCapability(f'{name} is reserved, not an actuator')
        self.optimized_fields=tuple(name for name in ('heating_setpoint','cooling_setpoint') if self.fields[name].mode==FieldMode.OPTIMIZED)
        self.lower=np.array([self.fields[name].bounds[0] for name in self.optimized_fields])
        self.upper=np.array([self.fields[name].bounds[1] for name in self.optimized_fields])
        self.baseline_vector=np.array([self.fields[name].value for name in self.optimized_fields])

    def validate(self,capabilities):
        if dict(capabilities.control_units).get('heating_setpoint')!='degF':raise ContractError('Heating setpoint must use degF')
        fixed_only=dict(capabilities.fixed_only_control_fields)
        for name in capabilities.required_control_fields:
            if name not in self.fields or self.fields[name].mode not in (FieldMode.FIXED,FieldMode.OPTIMIZED):raise ContractError(f'Missing required control field: {name}')
        for name,f in self.fields.items():
            if f.mode in (FieldMode.DISABLED,FieldMode.UNSUPPORTED):continue
            if f.mode==FieldMode.OPTIMIZED and name not in capabilities.supported_control_fields:raise UnsupportedCapability(f'Model cannot optimize {name}')
            if name in fixed_only:
                if f.mode!=FieldMode.FIXED or f.value!=fixed_only[name]:raise UnsupportedCapability(f'Model requires fixed {name}={fixed_only[name]}')
            elif name not in capabilities.supported_control_fields and name not in capabilities.ignored_control_fields:
                raise UnsupportedCapability(f'Model does not accept {name}')
        # Detect invalid dual-setpoint combinations before expensive optimization.
        heating=self.fields['heating_setpoint'];cooling=self.fields['cooling_setpoint']
        if cooling.mode==FieldMode.FIXED and heating.mode==FieldMode.OPTIMIZED and cooling.value<=heating.bounds[1]:raise ContractError('Fixed cooling setpoint must exceed every heating candidate')
        self.decode(self.baseline_vector)

    def decode(self,vector):
        values=np.asarray(vector,dtype=float)
        if values.shape!=(len(self.optimized_fields),) or not np.isfinite(values).all():raise ContractError('Control vector shape/values invalid')
        if np.any(values<self.lower) or np.any(values>self.upper):raise ContractError('Control vector outside configured bounds')
        return self._decode_validated(values)

    def _decode_validated(self,values):
        # Internal use only AFTER rollout validates the whole matrix once.
        data={k:f.value for k,f in self.fields.items() if f.mode==FieldMode.FIXED}
        data.update(zip(self.optimized_fields,values))
        return ControlAction(float(data['heating_setpoint']),data['hvac_available'],data.get('cooling_setpoint'))


def current_control_configuration(config):
    return ControlConfiguration({
        'heating_setpoint':ControlField(FieldMode.OPTIMIZED,config.baseline_reference_f,(config.control_min_f,config.control_max_f)),
        'hvac_available':ControlField(FieldMode.FIXED,True),
        'cooling_setpoint':ControlField(FieldMode.FIXED,config.cooling_setpoint_f),
        'power_limit':ControlField(FieldMode.UNSUPPORTED),
        'compressor_command':ControlField(FieldMode.UNSUPPORTED)})

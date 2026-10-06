"""Concrete Dummy wiring outside model-neutral optimizer and runners."""
from dataclasses import replace
from population_models import default_archetypes
from dummy_adapter import DummyHouseModelAdapter,DummyInitialStateProvider
from dynamic_contract import current_control_configuration
from dynamic_runner import HouseInstance


def current_dummy_houses(references,initial_temperature_c=21.):
    archetypes=tuple(replace(a,config=replace(a.config,initial_temperature_c=initial_temperature_c)) for a in default_archetypes())
    houses=[]
    for a in archetypes:
        factory=lambda cfg=a.config,p=a.parameters:DummyHouseModelAdapter(cfg,p)
        houses.append(HouseInstance(a.archetype_id,a.config,factory,factory,DummyInitialStateProvider(),
                                    current_control_configuration(a.config),a.population_weight,a.smart_control_adoption_rate,references[a.archetype_id]))
    return tuple(houses),archetypes

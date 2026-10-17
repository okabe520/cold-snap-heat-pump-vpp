"""Four placeholder archetypes (same IDs, weights and adoption as the Celsius archive)."""
from dataclasses import dataclass
from config import ExperimentConfig, fahrenheit_archetype_parameters
from dummy_adapter import DummyHouseModelAdapter, DummyInitialStateProvider
from dynamic_contract import current_control_configuration
from dynamic_runner import HouseInstance

ARCHETYPE_NAMES = {
    'A': 'Poorly insulated house + standard heat pump',
    'B': 'Typical house + standard heat pump',
    'C': 'Well insulated house + standard heat pump',
    'D': 'Typical house + higher-performance heat pump',
}
POPULATION_WEIGHT = 0.25
ADOPTION = 1.0


def make_houses(p_ref_kw, config: ExperimentConfig = None, parameters=None):
    """p_ref_kw: dict house_id -> kW. config: shared ExperimentConfig (deg F)."""
    config = config or ExperimentConfig()
    parameters = parameters or fahrenheit_archetype_parameters()
    houses = []
    for house_id in ('A', 'B', 'C', 'D'):
        p = parameters[house_id]
        factory = lambda cfg=config, prm=p: DummyHouseModelAdapter(cfg, prm)
        houses.append(HouseInstance(house_id, config, factory, factory, DummyInitialStateProvider(),
                                    current_control_configuration(config), POPULATION_WEIGHT, ADOPTION,
                                    float(p_ref_kw[house_id])))
    return tuple(houses)

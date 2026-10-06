"""Unimplemented external surrogate adapter boundary; not a trained model."""
from abc import ABC,abstractmethod
from dynamic_contract import DynamicHouseModel,InitialStateProvider,StateEstimator,ModelCapabilities


class EnergyPlusSurrogateAdapterContract(ABC):
    @property
    @abstractmethod
    def capabilities(self):...
    @abstractmethod
    def clone_state(self,state):...
    @abstractmethod
    def observe(self,state):...
    @abstractmethod
    def step(self,state,action,weather):...

    # EnergyPlus full runs are NOT step-compatible. An actual surrogate and
    # its validation must be delivered by the external model developer.

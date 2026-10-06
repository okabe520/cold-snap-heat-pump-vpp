"""Optimization coordinates are separate from model-specific control actions."""
from dataclasses import dataclass
from typing import Any, Protocol
import numpy as np


class ControlSpace(Protocol):
    """A replacement action can have multiple coordinates in arbitrary units."""
    lower: np.ndarray
    upper: np.ndarray
    baseline_vector: np.ndarray
    labels: tuple[str, ...]
    units: tuple[str, ...]
    def decode(self, vector: np.ndarray) -> Any: ...


@dataclass(frozen=True)
class TrackingAction:
    reference_temperature_c: float


class TrackingControlSpace:
    def __init__(self, config):
        self.lower = np.array([config.control_min_c])
        self.upper = np.array([config.control_max_c])
        self.baseline_vector = np.array([config.baseline_reference_c])
        self.labels = ("Internal tracking temperature",)
        self.units = ("deg C",)

    def decode(self, vector):
        return TrackingAction(float(vector[0]))

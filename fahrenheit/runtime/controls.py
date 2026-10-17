"""Optimization coordinates are separate from model-specific control actions (deg F)."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class TrackingAction:
    reference_temperature_f: float


class TrackingControlSpace:
    def __init__(self, config):
        self.lower = np.array([config.control_min_f])
        self.upper = np.array([config.control_max_f])
        self.baseline_vector = np.array([config.baseline_reference_f])
        self.labels = ("Internal tracking temperature",)
        self.units = ("deg F",)

    def decode(self, vector):
        return TrackingAction(float(vector[0]))

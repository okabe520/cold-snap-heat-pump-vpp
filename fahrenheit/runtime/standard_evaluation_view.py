"""Standard power names on top of frozen passive statistics, no new formula."""
from dataclasses import dataclass


@dataclass(frozen=True)
class HeatingEvaluationView:
    time_edges_hours: object
    background: object
    heating_baseline: object
    heating_smart: object
    portfolio_baseline: object
    portfolio_smart: object
    unit: str
    scale: str

    @classmethod
    def from_legacy(cls,result):
        return cls(result.time_edges_hours,result.background,result.hp_baseline,result.hp_smart,
                   result.system_baseline,result.system_smart,result.unit,result.scale)

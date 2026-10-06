"""Legacy names remain ONLY at the archival metrics/output compatibility edge."""
from types import SimpleNamespace
from simulation import SimulationResult
from comfort_metrics import case_metrics


def legacy_trajectory(trajectory):
    return SimulationResult(trajectory.controls,trajectory.indoor_temperature,trajectory.heating_electric_power)


def legacy_case_metrics(run,archetypes):
    by_id={a.archetype_id:a for a in archetypes}
    results=[]
    for r,b in zip(run['local'],run['fixed']):
        cycles=tuple(SimpleNamespace(plan=SimpleNamespace(simulation=legacy_trajectory(p.simulation))) for p in r.plans)
        results.append(SimpleNamespace(archetype=by_id[r.house.house_id],executed=legacy_trajectory(r.trajectory),baseline=legacy_trajectory(b.trajectory),cycles=cycles))
    return case_metrics(run['system'],results)

"""Unchanged dimensionless comfort/peak mathematics, no controller imports."""
import numpy as np


def comfort_cost(indoor_endpoints,preferred_c=21.,delta_c=1.):
    values=np.asarray(indoor_endpoints,dtype=float)
    if values.size==0 or not np.isfinite(values).all() or not np.isfinite(delta_c) or delta_c<=0:
        raise ValueError('Finite predicted end temperatures and positive reference deviation required')
    return float(np.mean(((values-preferred_c)/delta_c)**2))


def objective_value(alpha,peak_kw,p_ref_kw,indoor_endpoints):
    if not 0<=alpha<=1 or not np.isfinite(p_ref_kw) or p_ref_kw<=0:
        raise ValueError('Alpha in [0,1] and fixed positive kW reference required')
    return float(alpha*peak_kw/p_ref_kw+(1-alpha)*comfort_cost(indoor_endpoints))

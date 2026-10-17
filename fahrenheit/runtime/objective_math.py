"""Dimensionless comfort/peak mathematics (deg F). Reference and scale are explicit."""
import numpy as np


def comfort_cost(indoor_endpoints,preferred_f,scale_f):
    values=np.asarray(indoor_endpoints,dtype=float)
    if values.size==0 or not np.isfinite(values).all() or not np.isfinite(scale_f) or scale_f<=0:
        raise ValueError('Finite predicted end temperatures and positive reference deviation required')
    return float(np.mean(((values-preferred_f)/scale_f)**2))


def objective_value(alpha,peak_kw,p_ref_kw,indoor_endpoints,preferred_f,scale_f):
    if not 0<=alpha<=1 or not np.isfinite(p_ref_kw) or p_ref_kw<=0:
        raise ValueError('Alpha in [0,1] and fixed positive kW reference required')
    return float(alpha*peak_kw/p_ref_kw+(1-alpha)*comfort_cost(indoor_endpoints,preferred_f,scale_f))

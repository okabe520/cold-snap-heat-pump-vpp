"""Exact Celsius -> Fahrenheit conversions used by the Fahrenheit-native migration.

Absolute temperatures:   T_F = 1.8 * T_C + 32
Temperature differences: dT_F = 1.8 * dT_C
Per-kelvin quantities (kW/K, kWh/K, 1/K) become per-degF by dividing by 1.8.
Power (kW) and energy (kWh) are unchanged.
"""
F_PER_C = 1.8
OFFSET_F = 32.0


def c_to_f(t_c):
    """Absolute temperature."""
    return F_PER_C * t_c + OFFSET_F


def f_to_c(t_f):
    return (t_f - OFFSET_F) / F_PER_C


def dc_to_df(dt_c):
    """Temperature difference."""
    return F_PER_C * dt_c


def per_k_to_per_f(value_per_k):
    """kW/K -> kW/degF, kWh/K -> kWh/degF, 1/K -> 1/degF."""
    return value_per_k / F_PER_C

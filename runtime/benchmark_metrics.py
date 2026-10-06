"""Pure accepted result row mapping, extracted unchanged."""
def comparison_row(strategy, case, fixed=False):
    m=case['metrics'];h=m['heat_pump'];p=m['system']
    c=m['baseline_comfort'] if fixed else m['comfort'];which='baseline' if fixed else 'smart'
    return {'strategy':strategy,'future_weather_used':strategy=='Forecast MPC',
            'optimization_used':strategy=='Forecast MPC',
            'portfolio_peak_kw_per_house':p[which+'_peak_kw_per_house'],
            'portfolio_peak_reduction_percent':0. if fixed else p['peak_reduction_percent'],
            'portfolio_absolute_peak_reduction_kw_per_house':0. if fixed else p['peak_reduction_kw_per_house'],
            'hp_peak_kw_per_house':h[which+'_peak_kw_per_house'],
            'hp_peak_reduction_percent':0. if fixed else h['peak_reduction_percent'],
            'hp_absolute_peak_reduction_kw_per_house':0. if fixed else h['peak_reduction_kw_per_house'],
            'rms_c':c['rms_c'],'mad_c':c['mad_c'],'mean_temperature_c':c['mean_temperature_c'],
            'max_deviation_c':c['max_deviation_c'],'minimum_temperature_c':c['minimum_temperature_c'],
            'maximum_temperature_c':c['maximum_temperature_c'],'end_temperature_c':c['mean_end_temperature_c'],
            'hp_energy_kwh_per_house':h[which+'_energy_kwh_per_house'],
            'portfolio_energy_kwh_per_house':p[which+'_energy_kwh_per_house'],
            'hp_energy_change_percent':0. if fixed else h['energy_change_percent'],
            'portfolio_energy_change_percent':0. if fixed else p['energy_change_percent'],
            'comfort_violations':c['comfort_violations'],
            'portfolio_peak_interval_index':p[which+'_peak_interval_index'],
            'hp_peak_interval_index':h[which+'_peak_interval_index']}

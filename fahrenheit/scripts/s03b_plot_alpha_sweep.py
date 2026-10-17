"""Peak-comfort trade-off figure for the six-point sweep (deg F)."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / 'fahrenheit/results/C_alpha_sweep'
rows = list(csv.DictReader((OUT / 'ALPHA_SWEEP.csv').open(encoding='utf-8')))
fig, ax = plt.subplots(figsize=(7.5, 5), dpi=150)
for settings, color, label in [('new_70F', '#087F8C', 'New: 70 F pref., 68-72 F, scale 2 F'),
                               ('old_settings_in_F', '#9AA5AE', 'Old settings (69.8 F, 68-71.6 F, scale 1.8 F)')]:
    r = [x for x in rows if x['settings'] == settings]
    xs = [float(x['comfort_rms_f']) for x in r]; ys = [float(x['portfolio_peak_reduction_percent']) for x in r]
    ax.plot(xs, ys, 'o-', color=color, label=label, lw=2, ms=6)
    for x, y, a in zip(xs, ys, [x['alpha'] for x in r]):
        ax.annotate(f'a={float(a):.1f}', (x, y), textcoords='offset points', xytext=(6, -12), fontsize=8, color=color)
ax.set_xlabel('Population comfort RMS deviation (deg F)')
ax.set_ylabel('Portfolio peak reduction vs Fixed (%)')
ax.set_title('Alpha sweep, H0 window (Dummy physics)')
ax.grid(alpha=.3); ax.legend(frameon=False, fontsize=9)
fig.tight_layout(); fig.savefig(OUT / 'ALPHA_SWEEP_PEAK_COMFORT.png'); fig.savefig(OUT / 'ALPHA_SWEEP_PEAK_COMFORT.svg')
print('figure saved')

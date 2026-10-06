"""Four presentation figures from current executed trajectories only."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def make_figures(output,inputs,executed,portfolio):
    folder=output/'figures';folder.mkdir(exist_ok=True)
    colors={'Fixed':'#64748b','Simple':'#d97706','Rolling MPC':'#2563eb'}
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':130})
    def finish(fig,name):
        fig.tight_layout();fig.savefig(folder/name,dpi=150);plt.close(fig)
    times=np.arange(48)*.25+.125
    fig,ax=plt.subplots(figsize=(8,3.5));ax.plot(times,inputs['temperature_c'],color='#0f766e')
    ax.axvspan(0,6,color='#e0f2fe',alpha=.6,label='Frozen evaluation window')
    ax.set(xlabel='Hours after 2026-01-25 12:00 EST',ylabel='Outdoor temperature (C)',title='Frozen cold-snap input and rolling forecast coverage')
    ax.legend();finish(fig,'01_weather.png')
    for key,label,name in [('heating_kw_per_house','Heating electric power (kW/house)','02_heating_power.png'),
                            ('portfolio_total_kw_per_house','Portfolio total power (kW/house)','03_portfolio_total.png')]:
        fig,ax=plt.subplots(figsize=(8,3.5))
        for strategy,color in colors.items():
            selected=[r for r in portfolio if r['strategy']==strategy]
            ax.stairs([r[key] for r in selected],np.arange(25)*.25,label=strategy,color=color,baseline=None)
        ax.set(xlabel='Hours after 12:00 EST',ylabel=label,title='Simplified-model preliminary comparison');ax.set_ylim(bottom=0);ax.legend()
        finish(fig,name)
    fig,axes=plt.subplots(2,2,figsize=(9,6),sharex=True,sharey=True)
    for house,ax in zip('ABCD',axes.ravel()):
        ax.axhspan(20,22,color='#dcfce7',alpha=.7);ax.axhline(21,color='#94a3b8',ls=':',lw=1)
        for strategy,color in colors.items():
            selected=[r for r in executed if r['strategy']==strategy and r['house_id']==house]
            ax.plot(np.arange(25)*.25,[selected[0]['indoor_start_c']]+[r['indoor_end_c'] for r in selected],color=color,label=strategy)
        ax.set(title=f'Placeholder house {house}',ylim=(19.9,22.1),xlabel='Hours after 12:00 EST',ylabel='Indoor temperature (C)')
    axes[0,0].legend(fontsize=8);fig.suptitle('Hard comfort 20–22 C; preference 21 C');finish(fig,'04_indoor_comfort.png')

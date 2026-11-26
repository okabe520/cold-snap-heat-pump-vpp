"""Restore the published V3 trajectories for display, without solving again."""
from pathlib import Path
import json,sys
import numpy as np

ROOT=Path(__file__).resolve().parent
MODEL=ROOT.parent

def restore_published_results():
    sys.path.insert(0,str(MODEL))
    from customer import prepare_run
    from src.results import save,validate
    from src.feeder_model import evaluate
    source=MODEL/'results/v3_validation_dual_20261120'
    for number,name in enumerate(['default','lower_preferred','narrow_comfort'],1):
        jid=f'published{number:03d}';case='run_'+jid;work=ROOT/'work/runs'/jid
        existing=work/'results/tables'/case/'summary.json'
        if existing.exists() and json.loads(existing.read_text()).get('dual_analysis_case')==name:continue
        info=json.loads((source/'tables'/f'{name}_summary.json').read_text())
        customer=json.loads((source/'cases'/name/'customer.json').read_text())
        work.mkdir(parents=True,exist_ok=True)
        d,b,_=prepare_run(work,customer,archived=info)
        saved_inputs=source/'cases'/name/'data/processed/heterogeneous'
        with np.load(saved_inputs/'baseline.npz') as original:
            for key in ['p','ta','tm','bgP','bgQ']:
                if not np.allclose(b[key],original[key],rtol=0,atol=1e-9):
                    raise ValueError('Published baseline does not match the prepared inputs')
        with np.load(source/'cases'/name/'results/tables'/name/'solution_arrays.npz') as arrays:
            r={k:arrays[k].copy() for k in arrays.files}
        r['network']=evaluate(d,r['p'],b['bgP'],b['bgQ'])
        check=validate(d,b,r,info['required_kWh'])
        if not check['validation_pass']:raise ValueError('Published result validation failed')
        info.update(check,scenario=case,source_scenario='customer',customer=customer,dual_analysis_case=name)
        save(d,b,case,r,info)
        (work/'job.json').write_text(json.dumps(dict(id=jid,scenario='customer',state='done',phase='Ready',started_at=0,result_id=case,elapsed_s=0)))

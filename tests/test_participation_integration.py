"""Focused S1 integration checks against full, already solved research cases."""
from pathlib import Path
import sys,unittest,json,tempfile,shutil
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'platform')]
from customer import home,preferences,prepare_run
from participation import population,ParticipationProblem,FIXED,PRIORITIES
from adapter import detail
from shadow_prices import selected_analysis

class ParticipationIntegration(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.base=ROOT/'work/participation-tests';cls.base.mkdir(parents=True,exist_ok=True)
 def prepare(self,label,**fields):
  h=home();q={k:h[k] for k in ['house_id','preferred_C','minimum_C','maximum_C']};q.update(priority=label,**fields)
  p=Path(tempfile.mkdtemp(dir=self.base));return prepare_run(p,q)
 def test_exact_population_and_single_override(self):
  a=population();previous=None
  for label,(_,multiplier) in PRIORITIES.items():
   with patch('src.baseline.simulate',side_effect=AssertionError('Baseline must not be regenerated')):
    d,b,e=self.prepare(label)
   j=int(d.houses.index[d.houses.house_id=='H001'][0]);keep=np.arange(180)!=j
   self.assertEqual(d.houses.loc[j,'comfort_multiplier'],multiplier)
   np.testing.assert_array_equal(d.houses.comfort_multiplier.to_numpy()[keep],a.multiplier.to_numpy()[keep])
   old=np.load(FIXED/'data/processed/heterogeneous/baseline.npz')
   for key in old.files:np.testing.assert_array_equal(b[key],old[key])
   self.assertFalse(b['customer_baseline_check']['baseline_recomputed'])
   if previous is not None:np.testing.assert_array_equal(b['p'],previous)
   previous=b['p']
 def test_temperature_still_recomputes_baseline(self):
  d,b,e=self.prepare('balanced',preferred_C=home()['preferred_C']+.2)
  self.assertTrue(b['customer_baseline_check']['baseline_recomputed'] or b['customer_baseline_check']['baseline_cache_reused'])
  with patch('src.baseline.simulate',side_effect=AssertionError('Repeated temperature must reuse baseline')):
   d2,b2,e2=self.prepare('rewards',preferred_C=home()['preferred_C']+.2)
  np.testing.assert_array_equal(b2['p'],b['p']);self.assertTrue(b2['customer_baseline_check']['baseline_cache_reused'])
  old=np.load(FIXED/'data/processed/heterogeneous/baseline.npz');np.testing.assert_array_equal(b['p'][1:],old['p'][1:])
  self.assertGreater(abs(b['p'][0]-old['p'][0]).max(),.001)
  self.assertLess(b['customer_baseline_check']['portfolio_identity_error_kWh'],1e-9)
 def test_input_default_and_invalid_priority(self):
  h=home();q={k:h[k] for k in ['house_id','preferred_C','minimum_C','maximum_C']}
  self.assertEqual(preferences(q)['priority'],'balanced')
  with self.assertRaisesRegex(ValueError,'priority'):preferences(dict(q,priority='unknown'))
 def test_objective_reuses_constraint_engine(self):
  from src.optimization import VPPProblem
  import cvxpy as cp
  d,b,e=self.prepare('rewards');model=ParticipationProblem(d,b);original=VPPProblem(d,b)
  self.assertEqual(list(model.constraint_refs),list(original.constraint_refs));self.assertTrue(model.problem.is_dcp())
  r=dict(np.load(ROOT/'results/population_comfort_preferences/H001_Rewards_First/solution.npz'))
  model.r.value=np.maximum(r['reduction'],0);model.da.value=r['ta']-b['ta'];model.beta.value=e['beta_USD_per_kWh2'];model.gamma.value=e['gamma_USD_per_C2h']
  expected=json.loads((ROOT/'results/population_comfort_preferences/H001_Rewards_First/summary.json').read_text())['objective_USD_equivalent']
  self.assertAlmostEqual(model.problem.objective.value,expected,places=5)
 def test_saved_solver_cases_and_active_shadow_prices(self):
  benefits=[]
  for index,label in enumerate(['comfort','balanced','rewards'],1):
   case=f'run_priority{index:04d}';d=detail(case);h=d['houses'][0];s=selected_analysis(case)
   self.assertEqual(d['customer']['priority'],label);self.assertEqual(d['summary']['participation_model'],'S1-participation-v1')
   self.assertTrue(s['available']);self.assertEqual(s['selected_id'],case);json.dumps(s,allow_nan=False)
   self.assertEqual(s['summary']['objective_USD_equivalent'],d['summary']['objective_USD_equivalent'])
   self.assertLess(s['kkt']['stationarity_max'],1e-4)
   self.assertAlmostEqual(sum(x['weighted_comfort_USD_equivalent'] for x in d['houses']),d['summary']['weighted_comfort_USD_equivalent'],places=6)
   benefits.append(h['total_benefit_USD'])
  self.assertTrue(benefits[0]<benefits[1]<benefits[2]);self.assertGreater(benefits[-1]-benefits[0],5)
 def test_narrow_limits_preserve_collapsed_rewards(self):
  benefits=[]
  for case in ['run_priority0004','run_priority0005']:
   d=detail(case);h=d['houses'][0];values=np.array(d['arrays']['air_C'][0][1:]);self.assertGreaterEqual(values.min(),h['comfort_min_C']-1e-8)
   self.assertLess(values.max()-values.min(),1e-8);benefits.append(h['total_benefit_USD'])
  self.assertLess(abs(benefits[0]-benefits[1]),.00001)

if __name__=='__main__':unittest.main()

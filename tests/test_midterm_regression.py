"""Seven compact checks; the last invokes the complete single-entry demo once."""
from pathlib import Path
import importlib,json,os,subprocess,sys,unittest
import numpy as np

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'runtime'))
from midterm_support import load_current


class MidtermChecks(unittest.TestCase):
    def test_01_import_smoke(self):
        for name in ['dynamic_contract','dummy_adapter','dynamic_rollout','dynamic_optimizer','dynamic_runner','surrogate_contract','background_load','aggregation']:
            self.assertIsNotNone(importlib.import_module(name))

    def test_02_baseline_run(self):
        from dynamic_runner import execute_house
        _,_,houses,_,weather=load_current(ROOT)
        run=execute_house(houses[0],'Fixed',weather,steps=24)
        expected=json.loads((ROOT/'results/MIDTERM_EXPECTED_RESULTS.json').read_text())['executed']['Fixed']['A']
        np.testing.assert_allclose(run.trajectory.heating_electric_power,expected['heating_electric_power'],atol=1e-6,rtol=0)
        np.testing.assert_allclose(run.trajectory.indoor_temperature,21.,atol=1e-6,rtol=0)

    def test_03_one_mpc_plan_and_execute(self):
        from dynamic_runner import execute_house
        _,_,houses,_,weather=load_current(ROOT)
        run=execute_house(houses[0],'MPC',weather,steps=1)
        self.assertEqual(len(run.plans),1)
        self.assertEqual(run.plans[0].simulation.controls.shape,(24,1))
        saved=json.loads((ROOT/'results/MIDTERM_EXPECTED_RESULTS.json').read_text())['executed']['Rolling MPC']['A']
        self.assertAlmostEqual(run.trajectory.heating_electric_power[0],saved['heating_electric_power'][0],places=6)

    def test_04_interface_sanity(self):
        from dynamic_contract import ModelCapabilities,WeatherFeatures,ContractError
        cap=ModelCapabilities(state_dimension=4,required_weather_features=('outdoor_temperature','wind'),weather_units=(('outdoor_temperature','degC'),('wind','m/s')))
        WeatherFeatures(('wind','outdoor_temperature'),(3.,-12.),('m/s','degC')).validate(cap)
        with self.assertRaises(ContractError):WeatherFeatures(('outdoor_temperature',),(-12.,),('degC',)).validate(cap)
        _,_,houses,_,_=load_current(ROOT)
        config=houses[0].control_config
        self.assertEqual(config.optimized_fields,('heating_setpoint',))
        self.assertTrue(config.decode(np.array([21.])).hvac_available)

    def test_05_state_clone_and_information_boundary(self):
        import ast
        _,_,houses,_,_=load_current(ROOT)
        model=houses[0].plant_factory();state=model.legacy_model.initial_state()
        self.assertIsNot(model.clone_state(state),state)
        text=(ROOT/'runtime/dynamic_optimizer.py').read_text()
        forbidden={'background_load','system_evaluation','aggregation','population_models'}
        imports={n.module for n in ast.walk(ast.parse(text)) if isinstance(n,ast.ImportFrom)}
        self.assertFalse(forbidden&imports)

    def test_06_frozen_inputs_and_fixture(self):
        _,inputs,houses,_,weather=load_current(ROOT)
        self.assertEqual(weather.shape,(48,1));self.assertEqual(len(houses),4)
        self.assertEqual(inputs['metadata']['window_start'],'2026-01-25T12:00:00-05:00')
        fixture=json.loads((ROOT/'results/MIDTERM_EXPECTED_RESULTS.json').read_text())
        self.assertEqual(len(fixture['summary']),3)
        self.assertAlmostEqual(fixture['summary'][1]['portfolio_peak_reduction_percent'],6.053228792640242)

    def test_07_full_midterm_result_regression(self):
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8')
        env.pop('MPLCONFIGDIR',None)  # exercise the default documented command
        result=subprocess.run([sys.executable,str(ROOT/'run_midterm_demo.py')],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8')
        (ROOT/'verification/CLEAN_RUN.log').write_text(result.stdout,encoding='utf-8')
        self.assertEqual(result.returncode,0,result.stdout)
        self.assertTrue(json.loads((ROOT/'verification/MIDTERM_REGRESSION.json').read_text())['all_passed'])
        audit=json.loads((ROOT/'verification/DEPENDENCY_AUDIT.json').read_text())
        self.assertEqual(audit['external_project_reads'],[])
        self.assertIn('data/frozen_inputs.json',audit['local_read_files'])
        self.assertEqual(audit['unclassified_external_reads'],[])
        self.assertTrue((ROOT/'.cache/matplotlib').is_dir())


if __name__=='__main__':unittest.main(verbosity=2)

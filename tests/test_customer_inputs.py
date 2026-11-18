"""Small input/baseline tests; full solved-output checks are recorded separately."""
from pathlib import Path
import sys,unittest,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'platform'));sys.path.insert(0,str(ROOT))
from customer import home,preferences,economics

class CustomerInputs(unittest.TestCase):
    def test_profile_stable(self):
        self.assertEqual(home(),home())
        self.assertEqual(home()['house_id'],'H001')

    def test_temperature_order(self):
        with self.assertRaisesRegex(ValueError,'between'):
            preferences(dict(house_id='H001',minimum_C=21,preferred_C=20,maximum_C=22))

    def test_physical_command_range(self):
        with self.assertRaisesRegex(ValueError,'64.4'):
            preferences(dict(house_id='H001',minimum_C=18,preferred_C=23,maximum_C=24))

    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):
            preferences(dict(house_id='H001',minimum_C=18,preferred_C=math.nan,maximum_C=22))

    def test_indoor_bounds_separate(self):
        x=preferences(dict(house_id='H001',minimum_C=17,preferred_C=20,maximum_C=24))
        self.assertEqual((x['minimum_C'],x['maximum_C']),(17,24))

    def test_calibration_uses_variable_reward(self):
        e=economics();r=e['reference_reduction_kWh']
        self.assertAlmostEqual(e['gamma_USD_per_C2h']*2,e['c0_USD_per_kWh']*r+.5*e['beta_USD_per_kWh2']*r*r)
        self.assertLess(e['fixed_reward_USD'],e['gamma_USD_per_C2h']*2)

if __name__=='__main__':unittest.main()

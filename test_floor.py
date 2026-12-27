import unittest
from unittest.mock import patch
import floor

class FloorTest(unittest.TestCase):
 def test_house_zone_schema_guardrails(self):
  p={'emitters':'both','house':{'sensors':{'supply':'s','return':'r','flow':'f'},'max_supply_c':40,'min_flow_l_min':10},'zones':[{'key':'living','name':'Living','sensors':{'temperature':'t','floor':'tf','humidity':'h'}}]}
  states={x:{'state':v} for x,v in [('s',42),('r',35),('f',7),('t',20.5),('tf',25),('h',40)]}
  r=floor.report({},None,1000,p,states)
  self.assertTrue(r['floor_or_mixed']);self.assertEqual(r['water_supply_c'],42);self.assertEqual(r['zones'][0]['floor_c'],25)
  self.assertEqual(len(r['advice']['en']),3)
 def test_rates_from_sample_history(self):
  p={'emitters':'floor','zones':[{'key':'a','sensors':{'temperature':'t'}}]}
  samples=[(100,20),(3700,20.5),(7300,21)]
  with patch('common.tcq',return_value=samples):
   r=floor.report({'TC_DB':'unused'},None,8000,p,{'t':{'state':'21'}})
  self.assertEqual(r['zones'][0]['heating_rate_c_per_hour'],0.5)
 def test_missing_data(self):
  r=floor.report({},None,1000,{},{});self.assertEqual(r['zones'],[]);self.assertIsNone(r['water_supply_c'])
if __name__=='__main__':unittest.main()

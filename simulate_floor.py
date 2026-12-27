"""Run an offline 48-hour underfloor/mixed heating trace simulation."""
import json, math
from datetime import datetime, timezone
import floor

def main():
    start=1_750_000_000; profile={'emitters':'both','house':{'sensors':{'supply':'supply','return':'return','flow':'flow'},'max_supply_c':42,'min_flow_l_min':9},'zones':[{'key':'living','name':'Living room','minimum_c':21,'sensors':{'temperature':'room','floor':'slab','humidity':'rh'}}]}
    samples=[]
    for i in range(49):
        hour=i
        room=19.7+min(hour,24)*.065-max(0,hour-24)*.012
        samples.append((start+hour*3600,room))
    states={'supply':{'state':'39'},'return':{'state':'33'},'flow':{'state':'12'},'room':{'state':'21.0'},'slab':{'state':'25.4'},'rh':{'state':'42'}}
    from unittest.mock import patch
    with patch('common.tcq',return_value=samples):
        result=floor.report({'TC_DB':'simulation'},None,start+48*3600,profile,states)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

import json
from pathlib import Path
import unittest
import profil


def sample():
    p = profil.default()
    p['house'] = {'area_m2':145,'floors':2,'year':2008,'insulation':'Good','heat_loss_kw':7.5,'ventilation':'balanced','hydraulic':'two-pipe','buffer_l':100,'min_flow_l_min':12,'max_supply_c':55,'sensors':{'outdoor':'sensor.outdoor_temperature'},'zones':[{'room':'detska','emitter':'radiator','orientation':'N','day_goal_c':21,'night_goal_c':19,'circuits':['rad_detska'],'sensors':{'temperature':'sensor.detska_temp'},'actuators':{'valve':'climate.detska'}}]}
    return p


class HouseProfileTests(unittest.TestCase):
    def test_house_optional_and_old_shape(self):
        p, errors = profil.validate(profil.default())
        self.assertEqual(errors, [])
        self.assertNotIn('house', p)

    def test_house_valid_and_example(self):
        normalized, errors = profil.validate(sample(), 'en')
        self.assertEqual(errors, [])
        self.assertEqual(normalized['house']['zones'][0]['room'], 'detska')
        with open(Path(__file__).with_name('example-house.json'), encoding='utf8') as f:
            normalized, errors = profil.validate(json.load(f), 'en')
        self.assertEqual(errors, [])

    def test_rejects_bad_types_unknown_room_and_duplicate_circuits(self):
        p=sample(); p['house']['area_m2']=True; p['house']['zones'][0]['room']='unknown'
        p['house']['zones'].append({'room':'detska','emitter':'radiator','circuits':['rad_detska']})
        p['house']['zones'].append({'room':'jedalen','emitter':'floor','circuits':['rad_detska']})
        _, errors=profil.validate(p, 'en')
        self.assertTrue(any('area_m2' in e for e in errors))
        self.assertTrue(any('unknown or duplicate room' in e for e in errors))
        self.assertTrue(any('circuits' in e for e in errors))

    def test_requires_floor_emitter_for_screed(self):
        p=sample(); p['house']['zones'][0]['screed_mm']=60
        _, errors=profil.validate(p)
        self.assertTrue(any('podlahový emitor' in e for e in errors))

    def test_non_object_and_malformed_rooms_do_not_raise(self):
        self.assertTrue(profil.validate(None)[1])
        p=sample(); p['izby']=None
        _, errors=profil.validate(p)
        self.assertTrue(errors)


if __name__ == '__main__':
    unittest.main()

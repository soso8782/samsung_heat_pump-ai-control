import io
import unittest
from unittest.mock import patch
import profil
import room_feed as feed


class TestFeed(unittest.TestCase):
    def setUp(self):
        self.p = profil.default()
        self.r = next(r for r in self.p['izby'] if r.get('referencna'))
        self.r.update(nazov='Detská', ha_live=True, ha=['sensor.a', 'sensor.b'])
        self.k = self.r['kluc']

    def test_priority(self):
        rows = [['sensor.b', 68, '°F', 4999], ['sensor.a', '21', '°C', 4000]]
        self.assertEqual(feed.choose([self.r], rows, 5000)[self.k], (21, 'sensor.a'))
        for data in [('unknown','°C',4999), ('NaN','°C',4900), (25,'%',4900),
                     (39,'°C',4900), (22,'°C',1400), (22,'°C',5100)]:
            rows[1] = ['sensor.a', *data]
            self.assertEqual(feed.choose([self.r], rows, 5000)[self.k], (20, 'sensor.b'))
        self.assertEqual(feed.choose([self.r], [], 5000), {})

    def test_profile(self):
        self.assertFalse(feed.enabled(profil.default()))
        r = next(r for r in self.p['izby'] if not r.get('referencna'))
        r.update(esp='',ha_live=True,ha=['sensor.c'])
        p, errors = profil.validate(self.p)
        self.assertFalse(errors)
        rows = []
        feed.overlay(rows, {}, 10, p, {r['kluc']:(22,'sensor.c'),self.k:(20,'sensor.a')})
        self.assertEqual(rows, [(10,profil.esp_s(p)[r['kluc']],22)])
        self.assertEqual(profil.esp_s(p)[r['kluc']],profil.esp_tc(p)[r['kluc']])

    @patch('room_feed.post')
    @patch('room_feed.urllib.request.urlopen')
    def test_publish(self, select, post):
        cfg = {'ESP_URL':'http://esp'}
        data = {self.k:(21,'sensor.a')}
        feed.publish(dict(cfg,DRY_RUN='1'), self.p, data)
        feed.publish(cfg, self.p, {})
        select.assert_not_called()
        select.return_value = io.BytesIO(b'{"state":"Other"}')
        feed.publish(cfg,self.p,data)
        post.assert_not_called()
        select.return_value = io.BytesIO('{"state":"Detská (ESPresense)"}'.encode())
        feed.publish(cfg,self.p,data)
        self.assertTrue(post.call_args.args[2]['state'].endswith('|Detská (ESPresense)|21.00'))


if __name__ == '__main__':
    unittest.main()

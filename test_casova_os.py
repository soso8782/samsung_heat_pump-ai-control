"""Tests for the admin daily timeline API data builder."""
import os
import sqlite3
import tempfile
import unittest
import sys

ROOT=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,ROOT)
import casova_os
from common import S, adb


class TimelineTests(unittest.TestCase):
    def test_day_bounds_and_combined_sources(self):
        with tempfile.TemporaryDirectory() as d:
            tc=os.path.join(d,'tc.db'); agent=os.path.join(d,'agent.db')
            c=sqlite3.connect(tc)
            c.executescript('CREATE TABLE samples(ts INTEGER,entity TEXT,value REAL); CREATE TABLE events(ts INTEGER,entity TEXT,new TEXT);')
            ts=casova_os._bounds('2024-01-15')[0]+60
            freq=S.get('freq')
            if freq:
                c.execute('INSERT INTO samples VALUES(?,?,?)',(ts,freq,42.0))
            c.execute('INSERT INTO events VALUES(?,?,?)',(ts,'Termostat (požiadavka na teplo)','ON'))
            c.execute('INSERT INTO events VALUES(?,?,?)',(ts+60,'Odmrazovanie','ON'))
            c.commit();c.close()
            cfg={'TC_DB':tc,'AGENT_DB':agent}
            con=adb(cfg)
            con.execute('CREATE TABLE rad_history(ts REAL,room TEXT,mode TEXT,goal REAL,valve REAL,rh REAL,PRIMARY KEY(room,ts))')
            con.execute('INSERT INTO rad_history(ts,room,mode,goal,valve,rh) VALUES(?,?,?,?,?,?)',(ts,'kitchen','heat',21,70,50))
            con.commit();con.close()
            out=casova_os.read(cfg,'2024-01-15')
            self.assertEqual(out['day'],'2024-01-15')
            self.assertEqual(out['to']-out['from'],86400)
            self.assertIn('thermostat', [e['kind'] for e in out['events']])
            self.assertIn('defrost', [e['kind'] for e in out['events']])
            self.assertEqual(len(out['radiators']),1)
            self.assertIn('freq',out['series'])
            self.assertEqual(set(('total','defrost','dhw','normal','short','repeated','unknown','run','coverage','events'))-set(out['cycles']),set())

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            casova_os._bounds('not-a-date')


if __name__=='__main__': unittest.main()

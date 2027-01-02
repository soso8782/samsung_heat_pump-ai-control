"""HA failure simulation with a disposable DB, simulated broker and local ESP endpoint."""
import io
import json
import tempfile
import time
import unittest
from unittest.mock import patch

import common
import contacts_mqtt
import noc_radiatory
import room_feed
import valves
import z2m_link as z

MAC = "0x0000000000000001"
SENSOR = "sensor.dining_temperature"
VALVE = "climate.office_radiator"


def device(field="current_heating_setpoint"):
    return {"friendly_name":"Office","ieee_address":MAC,"definition":{"exposes":[{"type":"climate","features":[
        {"property":field,"access":3,"value_min":5,"value_max":30},
        {"property":"system_mode","access":3,"values":["off","heat"]}]}]}}


class Socket:
    def __init__(self):
        self.packets = []

    def sendall(self, packet):
        self.packets.append(packet)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass


class Direct(unittest.TestCase):
    def setUp(self):
        tmp=self.enterContext(tempfile.TemporaryDirectory())
        self.cfg={"AGENT_DB":tmp+"/agent.db","MQTT_HOST":"test","DIRECT_Z2M":"1",
                  "DIRECT_ESP":"1","DRY_RUN":"0","ESP_URL":"http://esp"}
        self.c=common.adb(self.cfg)
        self.addCleanup(self.c.close)
        self.map=z.match([(VALVE,"zigbee2mqtt_"+MAC)],[device()])
        self.map["Dining"]=dict(entity=SENSOR,ieee="0x0000000000000002",target=None,controls={})
        self.save()
        common.set_state(self.c,"mqtt_connected","1")
        self.r=dict(kluc="dining",nazov="Dining",ha_live=True,ha=[SENSOR],referencna=True)

    def save(self):
        common.set_state(self.c,z.BINDINGS,json.dumps(dict(devices=self.map,broker=z.broker(self.cfg))))

    def test_outage_and_return(self):
        z.ingest(self.c,self.map,"Dining",b'{"temperature":22.6}',False,time.time())
        with patch.object(room_feed,"post",side_effect=OSError("offline")):
            chosen=room_feed.read(self.cfg,[self.r])
            self.assertEqual(chosen,{"dining":(22.6,SENSOR)})
            with patch.object(room_feed.urllib.request,"urlopen",return_value=io.BytesIO(b'{"state":"Dining"}')), \
                    patch.object(room_feed.urllib.request,"build_opener") as client:
                room_feed.publish(self.cfg,{"izby":[self.r]},chosen)
                req=client.return_value.open.call_args.args[0]
                self.assertIn("%7CDining%7C22.60",req.full_url)
                self.assertEqual(req.get_method(),"POST")
        common.set_state(self.c,"mqtt_connected","0")
        with patch.object(room_feed,"post",return_value=[[SENSOR,22.3,"°C",time.time()]]):
            self.assertEqual(room_feed.read(self.cfg,[self.r])["dining"][0],22.3)

    def test_freshness_and_priority(self):
        now=time.time()
        for raw in [b'{"temperature":23}',b'{"temperature":23,"last_seen":1000}']:
            z.ingest(self.c,self.map,"Dining",raw,True,now)
        self.assertFalse(z.snapshot(self.cfg)[SENSOR]["data"])
        z.ingest(self.c,self.map,"Dining",b'{"temperature":22}',False,now)
        z.ingest(self.c,self.map,"Dining",b'{"temperature":24}',False,now-30)
        self.r["ha"].insert(0,"sensor.priority")
        with patch.object(room_feed,"post",return_value=[["sensor.priority",21,"°C",now]]):
            self.assertEqual(room_feed.read(self.cfg,[self.r])["dining"][0],21)
        with patch.object(z.time,"time",return_value=now+3601):
            self.assertFalse(z.snapshot(self.cfg)[SENSOR]["data"])
        self.assertFalse(z.snapshot(dict(self.cfg,MQTT_HOST="different")))

    def test_valve_read_and_dashboard_without_ha(self):
        z.ingest(self.c,self.map,"Office",b'{"current_heating_setpoint":22,"system_mode":"heat"}',False,time.time())
        with patch.object(noc_radiatory,"_request",side_effect=AssertionError), \
                patch.object(valves,"ha_inventory",side_effect=OSError):
            self.assertEqual(noc_radiatory._read(self.cfg,VALVE),(22,"heat"))
            self.assertEqual(valves.inventory(self.cfg)[VALVE]["target"],22)
            self.assertTrue(noc_radiatory._confirmed(self.cfg,VALVE,22))

    def test_both_valve_types_and_non_retained_write(self):
        for key in z.SETPOINTS:
            dev=device(key)
            self.map=z.match([(VALVE,"zigbee2mqtt_"+MAC)],[dev])
            self.save()
            z.ingest(self.c,self.map,"Office",json.dumps({key:23,"system_mode":"heat"}),False,time.time())
            sock=Socket()
            with patch.object(z,"connect",return_value=sock),patch.object(z,"devices",return_value=[dev]), \
                    patch.object(contacts_mqtt,"read_packet",return_value=(4,0,b"\0\2")):
                noc_radiatory._write(self.cfg,VALVE,22.5)
                self.assertEqual(len(sock.packets),1)
                self.assertEqual(sock.packets[0][0],0x32)
                self.assertIn(b"zigbee2mqtt/Office/set",sock.packets[0])
                self.assertTrue(sock.packets[0].endswith(json.dumps({key:22.5}).encode()))
                dev["ieee_address"]="0x0000000000000009"
                with self.assertRaises(ValueError):
                    z.command(self.cfg,VALVE,"temperature",22)
                self.assertEqual(len(sock.packets),1)

    def test_no_double_write(self):
        z.ingest(self.c,self.map,"Office",b'{"current_heating_setpoint":23,"system_mode":"heat"}',False,time.time())
        self.assertFalse(z.command(dict(self.cfg,DRY_RUN="1"),VALVE,"temperature",22))
        with patch.object(z,"connect",return_value=Socket()),patch.object(z,"devices",return_value=[device()]), \
                patch.object(contacts_mqtt,"read_packet",side_effect=TimeoutError), \
                patch.object(noc_radiatory,"_request") as ha:
            with self.assertRaises(TimeoutError):
                noc_radiatory._write(self.cfg,VALVE,22)
            ha.assert_not_called()


if __name__=="__main__":
    unittest.main()

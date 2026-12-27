"""Read-only underfloor and mixed emitter diagnostics."""
from datetime import datetime, timezone

def _get(d,*path):
    for k in path:
        if not isinstance(d,dict): return None
        d=d.get(k)
    return d

def _num(v):
    try:
        n=float(v); return n if -100<n<200 else None
    except (TypeError,ValueError): return None

def _state(states,entity):
    if not entity:return None
    x=states.get(entity,{})
    value = _num(x.get('state') if isinstance(x,dict) else x)
    if value is not None and isinstance(x, dict):
        unit = x.get('attributes', {}).get('unit_of_measurement', '')
        if unit == '°F':
            return round((value - 32) / 1.8, 2)
        if unit == 'm³/h':
            return round(value * 1000 / 60, 2)
        if unit and unit.lower() not in ('°c', '%', 'l/min'):
            return None
    return value

def _samples(cfg,entity,start,end):
    if not entity or not cfg or not cfg.get('TC_DB'):return []
    try:
        import common
        return [(float(t),float(v)) for t,v in common.tcq(cfg,'SELECT ts,value FROM samples WHERE entity=? AND ts>=? AND ts<? ORDER BY ts',(entity,start,end)) if v is not None]
    except Exception:return []

def _rate(samples):
    if len(samples)<2:return None
    span=(samples[-1][0]-samples[0][0])/3600
    return round((samples[-1][1]-samples[0][1])/span,3) if span>=.25 else None

def report(cfg,c,now,p,states):
    p=p or {}; house=p.get('house',{}); zonespec=p.get('zones',p.get('izby',[]))
    mapped = {z['room']: z for z in house.get('zones', [])}
    zonespec = [dict(z, **mapped.get(z.get('kluc'), {})) for z in zonespec]
    import common
    emit=str(p.get('emitters',p.get('zariadenie',{}).get('kurenie','unknown'))).lower()
    floor=any(x in emit for x in ('floor','podlah','both','mixed','kombin'))
    end=float(now) if isinstance(now,(int,float)) else (now.timestamp() if hasattr(now,'timestamp') else datetime.now(timezone.utc).timestamp())
    supply_ent=_get(house,'sensors','supply') or _get(p,'esp','entity','tw2')
    return_ent=_get(house,'sensors','return') or _get(p,'esp','entity','tw1')
    flow_ent=_get(house,'sensors','flow') or _get(p,'esp','entity','flow')
    supply=_state(states,supply_ent); ret=_state(states,return_ent); flow=_state(states,flow_ent)
    max_supply=_num(house.get('max_supply_c',p.get('max_supply_c'))); min_flow=_num(house.get('min_flow_l_min',p.get('min_flow_l_min')))
    zones=[]; total=0
    for z in zonespec:
        sensor=_get(z,'sensors','temperature') or ((z.get('ha') or [None])[0])
        temp = _state(states, sensor)
        hist = _samples(cfg, common.S.get(z.get('kluc')) or sensor, end-48*3600, end)
        if temp is None and hist and 0 <= end - hist[-1][0] <= 900:
            temp = hist[-1][1]
        total += len(hist)
        rate = _rate(hist)
        zones.append({'key':z.get('key',z.get('kluc')),'name':z.get('name',z.get('nazov')),'temperature_c':temp,
          'floor_c':_state(states,_get(z,'sensors','floor_probe') or _get(z,'sensors','floor')),'humidity_pct':_state(states,_get(z,'sensors','humidity')),
          'heating_rate_c_per_hour':rate if rate and rate>0 else None,'cooling_rate_c_per_hour':rate if rate and rate<0 else None,
          'response_lag_minutes':None,'minimum_c':z.get('minimum_c',z.get('min')),'status':'ok' if temp is not None else 'no_temperature'})
    advice={'en':[],'sk':[]}
    if floor:
        advice['en'].append('Floor heating has high thermal inertia. Change targets gradually and allow several hours for response.')
        advice['sk'].append('Podlahové kúrenie má veľkú tepelnú zotrvačnosť. Ciele meňte postupne a počkajte niekoľko hodín na odozvu.')
    if supply is not None and max_supply is not None and supply>max_supply:
        advice['en'].append(f'Supply temperature exceeds configured limit {max_supply:g} °C. Check the mixing circuit.')
        advice['sk'].append(f'Teplota prívodu prekračuje nastavený limit {max_supply:g} °C. Skontrolujte zmiešavací okruh.')
    if flow is not None and min_flow is not None and flow<min_flow:
        advice['en'].append(f'Flow is below configured minimum {min_flow:g} L/min. Check circulation and sensor.')
        advice['sk'].append(f'Prietok je pod nastaveným minimom {min_flow:g} l/min. Skontrolujte obeh a snímač.')
    return {'system_type':emit,'floor_or_mixed':floor,'zones':zones,'water_supply_c':supply,'water_return_c':ret,'flow_l_min':flow,
      'sunlight_forecast':None,'learning':{'status':'learned' if total else 'insufficient_history','sample_count':total,'window_hours':48},'advice':advice}

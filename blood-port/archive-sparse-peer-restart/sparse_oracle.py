#!/usr/bin/env python3
"""Independent original sparse first wave, fresh route epoch, physical object and mixed receipt."""
from pathlib import Path
import argparse,hashlib,json,runpy,sys,struct,shutil,subprocess
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;S=P/'archive-parallel-peer-scheduler';F=P/'archive-peer-failover-source-only';A=P/'archive-live-dynamic-receiver';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda b:hashlib.sha256(b).digest();hx=bytes.fromhex;le=lambda n,w=8:n.to_bytes(w,'little')
def build():
 prior=runpy.run_path(str(S/'schedule_oracle.py'),run_name='frozen_parallel_oracle');d,q,plans=prior['build']();assert d==json.loads((S/'ORACLE.json').read_text());source=prior['source'];env=prior['env'];hf=prior['hf'];parse=prior['parse']
 addr,_=runpy.run_path(str(F/'failover_oracle.py'),run_name='exact_discovery_oracle')['build']();assert addr==json.loads((F/'ORACLE.json').read_text())
 j=json.loads((A/'FIXTURES.json').read_text());ids=[];bodies=[]
 for e in j['cases'][0]['events']:
  if e['field']==10:
   raw=parse(hx(e['wire_hex']))[-1];assert len(raw)%36==0
   for i in range(0,len(raw),36):assert raw[i:i+4]==b'\x0a\x22\x0a\x20';ids.append(raw[i+4:i+36])
  if e['field']==2:bodies.append(parse(hx(e['wire_hex']))[-1])
 assert len(ids)==len(bodies)==108
 seed_events=q[0]+q[1]+plans[0]['events'][:13];assert len(seed_events)==61 and [e['peer']for e in seed_events[-11:]]==[1]*8+[0]*3
 def ev(peer,direction,wire):
  f,ri,rs,_=parse(wire);return dict(peer=peer,direction=direction,field=f,request_id=ri,response_id=rs,wire_bytes=len(wire),wire_sha256=sha(wire),wire_hex=wire.hex())
 def fresh(mode):
  events=[];logs=[];server=[[],[]];active={};closed=[(1,803,8,16,16,1),(0,802,0,8,3,2)];accepted=set(range(3))|set(range(8,16));order=3;offset=16;route=850;retry=(3,8);error=None
  def issue(peer):
   nonlocal retry,offset,route
   if retry is not None:start,end=retry;retry=None
   elif offset<len(ids):start,end=offset,min(offset+8,len(ids));offset=end
   else:return None
   t=(peer,route,start,end);route+=1;active[peer]=t;w=env(10,b''.join(hf(1,x)for x in ids[start:end]),req=t[1]);e=ev(peer,'send',w);events.append(e);server[peer].append(e);logs.append(f'SCHED ISSUE peer={peer} route={t[1]} start={start} end={end} active={len(active)} ordered={order}')
   normal=[ev(peer,'recv',env(2,bodies[i],res=t[1]))for i in range(start,end)]
   if mode=='stale-epoch'and peer==1 and t[1]==851:normal=[ev(peer,'recv',env(2,bodies[start],res=803))]
   server[peer]+=normal;return t,normal
  def drain(item):
   nonlocal order,error
   if item is None:return
   (peer,r,start,end),rows=item
   for n,e in enumerate(rows):
    events.append(e);i=start+n
    if mode=='stale-epoch'and peer==1 and r==851:
     error='Stale';logs.append(f'SCHED REFUSE peer=1 responseRoute=803 expectedRoute=851 reason=Stale accepted={len(accepted)} ordered={order}');return
    assert i not in accepted;accepted.add(i)
    while order in accepted:order+=1
   assert len(rows)==end-start;del active[peer];closed.append((peer,r,start,end,end,1));logs.append(f'SCHED COMPLETE peer={peer} route={r} accepted={len(accepted)} ordered={order} active={len(active)}')
  for _ in range(16):
   if order==108:break
   a=issue(0);b=issue(1);assert a or b;drain(b)
   if error:break
   drain(a)
  if not error:assert order==len(accepted)==108 and len(closed)==15 and not active
  return dict(mode=mode,accepted=len(accepted),ordered=order,complete=not error,error=error,closed=closed,events=events,server=server,transition_logs=logs)
 fresh_plans=[fresh('full'),fresh('stale-epoch')];assert [x['accepted']for x in fresh_plans]==[108,11]and [x['ordered']for x in fresh_plans]==[108,3]
 pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
 for rows in [seed_events]+[x for p in fresh_plans for x in [p['events'],*p['server']]]:
  for e in rows:subprocess.check_output([pro,f'-I{U/"protocol/p2p/proto"}','--decode=protowire.KaspadMessage','messages.proto'],input=hx(e['wire_hex']))
 def strip(e):return {k:v for k,v in e.items()if k!='wire_hex'}
 summary=dict(scope='Original public archive sparse seed and new route epoch, two independent source qualification grammars; comparison only',prior_parallel_oracle_sha256=sha((S/'ORACLE.json').read_bytes()),prior_discovery_oracle_sha256=sha((F/'ORACLE.json').read_bytes()),source_sha=j['source_sha'],expected=j['expected'],recorded_indices=[0,1,2,*range(8,16)],initial_ordered=3,prior_routes=[802,803],fresh_epoch=850,seed_events=[strip(e)for e in seed_events],fresh_plans=[dict({k:v for k,v in p.items()if k not in('events','server')},events=[strip(e)for e in p['events']],server=[[strip(e)for e in x]for x in p['server']])for p in fresh_plans],physical_files=2)
 return json.loads(json.dumps(summary)),q,seed_events,fresh_plans,addr,env,[q[p]+plans[0]["server"][p][:9]for p in range(2)],parse

def pack_object(s,seed,disc_nonce,nonces,response,events):
 b=b'KBDSPJ01'+hx(s['source_sha'])+le(seed,2)+le(10,4)+le(disc_nonce)+le(len(response),4)+response
 for role,nonce in enumerate(nonces):b+=bytes([232+role])*16+le(nonce)
 b+=le(len(events),4)
 for e in events:
  w=hx(e['wire_hex']);b+=bytes([e['peer'],e['direction']=='recv'])+le(len(w),4)+w
 return b+h(b)
def pointer(pin):
 b=b'KBDSPP01'+hx(pin);return b+h(b)
def route_pin(s,p,pin,nonces):
 b=b'KBDSPR01'+hx(pin)+hx(s['expected']['graph'])
 for role,nonce in enumerate(nonces):b+=bytes([232+role])*16+le(nonce)
 b+=le(len(p['closed']))+b''.join(b''.join(le(v)for v in x[:5])+bytes([x[5]])for x in p['closed']);return sha(b)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');o=a.parse_args();d,*_=build();f=D/'ORACLE.json';s=json.dumps(d,indent=2)+'\n'
 if o.write:f.write_text(s)
 else:assert f.read_text()==s
 print('Independent original61 sparse observations, 11 recorded/3 ordered; fresh epoch850 exact missing97',flush=True)

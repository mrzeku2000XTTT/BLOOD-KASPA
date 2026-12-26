#!/usr/bin/env python3
"""Independent original public archive/protobuf schedule oracle; no capture inputs from new run."""
from pathlib import Path
import argparse,hashlib,json,runpy,sys,shutil,subprocess,struct
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;A=P/'archive-live-dynamic-receiver';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex;le=lambda n:struct.pack('<Q',n)
source=runpy.run_path(str(A/'generate.py'),run_name='original_archive_oracle');env=source['env'];hf=source['hf'];parse=runpy.run_path(str(P/'archive-live-on-demand-peer/verify_live.py'),run_name='envelope')['envelope']
def build():
 j,local,pin=source['generate']();assert j==json.loads((A/'FIXTURES.json').read_text())and pin==(A/'receiver/pins.blood').read_text();old=j['cases'][0]['events'];head=old[:next(i for i,e in enumerate(old)if e['field']==10)];ids=[];bodies=[]
 for e in old:
  if e['field']==10:
   raw=parse(hx(e['wire_hex']))[-1];assert len(raw)%36==0
   for i in range(0,len(raw),36):assert raw[i:i+4]==b'\x0a\x22\x0a\x20';ids.append(raw[i+4:i+36])
  if e['field']==2:bodies.append(parse(hx(e['wire_hex']))[-1])
 assert len(ids)==len(set(ids))==len(bodies)==108
 def ev(peer,direction,wire):
  f,ri,rs,_=parse(wire);return dict(peer=peer,direction=direction,field=f,request_id=ri,response_id=rs,wire_bytes=len(wire),wire_sha256=sha(wire),wire_hex=wire.hex())
 qualify=[[ev(peer,e['direction'],hx(e['wire_hex']))for e in head]for peer in range(2)]
 def simulate(mode):
  events=[];logs=[];server=[[],[]];active={};closed=[];accepted=set();order=0;offset=0;route=802;retry=None;enabled=[True,True];error=None
  # chronology records per-source request and full producer responses. On a
  # negative the peer may have additional queued-but-unread valid responses.
  def issue(peer):
   nonlocal offset,route,retry
   if not enabled[peer]:return None
   if retry is not None:start,end=retry;retry=None
   elif offset<len(ids):start,end=offset,min(offset+8,len(ids));offset=end
   else:return None
   t=(peer,route,start,end);route+=1;active[peer]=t;w=env(10,b''.join(hf(1,x)for x in ids[start:end]),req=t[1]);e=ev(peer,'send',w);events.append(e);server[peer].append(e);logs.append(f'SCHED ISSUE peer={peer} route={t[1]} start={start} end={end} active={len(active)} ordered={order}')
   normal=[ev(peer,'recv',env(2,bodies[i],res=t[1]))for i in range(start,end)]
   if mode=='retry' and peer==0 and t[1]==802:normal=normal[:3]
   if mode=='duplicate' and peer==1 and t[1]==803:normal=[normal[0],normal[0]]
   if mode=='stale' and peer==1 and t[1]==805:normal=[ev(peer,'recv',env(2,bodies[start],res=803))]
   if mode=='wrong-peer' and peer==1 and t[1]==803:normal=[ev(peer,'recv',env(2,bodies[start],res=802))]
   server[peer]+=normal;return t,normal
  def drain(item):
   nonlocal order,retry,error
   if item is None:return
   t,rows=item;peer,r,start,end=t
   for n,e in enumerate(rows):
    events.append(e);i=start+n
    err='Duplicate'if mode=='duplicate' and peer==1 and r==803 and n==1 else 'Stale'if mode=='stale' and peer==1 and r==805 else 'WrongPeer'if mode=='wrong-peer'and peer==1 and r==803 else None
    if err:
     error=err;logs.append(f'SCHED REFUSE peer={peer} responseRoute={e["response_id"]} expectedRoute={r} reason={err} accepted={len(accepted)} ordered={order}');return
    assert i not in accepted;accepted.add(i)
    while order in accepted:order+=1
   del active[peer]
   if len(rows)<end-start:
    assert mode=='retry' and peer==0 and len(rows)==3;nexti=start+len(rows);closed.append((peer,r,start,end,nexti,0));retry=(nexti,end);enabled[peer]=False;logs.append(f'SCHED RETIRE peer=0 route={r} missingStart={nexti} missingEnd={end} accepted={len(accepted)} ordered={order} retryPeer=1')
   else:closed.append((peer,r,start,end,end,1));logs.append(f'SCHED COMPLETE peer={peer} route={r} accepted={len(accepted)} ordered={order} active={len(active)}')
  for _ in range(16):
   if order==108:break
   a=issue(0);b=issue(1);assert a or b;drain(b)
   if error:break
   drain(a)
   if error:break
  complete=not error;pin=None
  if complete:
   assert order==len(accepted)==108 and not active and retry is None
   k=('full','retry','duplicate','stale','wrong-peer').index(mode);pin=sha(b'KBDPAR01'+hx(j['expected']['graph'])+bytes([232])*16+le(594+k)+bytes([233])*16+le(694+k)+le(len(closed))+b''.join(b''.join(le(x)for x in t[:5])+bytes([t[5]])for t in closed));assert len(closed)==(15 if mode=='retry'else 14)
  return dict(mode=mode,accepted=len(accepted),ordered=order,complete=complete,error=error,route_pin=pin,retired_tickets=closed,route_count=len(closed)if complete else None,events=events,server=server,transition_logs=logs)
 plans=[simulate(m)for m in ('full','retry','duplicate','stale','wrong-peer')];assert [x['accepted']for x in plans]==[108,108,1,16,0] and [x['ordered']for x in plans]==[108,108,0,16,0]
 pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
 for rows in qualify+[x for p in plans for x in [p['events'],*p['server']]]:
  for e in rows:subprocess.check_output([pro,f'-I{U/"protocol/p2p/proto"}','--decode=protowire.KaspadMessage','messages.proto'],input=hx(e['wire_hex']))
 def strip(e):return {k:v for k,v in e.items()if k!='wire_hex'}
 summary=dict(scope='Independent original 108-body canonical graph and exact peer-scoped scheduling oracle, not actual capture',source_sha=j['source_sha'],expected=j['expected'],body_order=j['body_order'],qualification=[[strip(e)for e in x]for x in qualify],plans=[dict({k:v for k,v in p.items()if k not in('events','server')},events=[strip(e)for e in p['events']],server=[[strip(e)for e in x]for x in p['server']])for p in plans])
 return json.loads(json.dumps(summary)),qualify,plans
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');o=a.parse_args();d,*_=build();f=D/'ORACLE.json';s=json.dumps(d,indent=2)+'\n'
 if o.write:f.write_text(s)
 else:assert f.read_text()==s
 print('Independent original108 canonical bodies; exact disjoint full/retry and duplicate/stale/wrong-peer route oracle',flush=True)

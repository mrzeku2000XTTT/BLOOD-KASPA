#!/usr/bin/env python3
"""Independent retry oracle: existing original canonical and official protoc
witnesses are comparison data only. Native requester receives local211 only."""
from pathlib import Path
import argparse,hashlib,json,runpy,sys,subprocess,shutil
from materialize import compressed,load
D=Path(__file__).resolve().parent;P=D.parent;L=P/'archive-live-dynamic-receiver';SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
oracle=runpy.run_path(str(L/'generate.py'),run_name='previous_independent_oracle');env=oracle['env'];hf=oracle['hf']
parse=runpy.run_path(str(P/'archive-live-on-demand-peer/verify_live.py'),run_name='independent_envelope')['envelope']
def generate():
 j,local,pin=oracle['generate']();assert j==json.loads((L/'FIXTURES.json').read_text());assert pin==(L/'receiver/pins.blood').read_text()
 previous=json.loads((L/'ACTUAL-DYNAMIC.json').read_text())['cases'][0]['events'];old=j['cases'][0]['events'];assert len(previous)==len(old) and all(all(x[k]==v for k,v in y.items()if k!='count')for x,y in zip(previous,old))
 head=old[:next(i for i,e in enumerate(old)if e['field']==10)];bodies=[(e,parse(bytes.fromhex(e['wire_hex']))[-1])for e in old if e['field']==2]
 hids=[x for e in old if e['field']==10 for x in [parse(bytes.fromhex(e['wire_hex']))[-1]]]
 ids=[]
 for x in hids:
  assert len(x)%36==0
  for i in range(0,len(x),36):
   assert x[i:i+4]==b'\x0a\x22\x0a\x20';ids.append(x[i+4:i+36])
 assert len(ids)==len(bodies)==108 and len(set(ids))==108
 def ev(direction,f,b,req=0,res=0,count=0):
  w=env(f,b,req=req,res=res);return dict(direction=direction,field=f,request_id=req,response_id=res,count=count,wire_sha256=sha(w),wire_bytes=len(w),wire_hex=w.hex())
 def negotiate(r):
  out=[]
  for e in head:
   f=e['field'];b=parse(bytes.fromhex(e['wire_hex']))[-1];out.append(ev(e['direction'],f,b,req=r if f==46 else 0,res=r if f==5 else 0,count=e['count']))
  return out
 def attempt(pos,route,fault):
  ne=negotiate(route);route+=1;start=pos;end=108;interrupted=fault=='interrupt'
  while pos<end:
   last=min(pos+8,end);ne.append(ev('send',10,b''.join(hf(1,x)for x in ids[pos:last]),req=route));sent_route=route;route+=1
   while pos<last:
    e,b=bodies[pos]
    if fault=='stale-route':
     ne.append(ev('recv',2,b,res=sent_route-2,count=e['count']));return ne,pos,route
    if fault=='duplicate-body':
     dup,raw=bodies[start-1];ne.append(ev('recv',2,raw,res=sent_route,count=dup['count']));return ne,pos,route
    ne.append(ev('recv',2,b,res=sent_route,count=e['count']));pos+=1
    if interrupted and pos-start==11:return ne,pos,route
  return ne,pos,route
 cases=[]
 for name,fault in [('full','none'),('stale-route','stale-route'),('duplicate-body','duplicate-body'),('exhausted','interrupt')]:
  a,idx,r=attempt(0,801,'interrupt');assert idx==11 and r==804
  b,pos,next_route=attempt(idx,r,fault);assert pos=={'full':108,'stale-route':11,'duplicate-body':11,'exhausted':22}[name]
  cases.append(dict(mode=name,retained=pos,attempts=[dict(events=a,status='Unavailable',retained=11,next_route=r),dict(events=b,status={'none':'Ok','interrupt':'Unavailable','stale-route':'BodyRoute','duplicate-body':'Body'}[fault],retained=pos,next_route=next_route)]))
 p=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert p
 for case in cases:
  for attempt in case['attempts']:
   for e in attempt['events']:subprocess.check_output([p,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=bytes.fromhex(e['wire_hex']))
 expected=dict(j['expected'],batches=15);assert sum(e['field']==10 for a in cases[0]['attempts']for e in a['events'])==15
 return dict(scope='Independent original source retained prefix/route retry oracle; no future responses to native client',prior_actual_capture_sha256=sha((P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes()),prior_dynamic_capture_sha256=sha((L/'ACTUAL-DYNAMIC.json').read_bytes()),source_sha=j['source_sha'],local_count=j['local_count'],local_tip=j['local_tip'],local_root=j['local_root'],local_sequence=j['local_sequence'],expected=expected,known_echo=j['known_echo'],unavailable_nonancestor_row=j['unavailable_nonancestor_row'],cases=cases),local
def main():
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);a.add_argument('--write',action='store_true');o=a.parse_args();j,local=generate();f=D/'FIXTURES.json.gz.b64';s=json.dumps(j,indent=2)+'\n'
 if o.write:f.write_bytes(compressed(s.encode()))
 else:assert load("FIXTURES")==s.encode()
 if o.emit:o.emit.mkdir(parents=True,exist_ok=True);(o.emit/'local-prefix.bin').write_bytes(local)
 print('Exact original 108 bodies; four dual-connection independently rerouted fixture cases, full retained11/resume97, actual source local211 only',flush=True)
if __name__=='__main__':main()

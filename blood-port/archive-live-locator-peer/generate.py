#!/usr/bin/env python3
"""Independent pinned original source locator oracle; only request bytes and response SHA/count to requester."""
from pathlib import Path
import argparse,gzip,hashlib,json,sys,shutil,subprocess,runpy,struct
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;SCHEMA=U/'protocol/p2p/proto';sys.dont_write_bytecode=True
old=runpy.run_path(str(P/'archive-live-on-demand-peer/generate.py'),run_name='prior_archive');smt=old['smt'];env=old['env'];hf=old['hf'];sha=lambda b:hashlib.sha256(b).hexdigest();h=bytes.fromhex;AP=old['AP']
def generate():
 source,_=old['generate']();assert json.loads((P/'archive-live-on-demand-peer/FIXTURES.json').read_text())==source
 p=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert p
 with gzip.open(AP,'rt')as f:cfg=json.loads(next(f));rows=[json.loads(next(f))for _ in range(321)]
 assert cfg['skip_proof_of_work'];hs=[x['header']for x in rows];ids=[h(x['hash'])for x in hs];ix={x:i for i,x in enumerate(ids)};sp=[ix[h(x['parentsByLevel'][0][0])]if x['parentsByLevel']else None for x in hs];score=[x['blueScore']for x in hs];eligible=set(source['full_rows'])|{206}
 path=[320];cur=320
 while cur!=206:cur=sp[cur];path.append(cur)
 path.reverse();assert len(path)==42
 def chain(row):
  if row not in eligible:return None
  c=[row];x=row
  while x!=206:
   y=sp[x]
   if y not in eligible or y is None or y>=x:return None
   c.append(y);x=y
  return c
 def score_locator(row,limit):
  c=chain(row);assert c is not None;out=[];i=0;step=1
  while True:
   out.append(c[i])
   if (limit and len(out)==limit)or c[i]==206:break
   target=max(score[206],score[c[i]]-step)
   while i+1<len(c)and score[c[i+1]]>=target:i+=1
   step*=2
  return out
 def selected(lo,hi):
  lo=206 if lo is None else lo;hi=320 if hi is None else hi;assert lo in eligible and hi in eligible
  if lo==hi:return [lo]
  if lo not in path or hi not in path:return []
  low=path.index(lo);i=path.index(hi);assert low<=i;step=1;out=[]
  while i>low:out.append(path[i]);i-=step;step*=2
  return out+[lo]
 assert score_locator(320,0)==[320,320,320,316,312,296,265,206]and score_locator(313,3)==[313,313,312]and chain(212)is None and chain(219)==[219,215,213,211,206]
 def ev(direction,field,raw,req=0,res=0,count=0):return dict(direction=direction,field=field,request_id=req,response_id=res,count=count,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex())
 def proto(kind,text):return smt.pack(kind,text,p)
 def bh(x):return 'bytes:'+smt.quote(x)
 def sreq(id,limit,route):return ev('send',46,env(46,proto('RequestBlockLocatorMessage','highHash {'+bh(id)+'} limit:'+str(limit)),req=route),req=route)
 def ireq(lo,hi,route=0):
  text=' '.join(k+' {'+bh(v)+'}'for k,v in [('lowHash',lo),('highHash',hi)]if v is not None);return ev('send',53,env(53,proto('RequestIBDChainBlockLocatorMessage',text),req=route),req=route)
 def reply(rows,field,route):
  kind,fn=('BlockLocatorMessage','hashes')if field==5 else ('IbdChainBlockLocatorMessage','blockLocatorHashes');payload=proto(kind,' '.join(fn+' {'+bh(ids[x])+'}'for x in rows));assert payload==b''.join(hf(1,ids[x])for x in rows);return ev('recv',field,env(field,payload,res=route),res=route,count=len(rows))
 pos=[];scores=[];selected_rows=[]
 for row,limit,route in [(320,0,801),(320,2,802),(313,3,803),(219,0,804),(206,1,805)]:
  rr=score_locator(row,limit);scores.append(dict(high=row,limit=limit,route=route,rows=rr,blue_scores=[score[x]for x in rr],repeated=len(rr)-len(set(rr))));pos.extend([sreq(ids[row],limit,route),reply(rr,5,route)])
 for lo,hi,route in [(None,None,0),(313,320,0),(None,313,0),(313,None,0),(212,212,0),(212,320,0),(313,320,806)]:
  rr=selected(lo,hi);selected_rows.append(dict(low=lo,high=hi,route=route,rows=rr,reset=(rr==[])));pos.extend([ireq(None if lo is None else ids[lo],None if hi is None else ids[hi],route),reply(rr,54,route)])
 original=json.loads((P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json').read_text())['events'];assert all(pos[10][k]==original[320][k]for k in original[320])and all(pos[11][k]==original[321][k]for k in original[321])
 prior=source['cases'][0]['events'];hdr=prior[12:16];assert [x['field']for x in hdr]==[45,41,42,43];pos.extend(hdr)
 block=[x for x in prior if x['direction']=='recv'and x['field']==2][2];decoder=runpy.run_path(str(P/'archive-live-on-demand-peer/verify_live.py'),run_name='prior_decoder')['envelope'];_,_,_,payload=decoder(h(block['wire_hex']))
 pos.append(ev('send',10,env(10,hf(1,ids[320]),req=807),req=807));pos.append(ev('recv',2,env(2,payload,res=807),res=807,count=block['count']))
 repeat=[sreq(ids[320],1,801),reply([320],5,801),sreq(ids[313],1,801)]
 cases=[('locator-positive-chain-and-branch',0,pos),('unknown-score-high',3,[sreq(b'\xff'*32,1,801)]),('off-pruning-selected-chain',3,[sreq(ids[212],1,801)]),('limit-over-cap',8,[sreq(ids[320],513,801)]),('zero-score-route',3,[sreq(ids[320],1,0)]),('repeated-route',3,repeat),('reverse-selected-bounds',3,[ireq(ids[320],ids[313])]),('unknown-selected-endpoint',3,[ireq(ids[206],b'\xff'*32)]),('duplicate-selected-bound',3,[ev('send',53,env(53,hf(1,ids[206])+hf(1,ids[213])))]),('locator-during-header-phase',3,[hdr[0],hdr[1],sreq(ids[320],1,801)]),('unsupported-discovery',12,[ev('send',6,env(6))])]
 plans={};detail=[]
 for name,status,events in cases:
  recipe=b'KBAODP01'+bytes([status])+struct.pack('<H',len(events))
  for e in events:
   raw=h(e['wire_hex']);subprocess.check_output([p,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
   if e['direction']=='send':recipe+=b'\0'+struct.pack('<I',len(raw))+raw
   else:recipe+=b'\1'+struct.pack('<IIH',e['field'],e['response_id'],e['count'])+h(e['wire_sha256'])
  assert sum(x['direction']=='send'for x in events)<=24;plans[name]=recipe;detail.append(dict(name=name,status=status,plan_sha256=sha(recipe),events=events))
 return dict(scope='Original archived selected parent and blue score locator independent Rust reference, no current/public',archive_sha256=sha(AP.read_bytes()),prior_capture_sha256=sha((P/'archive-live-on-demand-peer/ACTUAL-ON-DEMAND.json').read_bytes()),prior_actual_capture_sha256=source['prior_actual_capture_sha256'],path=path,score_locators=scores,selected_locators=selected_rows,positive_requests=sum(x['direction']=='send'for x in pos),positive_responses=sum(x['direction']=='recv'for x in pos),positive_headers=6,positive_blocks=1,cases=detail),plans

def main():
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);a.add_argument('--write',action='store_true');o=a.parse_args();j,p=generate();text=json.dumps(j,indent=2)+'\n';f=D/'FIXTURES.json'
 if o.write:f.write_text(text)
 else:assert f.read_text()==text
 if o.emit:o.emit.mkdir(parents=True,exist_ok=True);[(o.emit/(k+'.plan')).write_bytes(v)for k,v in p.items()]
 print('Independent original selected chain 42, 5 score locators and 7 selected locators, 11 intended sessions; score gaps repeat hash and reset empty distinct',flush=True)
if __name__=='__main__':main()

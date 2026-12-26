#!/usr/bin/env python3
"""Independent bounded branch/trace oracle over original header geometry.
No local status, current accepted history, peer, or store is authenticated here."""
from pathlib import Path
import hashlib,gzip,json,struct,argparse,subprocess
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
MAX=(1<<64)-1
sat=lambda n:min(MAX,max(n,0))
UNKNOWN=65535
source=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert sha(source.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
with gzip.open(source,'rt')as f:
 cfg=json.loads(next(f)); hs=[json.loads(next(f))['header'] for _ in range(1200)]
ix={h['hash']:i for i,h in enumerate(hs)}
parents=[max([ix[z] for z in h['parentsByLevel'][0]],key=lambda i:(int(hs[i]['blueWork'],16),hs[i]['hash'])) if h['parentsByLevel']else UNKNOWN for h in hs]
actual=P/'tn10-header-bundle-context/public-header-bundle.json.gz'
assert sha(actual.read_bytes())=='6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac'
current=json.load(gzip.open(actual,'rt'))['rows'][31]
prior=json.loads((P/'tn10-current-pruning-predecessor-contract/FIXTURES.json').read_text())['cases'][0]
assert current['id']==prior['relay_id'];c=current['header']
for k,r in [('blueScore','relay_score'),('daaScore','relay_daa')]:assert int(c[k])==prior[r]
assert int(c['blueWork'],16)==int(prior['relay_work_be'],16)
# Configured genesis alone; never construct a selected-parent path to live-observed relay.
g=1200;relay=1201;unknown_point=1202
hs.extend([dict(hash='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370',blueScore=0,blueWork='0',daaScore=0,timestamp=0x17c5f62fbb6),dict(hash=current['id'],**{k:c[k]for k in ('blueScore','blueWork','daaScore','timestamp')})])
parents.extend([UNKNOWN,UNKNOWN])
def anc(a,b):
 while b!=UNKNOWN:
  if a==b:return True
  b=parents[b]if b<len(parents)else UNKNOWN
 return False
def n(i,k):return int(hs[i][k],16)if k=='blueWork'else int(hs[i][k])
cases=[]
def add(label,**kw):
 base=dict(known=602,local=206,peer=206,sink=657,peer_sink=855,relay=1052,hst=657,fp=402,history=[0,206],flags=[1,1,1],body=3,target=2,v11=1,now=n(1052,'timestamp'),created=n(206,'timestamp'),p=450,f=200000,t=1000,fail=0,orphan=0,wrong=0)
 base.update(kw);base.update(id=len(cases),label=label);cases.append(base)
from itertools import product
for flags in product(range(3),repeat=3):add('aligned_flags_'+''.join(map(str,flags)),flags=list(flags))
for flags in ([1,1,1],[1,1,0],[0,1,1],[0,0,1],[2,2,2]):add('lagging_'+str(flags),local=402,peer=206,history=[0,206,402],flags=flags)
for b in range(6): add('leading_body_status_'+str(b),peer=402,body=b)
add('leading_unstable_with_body',peer=402,flags=[0,1,1],body=3)
add('unknown_peer_point',peer=212)
add('known_finality_conflict',local=256,known=257,peer=257)
for target in range(6):add('actual_header_tail_presence_'+str(target),target=target)
actual_current=dict(known=UNKNOWN,local=g,peer=unknown_point,sink=g,peer_sink=relay,relay=relay,hst=g,fp=g,history=[g],body=0,target=0,now=prior['clock_ms'],created=prior['clock_ms']-1000,p=1080000,f=43200000,t=100)
add('current32_no_known_model_header_missing',**actual_current)
for label,over in [('conditional_proof_v10',dict(v11=0)),('conditional_proof_callbacks',dict(target=2)),('conditional_proof_wrong_stage',dict(target=2,wrong=1)),('current32_mature_genesis',dict(created=n(g,'timestamp')))]:
 add(label,**(actual_current|over))
for fail in [1,41,30,32,42,43,20,22,50,51]:add('proof_callback_failure_'+str(fail),**(actual_current|dict(target=2,fail=fail)))
for fail in [1,10,20,22,30,32,50,51]:add('aligned_recovery_failure_'+str(fail),flags=[0,0,0],fail=fail)
for fail in [30,32,46,42,10,20,22,50,51]:add('catchup_failure_'+str(fail),peer=402,body=2,fail=fail)
add('orphan_failure_nonfatal',orphan=1)
# Current finality/DAA recency controls with real original archive scores/times;
# modeled local clock/start date, sufficient higher original header.
base=dict(known=UNKNOWN,local=206,peer=602,sink=657,peer_sink=1052,relay=1199,hst=206,fp=206,created=0)
for name,now in [('recent_finality',n(206,'timestamp')+299999),('finality_boundary_recent_daa',n(206,'timestamp')+300000),('daa_boundary',n(206,'timestamp')+(n(657,'daaScore')-n(206,'daaScore'))*1000+100000)]:add(name,**(base|dict(now=now)))
add('insufficient_work_or_score',known=UNKNOWN,relay=657,hst=657)
add('lagging_not_last_four',local=602,peer=0,known=657,history=[0,206,241,402,602])
# All source values pinned. Claimed peer pruning point absent is a symbolic ordinal
# only in the conditional callback test, not fabricated canonical header.
def predict(c):
 u,s,a=[x!=0 for x in c['flags']];tr=not(u and s and a);point=c['local'];ev=[];success=False
 if c['known']!=UNKNOWN:
  if not anc(c['local'],c['known']):branch=5
  elif c['peer']==c['local']:branch=0
  elif anc(c['local'],c['peer']):branch=0 if not tr and c['body']>=3 else 2
  elif c['peer'] in c['history'][-4:]:branch=4 if tr else 0
  else:branch=3
 else:
  sufficient=n(c['relay'],'blueScore')>=sat(n(c['hst'],'blueScore')+c['p']) and n(c['relay'],'blueWork')>n(c['hst'],'blueWork')
  if not sufficient:branch=8
  elif c['now']>sat(c['created']+c['f']) and c['now']<sat(n(c['fp'],'timestamp')+c['f']*3//2):branch=6
  elif c['now']>sat(c['created']+c['f']) and c['now']<sat(n(c['fp'],'timestamp')+sat(sat(n(c['sink'],'daaScore')-n(c['fp'],'daaScore'))*c['t'])+c['f']//2):branch=7
  else:branch=1
 def event(x,fallible=True):
  ev.append(x)
  if fallible and c['fail']==x:raise RuntimeError()
 def headers():
  event(30)
  if c['target']==0:raise RuntimeError()
  event(32)
 def anticone():
  nonlocal a
  event(10);event(11,False);a=True
 def smt():
  nonlocal s
  event(20);s=True
 def utxo():
  nonlocal u
  event(21,False);u=False;event(22);event(23,False);u=True;event(24,False);event(25,False)
 try:
  event(1)
  if branch==0:
   if not a:anticone()
   if not s:smt()
   if not u:utxo()
   headers()
  elif branch==1:
   if not c['v11']:raise RuntimeError()
   event(40,False)
   try:
    event(41);headers();event(42);event(43)
    if c['wrong']:raise RuntimeError()
   except RuntimeError:event(45,False);raise
   event(44,False);point=c['peer'];u=s=False;a=True;smt();utxo()
  elif branch==2:
   headers();event(46);point=c['peer'];u=s=a=False;event(42);anticone();smt();utxo()
  else:raise RuntimeError()
  event(50);event(51);event(60,False);success=True
 except RuntimeError:pass
 return dict(branch=branch,transitional=int(tr),success=int(success),point=point,flags=list(map(int,[u,s,a])),events=ev)
def raw():
 lines=['KBIBDR01',str(len(hs))]
 for i,h in enumerate(hs):lines.append(f'{i} {parents[i]} {n(i,"blueScore")} {n(i,"blueWork"):048x} {n(i,"daaScore")} {n(i,"timestamp")}')
 lines.append(str(len(cases)))
 for c in cases:
  lines.append(' '.join(map(str,[c[k]for k in ('id','known','local','peer','sink','peer_sink','relay','hst','fp')]+[len(c['history']),*c['history'],*c['flags']]+[c[k]for k in ('body','target','v11','now','created','p','f','t','fail','orphan','wrong')])))
 return ('\n'.join(lines)+'\n').encode()
def compare(binary,stage,write):
 stage.mkdir(exist_ok=True,parents=True);inp=stage/'input.txt';out=stage/'output.bin';inp.write_bytes(raw());subprocess.run([str(binary),str(inp),str(out)],check=True)
 b=out.read_bytes();assert b[:8]==b'KBIBDO01';v=iter(struct.unpack('<'+'Q'*((len(b)-8)//8),b[8:]));assert next(v)==len(cases)
 for c in cases:
  i,br,tr,succ,point,u,s,a,n= [next(v)for _ in range(9)];r=dict(branch=br,transitional=tr,success=succ,point=point,flags=[u,s,a],events=[next(v)for _ in range(n)])
  assert i==c['id'] and r==predict(c),(c['label'],r,predict(c))
 assert next(v,None)is None
 # Only small actual ordinal header roster and selected context needed for independent Blood tests.
 rec=dict(scope='Actual original archival and current fixed-target header values; modeled negotiation/status/clock/callbacks; no current proof, no local consensus authority.',input_sha256=sha(inp.read_bytes()),output_sha256=sha(b),archive_sha256=sha(source.read_bytes()),current_projection_sha256=sha(actual.read_bytes()),cases=len(cases),rust_passed=len(cases),source_rows=1200,configured_genesis=hs[g]['hash'],current_relay=current['id'],missing_current_pruning=prior['declared_pruning'],successful_modeled_outcomes=sum(predict(c)['success']for c in cases),reports=[dict(case=c,expected=predict(c))for c in cases])
 m=json.dumps(rec,sort_keys=True,indent=2)+'\n'
 if write:(H/'RUST-REFERENCE.json').write_text(m)
 else:assert m==(H/'RUST-REFERENCE.json').read_text()
 print('compiled original / independent trace',len(cases),'of',len(cases),'match',rec['output_sha256'])
 return rec
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--binary',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);p.add_argument('--write',action='store_true');x=p.parse_args();compare(x.binary.resolve(),x.stage,x.write)

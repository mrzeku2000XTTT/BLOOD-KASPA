#!/usr/bin/env python3
"""Actual original pruning worker branch/recovery methods, explicit in-memory model."""
from pathlib import Path
import argparse,hashlib,runpy,sys,json,subprocess,os,math,struct
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;Q=P/'contextual-rust-reference-differential'
sha=lambda b:hashlib.sha256(b).hexdigest()
for f,pin in {'reference.rs':'e11bf8925672e814090f1bf3b3ad5bc30aa9e445f55976ddf686041c1bc55621','run_reference.py':'08fb546e6d82a2b5406fda829f1e78af1706f9070eaaafe20975bd184dee9556','stage_reference.py':'bd22711394cb010dd21278a58761ec7f24e31410d8bcd66d8e23d739fb63f799'}.items():assert sha((Q/f).read_bytes())==pin
sys.path.insert(0,str(Q));previous=runpy.run_path(str(Q/'run_reference.py'),run_name='prior_context')
extract=previous['stage'].__globals__['extract']
METHODS=['pub fn worker(','fn recover_pruning_workflows_if_needed(','fn advance_pruning_point_if_possible(','fn advance_pruning_utxoset(','pub fn advance_retention_period_root(','fn get_sink_timestamp(','fn get_sink(','fn confirm_pruning_depth_below_virtual(']
UP='consensus/src/pipeline/pruning_processor/processor.rs'
NOTIFY='consensus/src/pipeline/virtual_processor/processor.rs'
MAX=2**64-1
le=lambda x:struct.pack('<Q',x)
def inputs():
 h,e,b,*_=previous['load_inputs']();n=3056;h=h[:n];e=e[:n];ix={v['hash']:i for i,v in enumerate(h)};pp=[0]+[ix[x['pruningPoint']]for x in h[1:]];sp=[n]+[x['selected']for x in e[1:]];score=[x['blueScore']for x in h];ts=[x['timestamp']for x in h];sample=[0]
 for r in range(1,n):
  p=sp[r];q=sample[p];sample.append(p if p and score[p]//200>score[q]//200 else q)
  q=sample[r];steps=1
  while q and score[r]-score[q]<450 and not(score[r]//200>score[p]//200 and steps==3) and q!=pp[p]:
   q=sample[q];steps+=1
  assert q==pp[r],r
 return h,e,b,ix,pp,sp,score,ts,sample
def path(sp,a,b):
 v=[];x=b
 while x!=a:
  v.append(x);assert sp[x]<x;x=sp[x]
 return v[::-1]
def cases(inp):
 h,e,b,ix,pp,sp,score,ts,samples=inp
 def ms(*items):
  # Each message is genuine selected sink and singleton virtual score.
  return [dict(sink=x if isinstance(x,int)else x[0],vscore=score[x if isinstance(x,int)else x[0]]+1,transition=False if isinstance(x,int)else x[1],stop=MAX if isinstance(x,int)else x[2])for x in items]
 def hist(a):
  q=[a]
  while q[-1]:q.append(samples[q[-1]])
  return q[::-1]
 def case(name,point,pos,root,check,msgs,days=None,archival=False):
  return dict(name=name,history=hist(point),position=pos,root=root,checkpoint=check,archival=archival,days=days,retention_ms=None if days is None else math.ceil(days*86400.0*1000.0),messages=msgs)
 p=path(sp,0,206);assert len(p)>4
 return [
 case('actual_near_branch_then_first_pruning',0,0,0,0,ms(656,657)),
 case('coalesced_latest_actual_sink_3_points',0,0,0,0,ms(1052)),
 case('archive_retention_stays_genesis',0,0,0,0,ms(657,855,1052),archival=True),
 case('retention_fractional_days',0,0,0,0,ms(657,855,1052,1252,1452),days=0.005),
 case('retention_longer_than_chain',0,0,0,0,ms(1052,1452),days=100000.0),
 case('retention_zero_ms',206,206,206,206,ms(855,1052),days=0.0),
 case('retention_submillisecond_rounds_up',206,206,0,0,ms(855,1052),days=1e-12),
 case('startup_virtual_depth_retry',206,206,206,206,ms(656,657,855)),
 case('startup_position_depth_retry',602,206,402,206,ms(603,1052),days=0.005),
 case('startup_transition_retry_mid_range',206,p[1],206,0,ms((657,True,MAX),657)),
 case('interrupt_after_two_same_batch_diffs',0,0,0,0,ms((657,False,2))),
 case('fresh_recovery_from_exact_second_position',206,p[1],206,0,ms(657)),
 case('retention_checkpoint_only_recovery',206,206,206,0,ms(657)),
 case('transition_before_recovery_even_when_in_pos',206,206,206,0,ms((657,True,MAX),657)),
 case('transition_after_worker_recovery_metadata_ahead',0,0,0,0,ms(656,(657,True,MAX))),
 case('fresh_recovery_of_metadata_ahead',206,0,206,0,ms(657)),
 case('actual_compacted_skip_five_points',206,206,206,206,ms(1652)),
 case('actual_late_jump_13_points',0,0,0,0,ms(3055),days=0.01),
 case('unchanged_genesis_sink',0,0,0,0,ms(0)),
 ]
def oracle(inp,c):
 h,e,b,ix,pp,sp,score,ts,sample=inp;history=c['history'][:];point=history[-1];pos=c['position'];root=c['root'];check=c['checkpoint'];events=[];recovered=False
 def ev(t,a,b=0):events.append([t,a,b])
 def prune(): 
  nonlocal check
  ev(7,point,root)
  if not c['archival']:check=root
 for m in c['messages']:
  sink=m['sink'];v=m['vscore'];tr=m['transition'];d=0;ev(0,sink,v)
  def move(from_row):
   nonlocal pos,d
   if v<score[point]+450:return False
   for x in path(sp,from_row,point):
    if d>=m['stop'] or tr:return False
    ev(4,x);d+=1;pos=x;ev(5,x,d)
   ev(6,point);assert pos==point;return True
  if not recovered:
   if pos!=point and not move(pos):continue
   if v<score[point]+450 or tr:continue
   if check!=root:prune()
   recovered=True
  if sink==0 or score[point]+450>score[sink] or score[pp[sink]]<=score[point]:continue
  old=point;q=pp[sink];adv=[]
  while q!=point:
   assert sample[q]<q;adv.append(q);q=sample[q]
  for x in adv[::-1]:
   history.append(x);ev(1,x,len(history)-1)
  point=history[-1];ev(2,point,len(history)-1)
  if not c['archival']:
   if c['retention_ms'] is None:root=point
   else:
    target=max(0,ts[sink]-c['retention_ms']);q=point
    while q!=root and ts[q]>target:
     assert sample[q]<q;q=sample[q]
    root=q
   ev(3,root)
  if move(old):prune()
 result=dict(point=point,position=pos,root=root,checkpoint=check,index=len(history)-1,history=history,events=len(events),trace=sha(b''.join(le(j)for x in events for j in x)),diffs=sum(x[0]==5 for x in events),moves=sum(x[0]==2 for x in events),prune_calls=sum(x[0]==7 for x in events),first_events=events[:5],last_events=events[-5:])
 return result,events
def fixture(o):
 inp=inputs();h,e,b,ix,pp,sp,score,ts,sample=inp;n=len(h);cs=cases(inp);rows=['KBPPWK01',str(n)]
 v=lambda x:' '.join(map(str,[len(x),*x]))
 for i,z in enumerate(h):
  q=e[i];direct=[ix[x]for x in z['parentsByLevel'][0]]if i else [];blue=q['blue']if i else [];red=q['red']if i else []
  rows.append(' '.join(map(str,[z['hash'],z['bits'],ts[i],score[i],z['blueWork'].zfill(48),z['daaScore'],pp[i]if i else n,sp[i],v(direct),v(blue),v(red)])))
 rows.append(str(len(cs)))
 for c in cs:
  day=MAX if c['days'] is None else struct.unpack('<Q',struct.pack('<d',c['days']))[0]
  rows.append(' '.join(map(str,[v(c['history']),c['position'],c['root'],c['checkpoint'],int(c['archival']),day,len(c['messages'])])))
  for m in c['messages']:rows.append(' '.join(map(str,[m['sink'],m['vscore'],int(m['transition']),m['stop']])))
 raw=('\n'.join(rows)+'\n').encode();(o/'input.txt').write_bytes(raw);return inp,cs,sha(raw)
def stage(o):
 for rel,pin in json.loads((H/'RUST-SOURCE-PINS.json').read_text()).items():assert sha((R/rel).read_bytes())==pin,rel
 previous['stage'](R,o)
 src=(R/UP).read_text();parts='\n'.join(extract(src,k)for k in METHODS)
 (o/'workflow_selected.rs').write_text('mod exact_workflow {use super::*;use std::sync::atomic::Ordering;impl PruningProcessor{\n'+parts+'\n}}\n')
 v=(R/NOTIFY).read_text();start=v.index('let _consume = self.pruning_receiver.try_iter().count();');end=v.index(';',v.index('self.pruning_sender.send(PruningProcessingMessage::Process',start))+1
 notify=v[start:end];assert notify.count('\n')==1
 (o/'notify_selected.rs').write_text('impl NotifyReference{fn emit(&self,compact_sink_ghostdag_data:CompactGhostdagData){'+notify+'}}\n')
 prefix=(Q/'reference.rs').read_text().split('fn main(){',1)[0]
 t=(H/'reference_tail.rs').read_text().replace('fn load(&self,_:Ordering)','fn load(&self,_:AtomicOrdering)')
 (o/'reference.rs').write_text(prefix+t)
 return sha(parts.encode())
def compare(o,inp,cs):
 raw=(o/'result.bin').read_bytes();assert raw[:8]==b'KBPPWO01';i=8
 def u():
  nonlocal i
  assert i+8<=len(raw);z=struct.unpack_from('<Q',raw,i)[0];i+=8;return z
 assert u()==len(cs);results=[]
 for c in cs:
  a,events=oracle(inp,c);observed=dict(zip(['point','position','root','checkpoint','index'],[u()for _ in range(5)]));observed['history']=[u()for _ in range(u())];observed['events']=u();obs=[[u(),u(),u()]for _ in range(observed['events'])]
  assert obs==events,(c['name'],next(((x,y)for x,y in zip(obs,events)if x!=y),None),len(obs),len(events))
  assert all(a[k]==v for k,v in observed.items()),(c['name'],a,observed)
  results.append(dict(input=c,output=a))
 queued=[u()for _ in range(u())];assert queued==[656,657,855,1052];assert i==len(raw)
 return dict(scope='Actual 3056 original Custom450 archival headers, exact original pruning worker methods, modeled metadata/diff/retention callbacks, no physical state/root or current authority',cases=results,notification_latest_rows=queued,events=sum(x['output']['events']for x in results),diffs=sum(x['output']['diffs']for x in results),moves=sum(x['output']['moves']for x in results),prune_calls=sum(x['output']['prune_calls']for x in results),result_sha256=sha(raw),upstream={z:sha((R/z).read_bytes())for z in [UP,NOTIFY]})
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--check',action='store_true');x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 inp,cs,pin=fixture(o);methods=stage(o);subprocess.run([str(x.rustc.resolve()),'--edition=2024','-A','unused_mut','-A','dropping_references','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'));subprocess.run([str(o/'reference'),str(o/'input.txt'),str(o/'result.bin')],check=True)
 result=compare(o,inp,cs);result.update(input_sha256=pin,method_sha256=methods)
 data=json.dumps(result,sort_keys=True,indent=2)+'\n'
 if x.check:assert data==(H/'RUST-REFERENCE.json').read_text()
 else:(H/'RUST-REFERENCE.json').write_text(data)
 print('PASS exact original pruning workflow/independent oracle',len(cs),'cases',result['events'],'events',result['diffs'],'diff position commits',result['result_sha256'])

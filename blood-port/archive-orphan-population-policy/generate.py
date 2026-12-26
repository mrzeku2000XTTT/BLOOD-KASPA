#!/usr/bin/env python3
"""Original Rust provisional slot population, independent Python controls."""
import argparse,copy,hashlib,json,os,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;RBF=P/'archive-rbf-policy';PROMO=P/'archive-orphan-promotion'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for p,h in ((RBF,'2b0c869157016c8838804aecfea93c751fb6ab8d19db6cfddc9eba1ad1a2f622'),(PROMO,'cc3a9b6650764b661e1fa659737efe3d855778d48ad8413bd60937c4857e863a')):
 assert sha(p/'SOURCE-SHA256.txt')==h
 for l in (p/'SOURCE-SHA256.txt').read_text().splitlines():
  x,n=l.split('  ');assert sha(p/n)==x,n
prior=runpy.run_path(str(RBF/'generate.py'),run_name='prior_rbf')
ref={**prior['ref'],
'mining/src/mempool/populate_entries_and_try_validate.rs':'9304663e445141a5fbfcfd9fcc561ac4840bdc3c7bcdf2945e9e6948e2e293cb',
'consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e',
}
MAX=2**64-1
hx=lambda i:(bytes([i])*32).hex()
def out(v,ver=0,script='51',cov=None):return dict(amount=v,version=ver,script=script,covenant=cov)
def slot(o,daa=7,coinbase=False):return dict(output=o,daa=daa,coinbase=coinbase,kind='ControlSupplied')
def provisional(o):return dict(output=o,daa=MAX,coinbase=False,kind='Provisional')
def c(i,pts,outs=None,slots=None,high=False):
 return dict(id=hx(i),inputs=[(hx(a),j)for a,j in pts],outputs=outs or [out(100),out(200)],slots=slots if slots is not None else [None]*len(pts),high=high)
def prod(i,outs):return dict(id=hx(i),outputs=outs)
def enc(s):
 if s is None:return '-'
 o=s['output'];return f'{o["amount"]}:{o["version"]}:{o["script"]}:{s["daa"]}:{str(s["coinbase"]).lower()}:{o["covenant"]or"-"}'
def row(x):return x['id']+'='+';'.join(enc(s)for s in x['slots'])
def snap(v):return ','.join(row(v[i])for i in sorted(v))
def desc(v,id):
 if id not in v:return set()
 seen=set();todo=[id]
 for p in todo:
  for k,x in v.items():
   if k not in seen and any(i==p for i,_ in x['inputs']):seen.add(k);todo.append(k)
 return seen
def first_conflict(main,x):
 for q in x['inputs']:
  for k,c in main.items():
   if k!=x['id']and q in c['inputs']:return k
 return None
def oracle(q):
 main={x['id']:copy.deepcopy(x)for x in q['main']};orphan={x['id']:copy.deepcopy(x)for x in q['orphans']};accepted=set(q['accepted']);steps=[];lines=[]
 for i,op in enumerate(q['ops']):
  tag=q['name']+'_'+str(i);ty=op['op'];z={}
  if ty=='populate':
   x=copy.deepcopy(op['candidate']);fill=[];bad=None
   for j,(k,v)in enumerate(x['inputs']):
    if k not in main:continue
    if v>=len(main[k]['outputs']):bad=j;break
    x['slots'][j]=provisional(main[k]['outputs'][v]);fill.append(j)
   z=dict(candidate=x,populated=fill,impossible=bad)
   lines.append('|'.join([tag,'Pass'if bad is None else'ImpossibleOutpoint',row(x)]))
  elif ty=='event':
   fills=[];releases=[];p=op['producer']
   for j,o in enumerate(p['outputs']):
    pt=(p['id'],j)
    for k,x in list(orphan.items()):
     if pt not in x['inputs']:continue
     ix=x['inputs'].index(pt)
     if x['slots'][ix]is None:
      sl=provisional(o);x['slots'][ix]=sl;fills.append(dict(id=k,input=ix,slot=sl))
      if all(s is not None for s in x['slots']):
       del orphan[k];policy='Forbidden'if x['high']else'Allowed';conf=first_conflict(main,x)
       status='DroppedAlreadyAccepted'if k in accepted else'DroppedForbiddenConflict'if policy=='Forbidden'and conf else'NeedsPostValidation'
       releases.append(dict(id=k,kind=status,rbf=policy,first_conflict=conf,candidate=x))
     break
   z=dict(fills=fills,releases=releases,remaining=[copy.deepcopy(orphan[k])for k in sorted(orphan)])
   lines.append('|'.join([tag,','.join(row(x['candidate'])for x in releases if x['kind']=='NeedsPostValidation'),','.join(x['id']+':'+x['kind']for x in sorted(releases,key=lambda x:x['id'])if x['kind']!='NeedsPostValidation'),snap(orphan)]))
  elif ty=='remove_main':
   k=op['id'];p=main.pop(k);cleared=[]
   if not op['cascade']:
    for x in orphan.values():
     if any(i==k and j<len(p['outputs'])for i,j in x['inputs']):
      changed=False
      for j,(i,_)in enumerate(x['inputs']):
       if i==k and x['slots'][j]is not None:x['slots'][j]=None;changed=True
      if changed:cleared.append(x['id'])
   z=dict(removed=[],cleared=cleared,remaining=[copy.deepcopy(orphan[k])for k in sorted(orphan)])
   lines.append('|'.join([tag,'',snap(orphan)]))
  elif ty=='remove_orphan':
   k=op['id'];gone=(desc(orphan,k)if op['cascade']else set())|({k}if k in orphan else set())
   for r in gone:del orphan[r]
   z=dict(removed=sorted(gone),cleared=[],remaining=[copy.deepcopy(orphan[k])for k in sorted(orphan)])
   lines.append('|'.join([tag,','.join(z['removed']),snap(orphan)]))
  else:
   removed=[];cap=op['cap'];status='Disabled'if cap==0 else'Room'
   if cap:
    while len(orphan)+1>cap:
     k=next((k for k in sorted(orphan)if not orphan[k]['high']),None)
     if k is None:status='Full';break
     removed.append(k);del orphan[k]
   z=dict(room=status=='Room',disabled=status=='Disabled',removed=removed,remaining=[copy.deepcopy(orphan[k])for k in sorted(orphan)],order=op['order'])
   lines.append('|'.join([tag,status,','.join(sorted(removed)),snap(orphan)]))
  steps.append(z)
 return steps,lines
def rst_out(o):return f'output({o["amount"]},{o["version"]},vec!{list(bytes.fromhex(o["script"]))},'+('None'if o['covenant']is None else f'Some("{o["covenant"]}")')+')'
def rst_slot(s):return 'None'if s is None else f'Some(slot({rst_out(s["output"])},{s["daa"]},{str(s["coinbase"]).lower()}))'
def rst_candidate(x):
 return f'pc("{x["id"]}",vec!['+','.join(f'("{k}",{j})'for k,j in x['inputs'])+'],vec!['+','.join(rst_out(o)for o in x['outputs'])+'],vec!['+','.join(rst_slot(o)for o in x['slots'])+f'],{str(x["high"]).lower()})'
def stage_ref(qs):
 files=prior['stage_ref']([])
 m=files['main.rs'].replace('vec![();outputs]','vec![Output{value:1,script_public_key:ScriptPublicKey{version:0,script:vec![0x51]},covenant:None};outputs]').replace('outputs:Vec<()>','outputs:Vec<Output>').replace('entries:Vec<Option<()>>','entries:Vec<Option<UtxoEntry>>').replace('enum TxRemovalReason{MakingRoom,Expired,Muted,DoubleSpend,ReplacedByFee}','enum TxRemovalReason{MakingRoom,Expired,Muted,DoubleSpend,ReplacedByFee,Unorphaned}')
 m=m.replace('fn id(&self)->TransactionId{self.tx.id}\n fn calculated_feerate','fn id(&self)->TransactionId{self.tx.id}\n fn is_verifiable(&self)->bool{assert_eq!(self.tx.inputs.len(),self.entries.len());self.entries.iter().all(|x|x.is_some())}\n fn calculated_feerate')
 files['main.rs']=m
 files['reference_extension.rs']=files['reference_extension.rs'].replace('struct Mempool{','#[derive(Clone)]\nstruct Mempool{').replace('include!("rbf_cases.rs");','include!("reference_population.rs");')
 files['reference_population.rs']=(H/'reference_population.rs').read_text()
 ex=prior['extract'];files['population_methods.rs']='impl Mempool {\n'+ex('mining/src/mempool/populate_entries_and_try_validate.rs','populate_mempool_entries')+'\n'+'\n'.join(ex('mining/src/mempool/validate_and_insert_transaction.rs',n)for n in ('get_unorphaned_transactions_after_accepted_transaction','unorphan_transaction'))+'\n}\n'
 v=['fn main(){']
 for q in qs:
  mm=','.join(rst_candidate(x)for x in q['main']);oo=','.join(rst_candidate(x)for x in q['orphans']);aa=','.join(f'("{i}",0)'for i in q['accepted'])
  v +=[f'let cfg=config([86400,60,60000,60,10,120,10,10000],500,64,64000000000,500000);let (t,o,a)=pools(cfg,vec![{mm}],vec![{oo}],vec![{aa}],[0;5]);let mut m=Mempool{{config:cfg,transaction_pool:t,orphan_pool:o,accepted_transactions:a}};']
  for j,op in enumerate(q['ops']):
   tag=q['name']+'_'+str(j);ty=op['op']
   if ty=='populate':v.append(f'run_populate("{tag}",&m,{rst_candidate(op["candidate"])});')
   elif ty=='event':
    p=op['producer'];producer=dict(id=p['id'],inputs=[(hx(200),0)],outputs=p['outputs'],slots=[None],high=False)
    v.append(f'run_notification("{tag}",&mut m,{rst_candidate(producer)});')
   elif ty=='remove_main':v.append(f'run_remove_main("{tag}",&mut m,id("{op["id"]}"),{str(op["cascade"]).lower()});')
   elif ty=='remove_orphan':v.append(f'run_remove_orphan("{tag}",&mut m,id("{op["id"]}"),{str(op["cascade"]).lower()});')
   else:v.append(f'run_room("{tag}",&mut m,{op["cap"]});')
 v.append('}');files['population_cases.rs']='\n'.join(v);files.pop('rbf_cases.rs',None)
 return files
def rust_run(files):
 rust=os.environ.get('RUSTC')or shutil.which('rustc')
 if not rust:raise SystemExit('local RUSTC required for actual original source compilation')
 ver=subprocess.check_output([rust,'--version'],text=True).strip()
 with tempfile.TemporaryDirectory(prefix='original-orphan-population-')as t:
  p=Path(t)
  for n,v in files.items():(p/n).write_text(v)
  subprocess.run([rust,'--edition=2024','-C','opt-level=2','-Awarnings',str(p/'main.rs'),'-o',str(p/'run')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
  return subprocess.check_output([str(p/'run')],text=True).splitlines(),ver
def arr(v):return '['+','.join(str(i)for i in v)+']'
def hid(s):return arr(bytes.fromhex(s))
def ids(v):return '['+','.join(hid(i)for i in v)+']'
def pt(p):return 'LifePoint{id:'+hid(p[0])+',index:'+str(p[1])+'}'
def bo(o):return f'PopOutput{{amount:{o["amount"]},script_version:{o["version"]},script:'+arr(bytes.fromhex(o['script']))+',covenant:'+('.None'if o['covenant']is None else '.Some('+hid(o['covenant'])+')')+'}'
def bs(s,p):return '.None'if s is None else '.Some(PopSlot{point:'+pt(p)+',output:'+bo(s['output'])+f',daa:{s["daa"]}u64,coinbase:{str(s["coinbase"]).lower()},kind:SlotKind.{s["kind"]}'+'})'
def bc(x):return 'PopCandidate{id:'+hid(x['id'])+',inputs:['+','.join(pt(p)for p in x['inputs'])+'],outputs:['+','.join(bo(o)for o in x['outputs'])+'],slots:['+','.join(bs(s,p)for p,s in zip(x['inputs'],x['slots']))+'],priority:LifePriority.'+('High'if x['high']else'Low')+'}'
def cmp_entry(name,x):
 # helper uses structural output/slot comparisons; source tests compare
 # exact metadata values including sentinel and nonoverwrite.
 return f' assert pop_test_candidate_eq({name},{bc(x)})'
def cmp_snapshot(z):
 return [' let ss=inspect_population(model)',f' assert ss.orphans.len()=={len(z["remaining"])}&&!ss.current_admission']+[cmp_entry(f'ss.orphans[{i}]',x)for i,x in enumerate(z['remaining'])]
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--rerun-rust',action='store_true');o=a.parse_args()
 for n,h in ref.items():assert sha(R/n)==h,n
 actual=json.loads((PROMO/'promotion-oracle.json').read_text());assert sha(PROMO/'promotion-oracle.json')=='fe01f30f7c14e86b40d0b567d590f4a246a3d52e60e529c3b71ee47bfeb99a51'
 cases=[]
 def q(name,main=[],orph=[],accepted=[],ops=[]):cases.append(dict(name=name,main=main,orphans=orph,accepted=accepted,ops=ops))
 def ev(p):return dict(op='event',producer=p)
 def rm(k,cascade,kind):return dict(op=kind,id=hx(k),cascade=cascade)
 o1=out(100,0,'2051');o2=out(200,1,'5152',hx(231));o3=out(333,2,'535455');o4=out(444,0,'56')
 P1=c(20,[(120,0)],[o1,o2]);P2=c(21,[(121,0)],[o3,o4])
 p1=prod(20,[o1,o2]);p2=prod(21,[o3,o4])
 supplied=slot(out(9,7,'aabb',hx(232)),daa=14,coinbase=True)
 q('direct_population',[P1,P2],ops=[
 dict(op='populate',candidate=c(30,[(20,0),(99,0),(21,1)],slots=[supplied,supplied,None])),
 dict(op='populate',candidate=c(31,[(20,1),(21,99),(20,0)],slots=[None,supplied,None])),
 dict(op='populate',candidate=c(32,[(99,0)],slots=[supplied]))])
 A=c(1,[(20,0),(21,1)],[out(77,1,'57')]);B=c(2,[(20,1)],[out(88)]);C=c(3,[(1,0)],[out(99)])
 q('multi_parent_output_order',orph=[A,B,C],ops=[ev(p1),ev(p2),ev(prod(1,A['outputs']))])
 D=c(4,[(20,0),(21,0)],slots=[supplied,None])
 q('prefilled_not_overwritten',orph=[D],ops=[ev(p1),ev(p2)])
 owner=c(11,[(20,0)],high=True)
 q('high_conflict_drop',[owner],orph=[c(5,[(20,0)],high=True)],ops=[ev(p1)])
 q('low_conflict_release',[owner],orph=[c(6,[(20,0)])],ops=[ev(p1)])
 q('accepted_cache_race',orph=[c(7,[(20,0)],high=True)],accepted=[hx(7)],ops=[ev(p1)])
 X=c(8,[(20,0),(20,1),(21,0)],slots=[slot(o1),slot(o2),supplied])
 q('producer_removed_clear',[P1,P2],orph=[X],ops=[rm(20,False,'remove_main')])
 q('producer_removed_cascade_source_scope',[P1,P2],orph=[X],ops=[rm(20,True,'remove_main')])
 O=c(1,[(140,0)],[o1,o2]);C1=c(2,[(1,0),(149,0)],slots=[slot(o1),None],high=True);C2=c(3,[(1,1)],high=True)
 q('capacity_keeps_redeemer_slots',orph=[O,C1],ops=[dict(op='room',cap=2,order=sorted([O['id'],C1['id']]))])
 q('capacity_partial_full',orph=[O,C1,C2],ops=[dict(op='room',cap=1,order=sorted([O['id'],C1['id'],C2['id']]))])
 q('capacity_all_high',orph=[C1,C2],ops=[dict(op='room',cap=2,order=sorted([C1['id'],C2['id']]))])
 q('capacity_disabled',orph=[O,C1],ops=[dict(op='room',cap=0,order=sorted([O['id'],C1['id']]))])
 q('remove_orphan_noncascade',orph=[O,C1,C2],ops=[rm(1,False,'remove_orphan')])
 K=c(4,[(2,0),(3,0)])
 q('remove_orphan_cascade_diamond',orph=[O,C1,C2,K],ops=[rm(1,True,'remove_orphan')])
 expected=[]
 for x in cases:
  z,l=oracle(x);x['expected']=z;expected+=l
 files=stage_ref(cases);hashes={n:hashlib.sha256(v.encode()).hexdigest()for n,v in files.items()}
 if o.check and not o.rerun_rust:old=json.loads((H/'population-oracle.json').read_text());native=old['rust_lines'];ver=old['rustc']
 else:native,ver=rust_run(files)
 assert len(native)==len(expected)
 for got,want in zip(native,expected):assert got==want,(got,want)
 t=['namespace kaspa.mempool_validation',
 'priv fn pop_test_candidate_eq(a:PopCandidate,b:PopCandidate)->bool{',
 ' if a.id!=b.id||a.inputs!=b.inputs||a.slots.len()!=b.slots.len()||a.priority!=b.priority||a.outputs.len()!=b.outputs.len(){return false}',
 ' for i in 0..a.outputs.len(){if !pop_output_eq(a.outputs[i],b.outputs[i]){return false}}',
 ' for i in 0..a.slots.len(){if a.slots[i] is .Some(x){let .Some(y)=b.slots[i] else{return false};if x.point!=y.point||x.daa!=y.daa||x.coinbase!=y.coinbase||x.kind!=y.kind||!pop_output_eq(x.output,y.output){return false}}else if b.slots[i].is_some(){return false}};true',
 '}',
 'test "vm original per-input population and orphan slot controls" {']
 for x in cases:
  t+=[' let .Ok(model)=population_control(['+','.join(bc(a)for a in x['main'])+'],['+','.join(bc(a)for a in x['orphans'])+'],'+ids(x['accepted'])+') else{assert false;return}']
  for op,z in zip(x['ops'],x['expected']):
   ty=op['op']
   if ty=='populate':
    t+=[' let .Ok(r)=populate_control_from_main(model,'+bc(op['candidate'])+') else{assert false;return}',
    ' assert r.populated=='+arr(z['populated'])+'&&r.impossible_input=='+('.None'if z['impossible']is None else f'.Some({z["impossible"]})')+'&&!r.current_admission',
    cmp_entry('r.candidate',z['candidate'])]
   elif ty=='event':
    p=op['producer'];t+=[' let .Ok(ev)=population_control_event(model,PopProducer{id:'+hid(p['id'])+',outputs:['+','.join(bo(o)for o in p['outputs'])+']}) else{assert false;return}',
    f' assert ev.fills.len()=={len(z["fills"])}&&ev.releases.len()=={len(z["releases"])}&&!ev.current_admission']
    for j,f in enumerate(z['fills']):
     target=next(r['candidate']for r in z['releases']if r['id']==f['id'])if any(r['id']==f['id']for r in z['releases'])else next(r for r in z['remaining']if r['id']==f['id'])
     t+=[f' assert ev.fills[{j}].orphan=='+hid(f['id'])+f'&&ev.fills[{j}].input=={f["input"]}&&ev.fills[{j}].slot.daa==std.u64.MAX&&ev.fills[{j}].slot.kind==SlotKind.Provisional&&!ev.fills[{j}].slot.coinbase',
     f' assert ev.fills[{j}].slot.point=='+pt(target['inputs'][f['input']])+f'&&pop_output_eq(ev.fills[{j}].slot.output,'+bo(f['slot']['output'])+')']
    for j,r in enumerate(z['releases']):
     t+=[f' assert ev.releases[{j}].id=='+hid(r['id'])+f'&&ev.releases[{j}].kind==ReleaseKind.{r["kind"]}&&ev.releases[{j}].rbf==Rbf.{r["rbf"]}&&ev.releases[{j}].first_conflict=='+('.None'if r['first_conflict']is None else'.Some('+hid(r['first_conflict'])+')'),cmp_entry(f'ev.releases[{j}].candidate',r['candidate'])]
    t+=[' model=population_next(ev)']+cmp_snapshot(z)
   elif ty in ('remove_main','remove_orphan'):
    fn='remove_control_producer'if ty=='remove_main'else'remove_control_orphan'
    t+=[f' let .Ok(r)={fn}(model,'+hid(op['id'])+','+str(op['cascade']).lower()+') else{assert false;return}',
    ' assert r.removed=='+ids(z['removed'])+f'&&r.cleared.len()=={len(z["cleared"])}&&!r.current_admission',' model=population_after_remove(r)']+cmp_snapshot(z)
   else:
    t+=[' let .Ok(r)=population_control_room(model,'+str(op['cap'])+','+ids(op['order'])+') else{assert false;return}',
    ' assert r.removed=='+ids(z['removed'])+f'&&r.room=={str(z["room"]).lower()}&&r.disabled=={str(z["disabled"]).lower()}&&!r.current_admission',
    ' model=population_after_room(r)']+cmp_snapshot(z)
 t+=[' assert population_control([],['+bc(c(1,[(2,0)]))+','+bc(c(2,[(1,0)]))+'],[]) is .Err(.Cycle)',
 ' assert population_control([],['+bc(c(1,[(100,0)]))+','+bc(c(2,[(100,0)]))+'],[]) is .Err(.Conflict)',
 ' assert population_control([],['+bc(c(1,[(100,0)]))+','+bc(c(2,[(1,2)]))+'],[]) is .Err(.InvalidPoint)',
 '}','test "native actual archived provisional versus rooted orphan population event" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(base)=open_promotion(b,s,permissive_policy()) else{assert false;return}']
 cand=actual['candidates'];dep=cand['694'];parent=cand['689'];other=cand['1984'];own=cand['691']
 for r in ('694','689','1984'):t+=[' let raw'+r+':Vec<u8>='+hid(cand[r]['raw'])]
 t+=[' let .Ok(dep)=prepare(raw694) else{assert false;return}',
 ' let .Ok(x)=observe_promotion(base,raw694) else{assert false;return}',
 ' let .Ok(x)=observe_promotion(x,raw1984) else{assert false;return}',
 ' let .Ok(x)=observe_promotion(x,raw689) else{assert false;return}',
 ' let .Ok(pre)=archive_prepopulation(x,dep) else{assert false;return}',
 ' assert pre.row==688&&pre.root=='+hid(actual['old_root'])+'&&pre.authenticated_inputs==0&&pre.missing==[LifePoint{id:'+hid(parent['id'])+',index:1}]&&!pre.current_admission&&pre.provisional.populated==[0u64]&&pre.provisional.impossible_input.is_none()',
 ' let .Some(pp)=pre.provisional.candidate.slots[0] else{assert false;return};assert pp.kind==SlotKind.Provisional&&pp.daa==std.u64.MAX&&pp.output.amount==10999999999&&!pp.coinbase',
 ' let .Ok(step)=accept_promotion_child(x,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' assert compare_archived_population(base,step) is .Err(.WrongProof)',
 ' let .Ok(trace)=compare_archived_population(x,step) else{assert false;return}',
 ' assert trace.old_row==688&&trace.next_row==691&&trace.old_root=='+hid(actual['old_root'])+'&&trace.next_root=='+hid(actual['new_root'])+'&&!trace.current_admission',
 ' assert trace.sources=='+ids([a['id']for a in actual['accepted']])+'&&trace.own_unapplied==['+hid(own['id'])+']&&trace.released==['+hid(dep['id'])+']&&trace.remaining==['+hid(other['id'])+']',
 ' assert trace.fill_comparisons.len()==1;let cmp=trace.fill_comparisons[0]',
 ' assert cmp.id=='+hid(dep['id'])+'&&cmp.output_exact&&cmp.actual_ready&&cmp.actual_signature_verified&&cmp.fee==.Some(2)&&cmp.mass==.Some(2036)',
 ' assert cmp.provisional.daa==std.u64.MAX&&cmp.provisional.kind==SlotKind.Provisional&&cmp.provisional.point==LifePoint{id:'+hid(parent['id'])+',index:1}',
 ' let .Some(rooted)=cmp.rooted else{assert false;return};assert rooted.daa_score==690&&rooted.amount==10999999999&&rooted.tx_id=='+hid(parent['id'])+'&&rooted.index==1&&!rooted.coinbase',
 ' assert rooted.script=='+hid(dep['new_input']['script'])+'&&cmp.provisional.output.script==rooted.script&&cmp.provisional.output.amount==rooted.amount',
 ' let .Ok(r)=inspect_promotion(promotion_next(step)) else{assert false;return};let .Some(v)=promo_find(r,'+hid(dep['id'])+') else{assert false;return}',
 ' assert v.status==PromotionStatus.Ready&&v.population[0].digest=='+hid(dep['new_spend']['digest'])+'&&v.population[0].record.daa_score==690&&v.signature_verified',
 ' let .Ok(old)=inspect_promotion(x) else{assert false;return};assert old.row==688&&old.orphan==2&&old.ready==1',
 '}']
 result=dict(scope='original provisional policy descriptor controls plus genuine archived rooted-event comparison, no provisional admission/signing/network',reference_sha256=ref,prior_promotion_sha256=sha(PROMO/'promotion-oracle.json'),reference_stage_hashes=hashes,rustc=ver,cases=cases,rust_lines=native,archive=dict(root688=actual['old_root'],root691=actual['new_root'],producer=parent['id'],descendant=dep['id'],provisional_daa=MAX,rooted_daa=690,amount=10999999999,actual_digest=dep['new_spend']['digest'],actual_fee=2,actual_mass=2036))
 for n,v in {'population-oracle.json':json.dumps(result,indent=2,sort_keys=True)+'\n','population_tests.blood':'\n'.join(t)+'\n'}.items():
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('verified',len(cases),'bounded original Rust/Python cases',len(native),'exact slot transitions; actual archive comparison fixture; fresh Rust',not o.check or o.rerun_rust)
if __name__=='__main__':main()

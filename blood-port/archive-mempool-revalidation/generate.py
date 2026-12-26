#!/usr/bin/env python3
"""Pinned original Rust high-priority manager and separate independent oracle."""
import argparse,copy,hashlib,json,math,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;OLD=P/'archive-orphan-population-policy';PROM=P/'archive-orphan-promotion'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for x,h in [(OLD,'8976966426e1e42c21fd8678cff768f6fabff06f8824dff2ad35bf1dd6a49088'),(PROM,'cc3a9b6650764b661e1fa659737efe3d855778d48ad8413bd60937c4857e863a')]:
 assert sha(x/'SOURCE-SHA256.txt')==h
 for l in(x/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(x/n)==h,n
prior=runpy.run_path(str(OLD/'generate.py'),run_name='prior_original_population')
ref={**prior['ref'],
'mining/src/manager.rs':'c784b12d49a362feee87b237fc53fdd9c58fe4f24ea243ad95fb65a513bf26cc',
'mining/src/model/topological_sort.rs':'5f3b0c24cea5eddd805764a95554e4df00291d7cf488e202045007b337ddc7c2',
'mining/src/mempool/model/transactions_pool.rs':'efe1a2ceecb22890b6a86a1ae9eba9fe8d3ceeb59c00a0dd76b626082b5b396d',
'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718',
'consensus/core/src/tx.rs':'23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695',
'consensus/core/src/tx/script_public_key.rs':'4c535653d5af61eba0ebe84311e2e5b651db245fcecb9503bd215f9e22775b6f',
'consensus/src/pipeline/virtual_processor/utxo_validation.rs':'dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0',
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
}
MAX=2**64-1;hx=prior['hx'];out=prior['out'];slot=prior['slot'];provisional=prior['provisional'];enc=prior['enc'];hid=prior['hid'];ids=prior['ids'];pt=prior['pt'];bo=prior['bo'];bs=prior['bs'];bc=prior['bc']
def entry(i,points,high=True,compute=40,transient=40,storage=0,fee=3,base=200,slots=None,outputs=None):
 x=prior['c'](i,points,outs=outputs,slots=slots or [slot(out(500))for _ in points],high=high)
 return dict(candidate=x,fee=fee,compute=compute,transient=transient,storage=storage,base=base)
def eid(e):return e['candidate']['id']
def root(p,s):return dict(point=list(p),slot=s)
def ctrl(p,s=None):return root((hx(p[0]),p[1]),s or slot(out(500)))
def total(v):return sum(x['base']+sum(max(0,len(bytes.fromhex(s['output']['script']))-35)for s in x['candidate']['slots']if s is not None)for x in v)
def mass(e):return max(e['compute'],math.ceil(float(e['transient'])*0.5))
def q(name,main,roots=(),order=None,accepted=(),pr=(),ur=(),invalid=(),budget=500000,scope='Control'):
 return dict(name=name,main=main,root=list(roots),high_order=order if order is not None else sorted(eid(x)for x in main if x['candidate']['high']),accepted=list(accepted),before_population=list(pr),before_update=list(ur),invalid=list(invalid),budget=budget,scope=scope)
def topological(v,order):
 dep={k:{p for p,_ in v[k]['candidate']['inputs']if p in order}for k in order};queue=[k for k in order if not dep[k]];out=[]
 while queue:
  cur=queue.pop(0);out.append(cur)
  for k in order:
   if cur in dep[k]:
    dep[k].remove(cur)
    if not dep[k]:queue.append(k)
 assert len(out)==len(order)
 return out
def desc(v,id):
 if id not in v:return []
 todo=[id];out={id}
 while todo:
  p=todo.pop(0)
  for k,x in v.items():
   if k not in out and any(p==i for i,_ in x['candidate']['inputs']):out.add(k);todo.append(k)
 return sorted(out)
def e_row(t):
 c=t['candidate'];return f'{c["id"]}={t["fee"]}:{t["compute"]}:{t["transient"]}:{t["storage"]}:'+ ';'.join(enc(s)for s in c['slots'])
def oracle(q):
 main={eid(x):copy.deepcopy(x)for x in q['main']};order=topological(main,q['high_order']);before=total(main.values());events=[];wait=[];batches=[];calls=[];advertised=[];count=dict(valid=0,accepted=0,other=0,missing=0,invalid=0)
 def event(k,a,slots=(),missing=(),removed=()):
  events.append(dict(id=k,action=a,slots=list(slots),missing=list(missing),removed=list(removed)))
 if order:
  for k in q['before_population']:main.pop(k,None)
 for k in order:
  if k in q['accepted']:count['accepted']+=1;event(k,'AcceptedSkip');continue
  if k not in main:count['other']+=1;event(k,'AlreadyGone');continue
  x=copy.deepcopy(main[k]);c=x['candidate'];c['slots']=[None]*len(c['inputs'])
  for j,(p,i) in enumerate(c['inputs']):
   if p in main:c['slots'][j]=provisional(main[p]['candidate']['outputs'][i])
  if all(s is not None for s in c['slots']):count['valid']+=1;event(k,'ProvisionalSkip',c['slots']);continue
  wait.append(x)
 pos=0
 while pos<len(wait):
  ma=0;end=len(wait)
  for j in range(pos,len(wait)):
   ma=min(MAX,ma+mass(wait[j]))
   if ma>=q['budget']:end=max(pos+1,j);break
  batches.append([eid(x)for x in wait[pos:end]]);pos=end
 roots={tuple(a['point']):a['slot']for a in q['root']};result=[]
 for x in wait:
  c=x['candidate'];missing=[]
  for j,p in enumerate(c['inputs']):
   if c['slots'][j]is not None:continue
   c['slots'][j]=copy.deepcopy(roots.get(tuple(p)))
   if c['slots'][j]is None:missing.append(p)
  status='Invalid'if c['id']in q['invalid']else'Missing'if missing else'Ok'
  calls.append(c['id']+':'+status+':'+';'.join(enc(s)for s in c['slots']))
  result.append((x,missing,status))
 if result:
  for k in q['before_update']:main.pop(k,None)
 for x,missing,status in result:
  c=x['candidate'];k=c['id']
  if status=='Invalid':
   count['invalid']+=1;gone=desc(main,k)
   for i in gone:main.pop(i)
   event(k,'InvalidCascade',c['slots'],missing,gone)
  elif status=='Missing':
   count['missing']+=1;gone=[k]if k in main else[];main.pop(k,None);event(k,'MissingRemoved',c['slots'],missing,gone)
  elif k in main:
   count['valid']+=1;main[k]=x;advertised.append(k);event(k,'Refreshed',c['slots'])
  else:count['other']+=1;event(k,'ConcurrentGone',c['slots'])
 remaining=[main[k]for k in sorted(main)];ready=[eid(x)for x in remaining if not any(p in main for p,_ in x['candidate']['inputs'])];after=total(remaining)
 line='|'.join([q['name'],'/'.join(','.join(x)for x in batches),','.join(advertised),','.join(calls),','.join(ready),str(before),str(after),','.join(e_row(e)for e in remaining)])
 return dict(events=events,batches=batches,advertised=advertised,survivors=remaining,ready=ready,bytes_before=before,bytes_after=after,counts=count),line
def extract(path,name):
 s=(R/path).read_text();m=re.search(r'^\s*(?:pub(?:\([^\n]*?\))? )?fn '+name+r'\(',s,re.M);assert m,(path,name)
 a=s.index('{',m.start());i=a+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[m.start():i].strip().replace('pub(super) fn','pub(crate) fn',1)
def methods():
 d=[('MiningManager','mining/src/manager.rs',['next_transaction_chunk_upper_bound','revalidate_high_priority_transactions']),
 ('MutableTransaction','consensus/core/src/tx.rs',['is_verifiable','is_fully_populated','clear_entries']),
 ('NonContextualMasses','consensus/core/src/mass/mod.rs',['normalized_max','normalized_transient']),
 ('Mempool','mining/src/mempool/populate_entries_and_try_validate.rs',['populate_mempool_entries']),
 ('Mempool','mining/src/mempool/remove_transaction.rs',['remove_transaction']),
 ('TransactionsPool','mining/src/mempool/model/transactions_pool.rs',['remove_transaction','update_revalidated_transaction']),
 ('VirtualState','consensus/src/pipeline/virtual_processor/utxo_validation.rs',['populate_mempool_transaction_in_utxo_context']),
 ('VirtualState','consensus/src/pipeline/virtual_processor/processor.rs',['populate_mempool_transaction_impl'])]
 out=[f'impl {t}{{\n'+'\n'.join(extract(p,n)for n in ns)+'\n}'for t,p,ns in d]
 p='mining/src/mempool/model/pool.rs';out+=['trait Pool{\nfn all(&self)->&MempoolTransactionCollection;fn chained(&self)->&TransactionsEdges;\n'+'\n'.join(extract(p,n)for n in ['has','get','get_redeemer_ids_in_pool'])+'\n}']
 out+=[extract('mining/src/mempool/populate_entries_and_try_validate.rs','populate_mempool_transactions_in_parallel')]
 # Only standalone module import adaptation. Original method bodies remain byte-identical.
 return '\n'.join(out)+'\n'
def rout(o):return f'out({o["amount"]},{o["version"]},vec!{list(bytes.fromhex(o["script"]))},'+('None'if o['covenant']is None else f'Some("{o["covenant"]}")')+')'
def rslot(s):return 'None'if s is None else f'Some(slot({rout(s["output"])},{s["daa"]},{str(s["coinbase"]).lower()}))'
def rpoint(p):return f'pt("{p[0]}",{p[1]})'
def rent(x):
 c=x['candidate'];return f'entry("{c["id"]}",vec!['+','.join(rpoint(i)for i in c['inputs'])+'],vec!['+','.join(rout(o)for o in c['outputs'])+'],vec!['+','.join(rslot(s)for s in c['slots'])+f'],{str(c["high"]).lower()},{x["fee"]},{x["compute"]},{x["transient"]},{x["storage"]},{x["base"]})'
def rid(v):return 'vec!['+','.join(f'id("{i}")'for i in v)+']'
def stage_ref(cases):
 top=(R/'mining/src/model/topological_sort.rs').read_text();top=top[top.index('type IndexSet'):];v=['fn main(){']
 for x in cases:
  v+=[f'run("{x["name"]}",vec!['+','.join(rent(t)for t in x['main'])+'],vec!['+','.join('('+rpoint(a['point'])+','+rslot(a['slot'])+'.unwrap())'for a in x['root'])+'], '+', '.join(rid(x[k])for k in ('high_order','accepted','before_population','before_update','invalid'))+f',{x["budget"]});']
 v+=['}']
 return {'main.rs':(H/'reference.rs').read_text(),'original_methods.rs':methods(),'topological.rs':top,'cases.rs':'\n'.join(v)+'\n'}
def rust_run(files):
 rust=os.environ.get('RUSTC')or shutil.which('rustc')
 if not rust:raise SystemExit('local RUSTC required')
 ver=subprocess.check_output([rust,'--version'],text=True).strip()
 with tempfile.TemporaryDirectory(prefix='original-mempool-revalidation-')as t:
  p=Path(t)
  for n,v in files.items():(p/n).write_text(v)
  subprocess.run([rust,'--edition=2024','-C','opt-level=2','-Awarnings',str(p/'main.rs'),'-o',str(p/'run')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
  return subprocess.check_output([str(p/'run')],text=True).splitlines(),ver
def cases(a):
 x=[];x.append(q('empty',[]));x.append(q('low_only',[entry(1,[(100,0)],high=False)]))
 e=entry(1,[(100,0)],slots=[slot(out(500,script='ab'*60))]);f=entry(2,[(101,0)],fee=0,storage=1000);g=entry(3,[(102,0)],high=False)
 x.append(q('refresh_stale_slots_only',[e,f,g],[ctrl((100,0),slot(out(500,script='51'),11)),ctrl((101,0),slot(out(500,script='cd'*100),12))],order=[hx(2),hx(1)]))
 p=entry(1,[(100,0)],high=False);c=entry(2,[(1,0)],slots=[slot(out(999,script='ab'*40))])
 x.append(q('fully_provisional_skip',[p,c]))
 x.append(q('all_provisional_no_write_race',[p,c],ur=[hx(1)]))
 x.append(q('no_high_no_read_race',[p],pr=[hx(1)]))
 p=entry(1,[(100,0)],high=False,outputs=[out(333),out(444)]);c=entry(2,[(1,0),(101,0),(102,0)]);d=entry(3,[(2,0)],high=False)
 x.append(q('missing_keeps_redeemer_partial_population',[p,c,d],[ctrl((102,0),slot(out(900),12))]))
 p=entry(1,[(100,0)]);c=entry(2,[(1,0),(101,0)]);d=entry(3,[(2,0)],high=False)
 x.append(q('invalid_cascade_parent_first',[p,c,d],[ctrl((100,0)),ctrl((101,0))],order=[hx(2),hx(1)],invalid=[hx(1)]))
 low=entry(2,[(1,0)],high=False);g=entry(3,[(2,0),(101,0)])
 x.append(q('high_low_high_stale_advertisement',[p,low,g],[ctrl((100,0)),ctrl((101,0))],order=[hx(3),hx(1)],invalid=[hx(1)]))
 x.append(q('race_accepted_and_other',[entry(1,[(100,0)]),entry(2,[(101,0)]),entry(3,[(102,0)])],[ctrl((102,0))],accepted=[hx(1)],pr=[hx(1),hx(2)]))
 x.append(q('race_before_update',[entry(1,[(100,0)]),entry(2,[(101,0)])],[ctrl((100,0)),ctrl((101,0))],ur=[hx(1)]))
 v=[entry(i,[(100+i,0)],compute=c,transient=t,storage=s)for i,c,t,s in [(1,40,20,500),(2,20,121,500),(3,1000,0,0),(4,10,20,0),(5,30,30,500),(6,60,10,900)]]
 x.append(q('normalized_chunk_strict_cut_oversized',v,[ctrl((100+i,0))for i in range(1,7)],budget=100))
 v=[entry(1,[(101,0)],compute=MAX,transient=0),entry(2,[(102,0)],compute=MAX,transient=0)]
 x.append(q('u64_max_noncontextual_mass_always_progresses',v,[ctrl((101,0)),ctrl((102,0))],budget=100))
 def arc(r,side):
  t=a['candidates'][str(r)];s=t[side+'_spend'];u=t[side+'_input']
  spk=lambda z:out(z['value'],z['version'],z['script'])
  sl=lambda z:dict(output=spk(z),daa=z['daa'],coinbase=z['coinbase'],kind='RootedArchive')
  return dict(candidate=dict(id=t['id'],inputs=[t['point']],outputs=[spk(z)for z in s['add']],slots=[sl(u)],high=True),fee=s['fee'],compute=s['compute'],transient=s['transient'],storage=s['storage'],base=len(bytes.fromhex(t['raw'])))
 def ar_root(rows,side):
  rt=[]
  for i in rows:
   t=a['candidates'][str(i)];u=t[side+'_input']
   if u is not None:rt.append(root(t['point'],dict(output=out(u['value'],u['version'],u['script']),daa=u['daa'],coinbase=u['coinbase'],kind='RootedArchive')))
  return rt
 rows=[687,688,689,690,710];accepted=[z['id']for z in a['accepted']]
 x.append(q('actual_forward_688_691',[arc(r,'old')for r in rows],ar_root(rows,'new'),accepted=accepted,pr=accepted,scope='ArchiveComparison'))
 rows=[691,694,710]
 x.append(q('actual_rollback_691_688',[arc(r,'new')for r in rows],ar_root(rows,'old'),scope='ArchiveComparison'))
 return x
def bentry(x):
 return 'RevalEntry{candidate:'+bc(x['candidate'])+f',fee:{x["fee"]},compute:{x["compute"]},transient:{x["transient"]},storage:{x["storage"]},base_bytes:{x["base"]}'+'}'
def bsroot(x):
 s=x['slot'];return 'PopSlot{point:'+pt(x['point'])+',output:'+bo(s['output'])+f',daa:{s["daa"]},coinbase:{str(s["coinbase"]).lower()},kind:SlotKind.'+s['kind']+'}'
def bsch(x):
 return 'RevalSchedule{'+','.join(k+':'+ids(x[n])for k,n in [('high_order','high_order'),('accepted','accepted'),('before_population','before_population'),('before_update','before_update'),('injected_invalid','invalid')])+f',budget:{x["budget"]}'+'}'
def evt_slots(ev,query):
 e=next(z['candidate']for z in query['main']if eid(z)==ev['id']);return '['+','.join(bs(s,p)for s,p in zip(ev['slots'],e['inputs']))+']'
def assertions(t,query,z,expr):
 t+=[f' let v={expr}',f' assert v.scope==RevalScope.{query["scope"]}&&!v.current_admission&&v.bytes_before=={z["bytes_before"]}&&v.bytes_after=={z["bytes_after"]}',
 ' assert v.advertised=='+ids(z['advertised'])+'&&v.ready_ids=='+ids(z['ready']),
 ' assert '+'&&'.join(f'v.{k}=={n}'for k,n in z['counts'].items()),
 f' assert v.chunks.len()=={len(z["batches"])}&&v.events.len()=={len(z["events"])}&&v.survivors.len()=={len(z["survivors"])}']
 for i,c in enumerate(z['batches']):t+=[f' assert v.chunks[{i}].ids=='+ids(c)]
 for i,e in enumerate(z['events']):
  t+=[f' assert v.events[{i}].id=='+hid(e['id'])+f'&&v.events[{i}].action==RevalAction.{e["action"]}&&v.events[{i}].removed=='+ids(e['removed'])+f'&&v.events[{i}].missing==['+','.join(pt(p)for p in e['missing'])+']',
       f' assert rv_test_slots(v.events[{i}].slots,'+evt_slots(e,query)+')']
 for i,e in enumerate(z['survivors']):
  t+=[f' assert rv_test_entry(v.survivors[{i}],'+bentry(e)+')']
 return t
def test_source(cases,a):
 t=['namespace kaspa.mempool_validation','priv fn rv_test_slots(a:[Option<PopSlot>],b:[Option<PopSlot>])->bool{if a.len()!=b.len(){return false};for i in 0..a.len(){if a[i] is .Some(x){let .Some(y)=b[i] else{return false};if x.point!=y.point||x.daa!=y.daa||x.coinbase!=y.coinbase||x.kind!=y.kind||!pop_output_eq(x.output,y.output){return false}}else if b[i].is_some(){return false}};true}',
 'priv fn rv_test_entry(a:RevalEntry,b:RevalEntry)->bool{a.candidate.id==b.candidate.id&&a.candidate.inputs==b.candidate.inputs&&a.candidate.priority==b.candidate.priority&&a.fee==b.fee&&a.compute==b.compute&&a.transient==b.transient&&a.storage==b.storage&&a.base_bytes==b.base_bytes&&rv_test_slots(a.candidate.slots,b.candidate.slots)}',
 'test "vm original high priority revalidation controls" {']
 for x in cases[:-2]:
  t+=[' let .Ok(r)=review_control_revalidation(['+','.join(bentry(e)for e in x['main'])+'],['+','.join(bsroot(s)for s in x['root'])+'],'+bsch(x)+') else{assert false;return}']
  assertions(t,x,x['expected'],'r')
 t+=[' assert review_control_revalidation([],[],RevalSchedule{high_order:[],accepted:[],before_population:[],before_update:[],injected_invalid:[],budget:0}) is .Err(.Bounds)',
 ' assert review_control_revalidation([],[],RevalSchedule{high_order:['+hid(hx(1))+'],accepted:[],before_population:[],before_update:[],injected_invalid:[],budget:100}) is .Err(.InvalidSchedule)',
 '}','test "native actual archived high priority revalidation and rooted maturity distinction" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(base)=open_promotion(b,s,permissive_policy()) else{assert false;return}']
 for r in (687,688,689,690,691,694,710):t+=[' let raw'+str(r)+':Vec<u8>='+hid(a['candidates'][str(r)]['raw'])]
 t+=[' let .Ok(p)=observe_promotion(base,raw694) else{assert false;return}']
 for r in (687,688,689,690,710):t+=[' let .Ok(p)=observe_promotion(p,raw'+str(r)+') else{assert false;return}']
 t+=[' let .Ok(fwd)=accept_promotion_child(p,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' assert review_archived_revalidation(base,fwd) is .Err(.WrongProof)',
 ' let .Ok(f)=review_archived_revalidation(p,fwd) else{assert false;return}',
 ' assert f.old_row==688&&f.new_row==691&&f.old_root=='+hid(a['old_root'])+'&&f.new_root=='+hid(a['new_root'])+'&&f.direction==PromotionDirection.Forward&&!f.current_admission']
 assertions(t,cases[-2],cases[-2]['expected'],'f.original')
 t+=[' assert f.rooted.len()==5',' let n:u64=0;for z in f.rooted{if z.source_accepted{assert z.refusal==.Some(Rule.RejectAlreadyAccepted)&&!z.actual_signature_verified&&!z.original_retained;n+=1}else{assert z.id=='+hid(a['candidates']['710']['id'])+'&&z.fee==.Some(2)&&z.mass==.Some(2036)&&z.actual_signature_verified&&z.original_advertised}};assert n==4',
 ' let .Ok(next)=observe_promotion(promotion_next(fwd),raw691) else{assert false;return}',
 ' let .Ok(back)=rollback_promotion_child(next) else{assert false;return}',
 ' let .Ok(r)=review_archived_revalidation(next,back) else{assert false;return}',
 ' assert r.old_row==691&&r.new_row==688&&r.old_root=='+hid(a['new_root'])+'&&r.new_root=='+hid(a['old_root'])+'&&r.direction==PromotionDirection.Rollback&&!r.current_admission']
 assertions(t,cases[-1],cases[-1]['expected'],'r.original')
 t+=[' assert r.rooted.len()==3']
 for row,refusal in [('691','CoinbaseMaturity'),('694','MissingAvailability'),('710',None)]:
  c=a['candidates'][row];sp=c['new_spend'];t+=[' let z:Option<RootedRevalidation>=for z in r.rooted{if z.id=='+hid(c['id'])+'{break .Some(z.clone())}}else{.None}',
 ' let .Some(z)=z else{assert false;return}',
 ' assert z.full_hash=='+hid(c['full'])+f'&&z.old_fee=={sp["fee"]}&&z.old_mass==2036&&!z.source_accepted']
  if refusal:t+=[' assert z.refusal==.Some(Rule.'+refusal+')&&!z.actual_signature_verified&&z.fee.is_none()&&z.mass.is_none()&&z.population.len()==0&&z.original_retained=='+str(row=='691').lower()+'&&z.original_advertised=='+str(row=='691').lower()]
  else:t+=[' assert z.refusal.is_none()&&z.actual_signature_verified&&z.fee==.Some(2)&&z.mass==.Some(2036)&&z.original_retained&&z.original_advertised&&z.population.len()==1&&z.population[0].digest=='+hid(sp['digest'])]
 t+=[' let .Ok(old)=inspect_promotion(next) else{assert false;return};assert old.row==691&&old.revision==1&&old.ready==3',
 ' let .Ok(new)=inspect_promotion(promotion_next(back)) else{assert false;return};assert new.row==688&&new.revision==2&&new.ready==5',
 '}']
 return '\n'.join(t)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--rerun-rust',action='store_true');o=p.parse_args()
 for n,h in ref.items():assert sha(R/n)==h,n
 a=json.loads((PROM/'promotion-oracle.json').read_text());qs=cases(a);exp=[]
 for x in qs:z,l=oracle(x);x['expected']=z;exp.append(l)
 files=stage_ref(qs);hashes={n:hashlib.sha256(v.encode()).hexdigest()for n,v in files.items()}
 if o.check and not o.rerun_rust:prev=json.loads((H/'revalidation-oracle.json').read_text());native=prev['rust_lines'];ver=prev['rustc']
 else:native,ver=rust_run(files)
 assert len(native)==len(exp)
 for g,w in zip(native,exp):assert g==w,(g,w)
 result=dict(scope='original high-priority population-only revalidation and separate stronger authenticated archival recheck; no current write',reference_sha256=ref,reference_stage_hashes=hashes,prior_promotion_sha256=sha(PROM/'promotion-oracle.json'),rustc=ver,rust_lines=native,cases=qs,archive=dict(root688=a['old_root'],root691=a['new_root'],daa=[686,690],original_population_only=True,rollback_missing=a['candidates']['694']['id'],rollback_immature_but_original_retained=a['candidates']['691']['id'],unchanged_valid=a['candidates']['710']['id']))
 for n,v in {'revalidation-oracle.json':json.dumps(result,indent=2,sort_keys=True)+'\n','revalidation_tests.blood':test_source(qs,a)}.items():
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('verified',len(qs),'original Rust/Python cases',len(exp),'exact manager outputs; fresh original Rust',not o.check or o.rerun_rust)
if __name__=='__main__':main()

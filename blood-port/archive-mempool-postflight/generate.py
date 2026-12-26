#!/usr/bin/env python3
"""Exact original postvalidation sequencing and independent policy oracle."""
import argparse,copy,hashlib,json,runpy,struct
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;OLD=P/'archive-mempool-preflight';PROM=P/'archive-orphan-promotion'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(OLD/'SOURCE-SHA256.txt')=='6caf939a1be3e60f048f3b4cc26afd181699b68712f65a82146a85f2f6a0ca04'
for l in(OLD/'SOURCE-SHA256.txt').read_text().splitlines():
 h,n=l.split('  ');assert sha(OLD/n)==h,n
prev=runpy.run_path(str(OLD/'generate.py'),run_name='postflight_original_preflight')
ref=prev['ref'];rbase=prev['prev']['prior'];life=rbase['prev']
hx=prev['hx'];hid=prev['hid'];ids=prev['ids'];pt=prev['pt']
def en(i,points,fee=1,mass=100,bytes=100,high=False,added=10,outputs=2):
 return dict(id=hx(i),inputs=[(hx(k),j)for k,j in points],outputs=outputs,added=added,high=high,fee=fee,mass=mass,bytes=bytes)
def pending(i,points,fee=10,compute=100,transient=200,storage=0,bytes=100,high=True,daa=20,classes=None,consensus='Valid'):
 m=max(compute,(transient+1)//2,storage);e=en(i,points,fee,m,bytes,high,daa)
 return dict(entry=e,compute=compute,transient=transient,storage=storage,classes=classes or [('PubKey',0)]*len(points),consensus=consensus)
def limits(main=64,bytes=64000000000,orphans=64,orphan_mass=500000,storage=500000,strict=False,relay=100000,daa=20):
 return dict(main_cap=main,byte_cap=bytes,orphan_cap=orphans,orphan_mass=orphan_mass,storage=storage,strict=strict,relay=relay,daa=daa)
def q(name,c,main=(),orphans=(),cache=(),l=None,rbf='Allowed',allow=True,missing=(),archive=None,raw=None):
 return dict(name=name,candidate=c,main=list(main),orphans=list(orphans),cache=list(cache),limits=l or limits(),rbf=rbf,allow=allow,missing=list(missing),archive=archive,raw=raw)
def rate(e):return float(e['fee'])/float(e['mass'])
def desc(m,k):
 if k not in m:return set()
 todo=[k];seen={k}
 while todo:
  p=todo.pop()
  for id,e in m.items():
   if id not in seen and any(k==p for k,_ in e['inputs']):seen.add(id);todo.append(id)
 return seen
def frontier(m):return sorted((v for v in m.values()if not any(k in m for k,_ in v['inputs'])),key=lambda e:(rate(e)**3,e['fee'],e['id']))
def oracle(q):
 c=q['candidate'];e=copy.deepcopy(c['entry']);l=q['limits'];k=e['id'];m={x['id']:copy.deepcopy(x)for x in q['main']};o={x['id']:copy.deepcopy(x)for x in q['orphans']};cache=set(q['cache'])
 z=dict(status='ConsensusError',accepted=None,returned_removed=None,rbf_removed=[],room_removed=[],orphan_evicted=[],failure_owner=None,bad_input=None,minimum_fee=None)
 def done(st):
  z.update(status=st,main=[m[i]for i in sorted(m)],orphans=[o[i]for i in sorted(o)],frontier=[v['id']for v in frontier(m)],main_bytes=sum(t['bytes']for t in m.values()),evicted_count=len(z['room_removed']))
  return z
 if k in cache:return done('AlreadyAccepted')
 if k in m:return done('Duplicate')
 if c['consensus']=='OtherError':return done('ConsensusError')
 missing=c['consensus']=='Missing'
 if missing and not q['allow']:return done('DisallowedOrphan')
 if not missing:
  if c['storage']>l['storage']:return done('StorageLimit')
  if l['strict']:
   for i,(cl,n)in enumerate(c['classes']):
    if cl=='NonStandard':z['bad_input']=i;return done('InputNonStandard')
    if cl=='ScriptHash'and n>15:z['bad_input']=i;return done('SignatureCount')
   nc=max(c['compute'],(c['transient']+1)//2);fee=min(2900000000000000000,min(2**64-1,nc*l['relay'])//1000 or l['relay'])
   if e['fee']<fee:z['minimum_fee']=fee;return done('ComputeFee'if c['compute']>=(c['transient']+1)//2 else'TransientFee')
 owners=[]
 for p in e['inputs']:
  for i,t in m.items():
   if i not in owners and tuple(p)in map(tuple,t['inputs']):owners.append(i);break
 if q['rbf']=='Forbidden'and owners:z['failure_owner']=owners[0];return done('RbfForbidden')
 if q['rbf']=='Mandatory':
  if not owners:return done('RbfNoOwner')
  if len(owners)>1:return done('RbfTooManyOwners')
 if missing:
  if l['orphan_cap']==0:return done('DisabledOrphan')
  if k in o:return done('OrphanDuplicate')
  nc=max(c['compute'],(c['transient']+1)//2)
  if nc>l['orphan_mass']:return done('OrphanMass')
  if any(set(map(tuple,x['inputs']))&set(map(tuple,e['inputs']))for x in o.values()):return done('OrphanConflict')
  while len(o)+1>l['orphan_cap']:
   low=next((i for i in sorted(o)if not o[i]['high']),None)
   if low is None:return done('OrphanFull')
   z['orphan_evicted'].append(low);o.pop(low)
  e['mass']=nc;o[k]=e;return done('StoredOrphan')
 for i in owners:
  if i in q['missing']:z['failure_owner']=i;return done('RbfMissingRate')
  if not rate(e)>rate(m[i]):z['failure_owner']=i;return done('RbfRate')
 if owners:
  gone=set()
  for i in owners:
   remove=desc(m,i);gone|=remove
   for j in remove:m.pop(j)
  z['rbf_removed']=sorted(gone)
 sz=sum(t['bytes']for t in m.values());selected=[];ok=len(m)<l['main_cap']and sz+e['bytes']<=l['byte_cap'];selbytes=0
 if not ok:
  for t in frontier(m):
   if t['high']or any(i in desc(m,t['id'])for i,_ in e['inputs']):continue
   if rate(t)>rate(e):break
   selected.append(t['id']);selbytes+=t['bytes']
   if len(m)+1-len(selected)<=l['main_cap']and sz+e['bytes']-selbytes<=l['byte_cap']:ok=True;break
 if not ok:return done('MainFull')
 gone=set()
 for i in selected:
  r=desc(m,i);gone|=r
  for j in r:m.pop(j)
  if len(m)<l['main_cap']and sum(t['bytes']for t in m.values())+e['bytes']<=l['byte_cap']:break
 z['room_removed']=sorted(gone);m[k]=e;z['accepted']=k;z['returned_removed']=owners[0]if owners else None
 return done('InsertedMain')
def line(q,z):
 orig_main=sorted(set(z['rbf_removed']+z['room_removed']));orig_orphans=sorted(z['orphan_evicted'])
 return '|'.join([q['name'],z['status'],z['accepted']or'',z['returned_removed']or'',z['failure_owner']or'',str(z['bad_input'])if z['bad_input']is not None else'',str(z['minimum_fee'])if z['minimum_fee']is not None else'',','.join(orig_main),','.join(orig_orphans),str(z['evicted_count']),str(z['main_bytes']),','.join(f'{e["id"]}:{e["fee"]}:{e["mass"]}:{e["bytes"]}:{e["added"]}'for e in z['main']),','.join(f'{e["id"]}:{e["mass"]}:{e["added"]}'for e in z['orphans']),','.join(z['frontier'])])
def stage_ref(qs):
 files=prev['stage_ref']([])
 m=files['main.rs'].replace('struct Config{','struct Config{minimum_relay_transaction_fee:u64,',1).replace('->Config{Config{','->Config{Config{minimum_relay_transaction_fee:100000,',1)
 m=m.replace('payload:SigScript,coinbase:bool}','payload:SigScript,coinbase:bool,storage:u64}').replace('coinbase:false}),rate_present','coinbase:false,storage:0}),rate_present')
 m=m.replace('fn is_coinbase(&self)->bool{self.coinbase}','fn is_coinbase(&self)->bool{self.coinbase}fn storage_mass(&self)->u64{self.storage}')
 m=m.replace('struct MutableTransaction{','struct MutableTransaction{calculated_fee:Option<u64>,',1).replace('MutableTransaction{entries:','MutableTransaction{calculated_fee:Some(fee),entries:',1)
 m=m.replace('fn normalized_max(&self,_:&())->u64{self.compute_mass.max(self.transient_mass/2+self.transient_mass%2)}','fn normalized_max(&self,_:&())->u64{self.compute_mass.max(self.transient_mass/2+self.transient_mass%2)}fn normalized_transient(&self,_:&())->u64{self.transient_mass/2+self.transient_mass%2}')
 m=m.replace('RejectImpossibleOutpoint\n}','RejectImpossibleOutpoint,RejectMissingOutpoint,RejectDisallowedOrphan(TransactionId),RejectStorageMass(TransactionId,u64,u64),InjectedOther,RejectMissingTransaction(TransactionId)\n}')
 m=m.replace('fn is_verifiable(&self)->bool{','fn is_fully_populated(&self)->bool{self.is_verifiable()&&self.calculated_fee.is_some()&&self.calculated_non_contextual_masses.is_some()}\n fn is_verifiable(&self)->bool{')
 m=m.replace('struct TransactionsPool{','struct TransactionsPool{parent_transactions:TransactionsEdges,',1)
 m=m.replace('let main=TransactionsPool{spenders,','let parent_transactions:TransactionsEdges=main.iter().map(|t|(t.id(),t.mtx.tx.inputs.iter().filter_map(|i|all_transactions.contains_key(&i.previous_outpoint.transaction_id).then_some(i.previous_outpoint.transaction_id)).collect())).collect();let main=TransactionsPool{parent_transactions,spenders,')
 m=m.replace('SigScript(66)','SigScript(66,0)').replace('SigScript(0)','SigScript(0,0)')
 files['main.rs']=m
 e=files['reference_extension.rs'];a=e.index('impl TransactionsPool{');b=e.index('impl AcceptedTransactions',a)
 e=e[:a]+e[b:]
 e=e.replace('struct Mempool{','struct Mempool{counters:Arc<Counters>,',1).replace('macro_rules! format {','macro_rules! format {(" for {}", $value:expr)=>{std::format!(" for {}",hx($value))};',1)
 files['reference_extension.rs']=e
 p=files['reference_preflight.rs'].replace('struct SigScript(usize)','struct SigScript(usize,u64)').replace('SigScript(payload)','SigScript(payload,0)').replace('SigScript(sizes[i])','SigScript(sizes[i],0)')
 p=p.replace('RejectOutputScriptClass(TransactionId,usize)}','RejectOutputScriptClass(TransactionId,usize),RejectInputScriptClass(TransactionId,usize),RejectSignatureCount(TransactionId,usize,u64,u16),RejectInsufficientComputeFee(TransactionId,u64,u64,u64),RejectInsufficientTransientFee(TransactionId,u64,u64,u64)}')
 p=p.replace('trait ConsensusApi{','trait ConsensusApi{fn get_virtual_daa_score(&self)->u64;',1).replace('struct ConsensusFixture{','struct ConsensusFixture{daa:u64,',1).replace('impl ConsensusApi for ConsensusFixture{','impl ConsensusApi for ConsensusFixture{fn get_virtual_daa_score(&self)->u64{self.daa}',1).replace('ConsensusFixture{core:','ConsensusFixture{daa:0,core:')
 p=p.replace('include!("preflight_cases.rs");','include!("reference_postflight.rs");')
 files['reference_preflight.rs']=p;files.pop('preflight_cases.rs',None)
 files['reference_postflight.rs']=(H/'reference_postflight.rs').read_text()
 ex=prev['extract'];methods=[]
 for typ,path,ns in [
 ('Mempool','mining/src/mempool/validate_and_insert_transaction.rs',['post_validate_and_insert_transaction','validate_transaction_std_in_context']),
 ('Mempool','mining/src/mempool/check_transaction_limits.rs',['validate_transaction_limits_in_context']),
 ('Mempool','mining/src/mempool/check_transaction_standard.rs',['check_transaction_standard_in_context','minimum_required_transaction_relay_fee']),
 ('TransactionsPool','mining/src/mempool/model/transactions_pool.rs',['add_transaction','add_mempool_transaction','remove_transaction','get_estimated_size'])]:
  methods.append('impl '+typ+'{\n'+'\n'.join(ex(path,n)for n in ns)+'\n}')
 files['postflight_methods.rs']=('\n'.join(methods)+'\n').replace('transaction {id} to be added','transaction {id:?} to be added')
 def re(e,compute=None,transient=0,storage=0,classes=None):
  if compute is None:compute=e['mass']
  classes=classes or [('PubKey',0)]*len(e['inputs']);code={'NonStandard':0,'PubKey':1,'PubKeyEcdsa':2,'ScriptHash':3}
  return 'post_entry("'+e['id']+'",vec!['+','.join(f'("{k}",{j})'for k,j in e['inputs'])+f'],{e["outputs"]},{e["added"]},{str(e["high"]).lower()},{e["fee"]},{e["mass"]},{e["bytes"]},{compute},{transient},{storage},vec!['+','.join(f'({code[k]},{v})'for k,v in classes)+'])'
 v=['fn main(){']
 for q in qs:
  l=q['limits'];c=q['candidate']
  mm=','.join(re(e)for e in q['main']);oo=','.join(re(e)for e in q['orphans']);aa=','.join(f'("{i}",0)'for i in q['cache'])
  v+=[f'let mut cfg=config([86400,60,60000,60,10,120,10,10000],{l["orphan_cap"]},{l["main_cap"]},{l["byte_cap"]},{l["orphan_mass"]});cfg.mempool_block_mass_limits.storage={l["storage"]};cfg.minimum_relay_transaction_fee={l["relay"]};cfg.accept_non_standard={str(not l["strict"]).lower()};let(t,o,a)=pools(cfg,vec![{mm}],vec![{oo}],vec![{aa}],[0;5]);let mut m=Mempool{{counters:Arc::new(Counters::default()),config:cfg,transaction_pool:t,orphan_pool:o,accepted_transactions:a}};']
  v+=[f'run_post("{q["name"]}",&mut m,'+re(c['entry'],c['compute'],c['transient'],c['storage'],c['classes'])+f',{["Valid","Missing","OtherError"].index(c["consensus"])},Orphan::{"Allowed"if q["allow"]else"Forbidden"},RbfPolicy::{q["rbf"]},{l["daa"]},&['+','.join(f'"{i}"'for i in q['missing'])+']);']
 v+=['}'];files['postflight_cases.rs']='\n'.join(v)+'\n'
 return files
def cases(a):
 p=en(1,[(100,0)],fee=5);p2=en(2,[(101,0)],fee=8);dep=en(3,[(1,1)],fee=100,high=True);orph=en(4,[(200,0)],fee=0,high=True);low=en(5,[(201,0)],fee=0)
 xs=[
 q('accepted_race_before_consensus_error',pending(1,[(100,0)],consensus='OtherError'),cache=[hx(1)]),
 q('duplicate_race_before_missing_forbidden',pending(1,[(100,0)],consensus='Missing'),main=[p],allow=False),
 q('other_error_before_rbf_and_policy',pending(10,[(100,0)],consensus='OtherError',storage=600000),main=[p],rbf='Forbidden',l=limits(strict=True)),
 q('missing_orphan_forbidden_before_rbf',pending(10,[(100,0)],consensus='Missing'),main=[p],rbf='Forbidden',allow=False),
 q('missing_forbidden_conflict',pending(10,[(100,0)],consensus='Missing'),main=[p],rbf='Forbidden'),
 q('missing_mandatory_no_owner',pending(10,[(102,0)],consensus='Missing'),main=[p],rbf='Mandatory'),
 q('missing_mandatory_two_owners',pending(10,[(100,0),(101,0)],consensus='Missing'),main=[p,p2],rbf='Mandatory'),
 q('missing_allowed_ignores_rate_context_storage',pending(10,[(100,0)],fee=0,storage=600000,consensus='Missing'),main=[p],missing=[hx(1)],l=limits(strict=True)),
 q('missing_orphan_disabled',pending(10,[(102,0)],consensus='Missing'),l=limits(orphans=0)),
 q('disabled_orphan_preserves_preexisting_duplicate',pending(4,[(200,0)],consensus='Missing'),orphans=[orph],l=limits(orphans=0)),
 q('orphan_duplicate_before_mass',pending(4,[(200,0)],compute=300,consensus='Missing'),orphans=[orph],l=limits(orphan_mass=100)),
 q('orphan_mass_before_conflict',pending(10,[(200,0)],compute=300,consensus='Missing'),orphans=[orph],l=limits(orphan_mass=100)),
 q('orphan_conflict',pending(10,[(200,0)],consensus='Missing'),orphans=[orph]),
 q('orphan_full_high',pending(10,[(202,0)],consensus='Missing'),orphans=[orph],l=limits(orphans=1)),
 q('orphan_capacity_low_evict',pending(10,[(202,0)],consensus='Missing'),orphans=[orph,low],l=limits(orphans=2)),
 q('orphan_partial_eviction_then_full',pending(10,[(202,0)],consensus='Missing'),orphans=[orph,low],l=limits(orphans=1)),
 q('storage_before_standard_and_rbf',pending(10,[(100,0)],storage=600000,classes=[('NonStandard',0)]),main=[p],l=limits(strict=True),rbf='Forbidden'),
 q('input_class_before_relay_rbf',pending(10,[(100,0)],classes=[('NonStandard',0)]),main=[p],l=limits(strict=True),rbf='Forbidden'),
 q('p2sh_sigops_before_relay',pending(10,[(102,0)],classes=[('ScriptHash',16)]),l=limits(strict=True)),
 q('fee_compute_before_rbf',pending(10,[(100,0)],compute=200,transient=100),main=[p],l=limits(strict=True),rbf='Forbidden'),
 q('fee_transient_before_rbf',pending(10,[(100,0)],compute=100,transient=600),main=[p],l=limits(strict=True),rbf='Forbidden'),
 q('permissive_bypass_nonstandard_insert',pending(10,[(102,0)],classes=[('NonStandard',0)])),
 q('rbf_forbidden_after_context',pending(10,[(100,0)]),main=[p],rbf='Forbidden'),
 q('rbf_rate_equal_no_removal',pending(10,[(100,0)],fee=5),main=[p,dep]),
 q('rbf_all_constraints_before_removal',pending(10,[(100,0),(101,0)],fee=6),main=[p,p2,dep]),
 q('rbf_missing_rate_no_removal',pending(10,[(100,0)],fee=8),main=[p,dep],missing=[hx(1)]),
 q('rbf_valid_cascade_insert',pending(10,[(100,0)],fee=10),main=[p,p2,dep]),
 q('rbf_two_owner_return_first_only',pending(10,[(101,0),(100,0)],fee=10),main=[p,p2,dep]),
 q('rbf_then_main_room_failure_preserves_removal',pending(10,[(100,0)],fee=6,bytes=200),main=[p,en(2,[(101,0)],fee=100,high=True,bytes=100)],l=limits(main=2,bytes=200)),
 q('main_room_early_stop_cascade',pending(10,[(102,0)],fee=30,bytes=150),main=[p,p2,dep],l=limits(main=2,bytes=250)),
 q('main_room_protects_parent',pending(10,[(1,0)],fee=100),main=[p],l=limits(main=1)),
 q('main_room_high_protected',pending(10,[(102,0)],fee=100),main=[en(1,[(100,0)],high=True)],l=limits(main=1)),
 q('success_existing_orphan_direct_call_retains',pending(4,[(200,0)]),orphans=[orph])]
 def arc(i,side):
  z=a['candidates'][str(i)];sp=z.get(side+'_spend')or z.get('new_spend')or z.get('old_spend');return dict(id=z['id'],inputs=[z['point']],outputs=len(sp['add']),added=686 if side=='old'else 690,high=True,fee=sp['fee'],mass=max(sp['storage'],sp['compute'],sp['transient']//2),bytes=len(bytes.fromhex(z['raw'])))
 def aq(name,i,side,main=(),orphans=(),cache=(),allow=True,strict=False,consensus='Valid',rbf='Allowed'):
  z=a['candidates'][str(i)];sp=z.get(side+'_spend')or z.get('old_spend')or z.get('new_spend');e=arc(i,side)
  if consensus!='Valid':e['fee']=0
  c=dict(entry=e,compute=sp['compute'],transient=sp['transient'],storage=sp['storage'],classes=[('PubKey',0)],consensus=consensus)
  orph=[]
  for j in orphans:
   o=arc(j,side);o['fee']=0;o['mass']=max(a['candidates'][str(j)]['new_spend']['compute'],a['candidates'][str(j)]['new_spend']['transient']//2);orph.append(o)
  return q(name,c,[arc(i,side)for i in main],orph,[a['candidates'][str(i)]['id']for i in cache],limits(bytes=8388608,strict=strict,daa=e['added']),rbf,allow=allow,archive=688 if side=='old'else 691,raw=z['raw'])
 xs += [aq('actual_687_ready',687,'old'),aq('actual_687_strict_fee',687,'old',strict=True),aq('actual_689_duplicate',689,'old',main=[689]),aq('actual_694_orphan_stored',694,'old',consensus='Missing'),aq('actual_694_orphan_disallowed',694,'old',consensus='Missing',allow=False),aq('actual_694_orphan_duplicate',694,'old',orphans=[694],consensus='Missing'),aq('actual_691_immature',691,'old',consensus='OtherError'),aq('actual_689_accepted',689,'new',cache=[688,690,687,689]),aq('actual_694_rooted_ready',694,'new',cache=[688,690,687,689]),aq('actual_691_own_valid',691,'new',cache=[688,690,687,689])]
 return xs
def be(e):
 return 'LifeEntry{id:'+hid(e['id'])+',inputs:['+','.join(pt(p)for p in e['inputs'])+f'],output_count:{e["outputs"]},added:{e["added"]},priority:.'+('High'if e['high']else'Low')+f',fee:{e["fee"]},mass:{e["mass"]},bytes:{e["bytes"]}'+'}'
def bc(c):
 return 'PostCandidate{entry:'+be(c['entry'])+f',compute:{c["compute"]},transient:{c["transient"]},storage:{c["storage"]},input_rules:['+','.join(f'PostInputRule{{class:ScriptClass.{k},p2sh_sigops:{n}}}'for k,n in c['classes'])+'],consensus:PostConsensus.'+c['consensus']+'}'
def bl(l):return 'PostLimits{'+','.join(f'{k}:{str(v).lower()}'for k,v in l.items())+'}'
def bo(q):return 'PostOptions{allow_orphan:'+str(q['allow']).lower()+',rbf:Rbf.'+q['rbf']+',missing_owner_rates:'+ids(q['missing'])+',orphan_order:'+ids(sorted(t['id']for t in q['orphans']))+'}'
def optid(v):return '.None'if v is None else'.Some('+hid(v)+')'
def optnum(v):return '.None'if v is None else f'.Some({v})'
def assertions(q,z,expr):
 t=[' let r='+expr,' assert r.scope==PriorityScope.'+('Archived'if q['archive']else'Control')+'&&!r.current_admission&&r.status==PostStatus.'+z['status']+'&&r.candidate=='+hid(q['candidate']['entry']['id']),
 ' assert r.accepted_main=='+optid(z['accepted'])+'&&r.returned_removed=='+optid(z['returned_removed'])+'&&r.failure_owner=='+optid(z['failure_owner']),
 ' assert r.rbf_removed=='+ids(z['rbf_removed'])+'&&r.room_removed=='+ids(z['room_removed'])+'&&r.orphan_evicted=='+ids(z['orphan_evicted']),
 ' assert r.frontier=='+ids(z['frontier'])+f'&&r.main_bytes=={z["main_bytes"]}&&r.evicted_count=={z["evicted_count"]}&&r.bad_input=='+optnum(z['bad_input'])+'&&r.minimum_fee=='+optnum(z['minimum_fee']),
 f' assert r.main.len()=={len(z["main"])}&&r.orphans.len()=={len(z["orphans"])}']
 for i,entry in enumerate(z['main']):t+=[f' assert post_test_entry(r.main[{i}],'+be(entry)+')']
 for i,entry in enumerate(z['orphans']):t+=[f' assert post_test_entry(r.orphans[{i}],'+be(entry)+')']
 return t
def test_source(qs,a):
 t=['namespace kaspa.mempool_validation','priv fn post_test_entry(a:LifeEntry,b:LifeEntry)->bool{a.id==b.id&&a.inputs==b.inputs&&a.output_count==b.output_count&&a.added==b.added&&a.priority==b.priority&&a.fee==b.fee&&a.mass==b.mass&&a.bytes==b.bytes}',
 'test "vm original ordered postvalidation controls" {',
 ' let .Some(cfg)=source_life_defaults(1000) else{assert false;return};let clk=LifeClock{main_daa:0,main_ms:0,orphan_daa:0,cache_daa:0,cache_ms:0}']
 for q in qs:
  if q['archive']:continue
  t+=[' let .Ok(s)=lifecycle_control(['+','.join(be(x)for x in q['main'])+'],['+','.join(be(x)for x in q['orphans'])+'],['+','.join('CacheEntry{id:'+hid(i)+',added:0}'for i in q['cache'])+'],clk,cfg) else{assert false;return}',
  ' let .Ok(r)=review_control_postflight(s,'+bc(q['candidate'])+','+bl(q['limits'])+','+bo(q)+') else{assert false;return}']
  t+=assertions(q,q['expected'],'r')
  t+=[' assert lifecycle_graph(s).main_ids=='+ids(sorted(x['id']for x in q['main']))+'&&lifecycle_graph(s).orphan_ids=='+ids(sorted(x['id']for x in q['orphans']))]
 t+=['}','test "native actual original ordered postvalidation rooted path" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(base)=open_promotion(b,s,permissive_policy()) else{assert false;return}',
 ' let .Ok(strict)=open_promotion(b,s,strict_policy()) else{assert false;return}']
 for i in (687,689,691,694):t+=[' let raw'+str(i)+':Vec<u8>='+hid(a['candidates'][str(i)]['raw'])]
 t+=[' let .Ok(parent)=observe_promotion(base,raw689) else{assert false;return}',
 ' let .Ok(orphan)=observe_promotion(base,raw694) else{assert false;return}',
 ' let .Ok(step)=accept_promotion_child(base,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let next=promotion_next(step)']
 for q in qs:
  if not q['archive']:continue
  z=q['expected'];r=next(i for i,v in a['candidates'].items()if v['raw']==q['raw'])
  model='next'if q['archive']==691 else'parent'if q['main']else'orphan'if q['orphans']else'strict'if q['limits']['strict']else'base'
  t+=[' let .Ok(v)=review_archived_postflight('+model+',raw'+str(r)+',.High,'+str(q['allow']).lower()+',Rbf.'+q['rbf']+') else{assert false;return}',
  ' assert v.row=='+str(q['archive'])+'&&v.root=='+hid(a['old_root']if q['archive']==688 else a['new_root'])+'&&v.full_hash=='+hid(a['candidates'][r]['full'])+'&&!v.current_admission']
  t+=assertions(q,z,'v.original')
  if q['candidate']['consensus']=='Missing':t+=[' assert v.rooted_rule==.Some(Rule.MissingAvailability)&&!v.genuine_signature_verified']
  elif q['candidate']['consensus']=='OtherError':t+=[' assert v.rooted_rule==.Some(Rule.CoinbaseMaturity)&&!v.genuine_signature_verified']
  elif z['status']in ('Duplicate','AlreadyAccepted'):t+=[' assert !v.genuine_signature_verified&&v.rooted_rule.is_none()']
  else:t+=[' assert v.genuine_signature_verified&&v.rooted_rule.is_none()']
 t+=[' let bad=raw689.clone();bad[55]=bad[55]^1u8;let .Ok(v)=review_archived_postflight(base,bad,.High,true,.Allowed) else{assert false;return}',
 ' assert v.original.status==PostStatus.ConsensusError&&v.rooted_rule==.Some(Rule.InvalidSignature(0))&&!v.genuine_signature_verified&&v.original.main.len()==0&&v.original.orphans.len()==0',
 ' let .Ok(v)=review_archived_postflight(parent,raw694,.High,true,.Allowed) else{assert false;return};assert v.original.status==PostStatus.ConsensusError&&v.rooted_rule==.Some(Rule.AwaitingParentContext)&&!v.genuine_signature_verified&&v.original.main.len()==1&&v.original.orphans.len()==0',
 ' let .Ok(pr)=accept_promotion_child(orphan,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let .Ok(v)=inspect_promotion(promotion_next(pr)) else{assert false;return};assert v.ready==1&&v.orphan==0&&v.row==691&&pr.receipt.promoted==['+hid(a['candidates']['694']['id'])+']',
 ' let .Ok(v)=review_archived_postflight(next,raw694,.High,true,.Allowed) else{assert false;return};assert v.original.status==PostStatus.InsertedMain&&v.original.main.len()==1&&v.original.orphans.len()==0',
 ' let .Ok(old)=inspect_promotion(orphan) else{assert false;return};assert old.row==688&&old.ready==0&&old.orphan==1',
 '}']
 return '\n'.join(t)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--rerun-rust',action='store_true');o=p.parse_args()
 for n,h in ref.items():assert sha(R/n)==h,n
 a=json.loads((PROM/'promotion-oracle.json').read_text());qs=cases(a);want=[]
 for q in qs:q['expected']=oracle(q);want.append(line(q,q['expected']))
 fs=stage_ref(qs);hashes={n:hashlib.sha256(v.encode()).hexdigest()for n,v in fs.items()}
 if o.check and not o.rerun_rust:old=json.loads((H/'postflight-oracle.json').read_text());native=old['rust_lines'];ver=old['rustc']
 else:native,ver=prev['prev']['rust_run'](fs)
 assert len(native)==len(want)
 for g,w in zip(native,want):assert g==w,(g,w)
 data=dict(scope='original ordered mempool post-validation logical projection; no live writes',reference_sha256=ref,reference_stage_hashes=hashes,prior_promotion_sha256=sha(PROM/'promotion-oracle.json'),rustc=ver,cases=qs,rust_lines=native)
 for n,v in [('postflight-oracle.json',json.dumps(data,indent=2,sort_keys=True)+'\n'),('postflight_tests.blood',test_source(qs,a))]:
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('verified',len(qs),'actual original Rust and independent Python postvalidation cases; fresh Rust',not o.check or o.rerun_rust)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Independent RBF descriptor oracle and compiled original Rust methods."""
import argparse,gzip,hashlib,json,os,re,runpy,shutil,struct,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;OLD=P/'archive-mempool-expiration'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(OLD/'SOURCE-SHA256.txt')=='4a00345685e3128b22310c5e49d414557ea84a0e83b0afc4d94dd744e66a86ba'
for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
 h,n=l.split('  ');assert sha(OLD/n)==h,n
prev=runpy.run_path(str(OLD/'generate.py'),run_name='prior_expiry')
e,hx,desc,main_room,rl,bl,initial,cfg,clock,sid,ids,arr,truth=([prev[k]for k in ('e','hx','desc','main_room','rl','bl','initial','cfg','clock','sid','ids','arr','truth')])
ref={**prev['ref'],
'mining/src/mempool/replace_by_fee.rs':'8891f13fd76362fdac6fb45b20dc465b9d7f82f3cda0908d370e66c93a41974e',
'mining/src/mempool/model/utxo_set.rs':'7c0307d1ffce24c65c4b320a8e261f40c6b7483c407396f2aa726af0bfd07ca2',
'mining/src/mempool/mod.rs':None,
}
# Explicit byte pins below, don't derive newly untrusted source hashes.
ref['mining/src/mempool/mod.rs']='a3db4fd5a3921f86f3676eb0d57e2e3b8dccdd6b90c362922ec18ee2185bc0ad'
CORPUS={
'goref-1060-tx-265-blocks':'f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055',
'goref-notx-5000-blocks':'6447382735fc5b4f7f1e7d54f67a3c63e76935694a3ecab32b60937a52447077',
'goref_custom_pruning_depth':'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'}
def bits(x):return struct.unpack('<Q',struct.pack('<d',x))[0]
def rate(x):return float(x['fee'])/float(x['mass'])
def survey():
 out={}
 for name,digest in CORPUS.items():
  p=R/'testing/integration/testdata/dags_for_json_tests'/name/'blocks.json.gz';assert sha(p)==digest
  spends=set();repeated=0;txs=0
  with gzip.open(p,'rt')as f:
   next(f)
   for line in f:
    for t in json.loads(line).get('transactions',[])[1:]:
     if not t['inputs']:continue
     txs+=1
     for i in t['inputs']:
      q=i['previousOutpoint'];k=q['transactionId'],q['index'];repeated+=k in spends;spends.add(k)
  assert repeated==0;out[name]=dict(sha256=digest,ordinary_transactions=txs,unique_outpoints=len(spends),repeated_outpoints=repeated)
 return out
def oracle(q):
 p=q['new'];v={x['id']:x for x in q['main']};orph=sorted(x['id']for x in q['orphans']);cache={i for i,_ in q['cache']};dup='AlreadyAccepted'if p['id']in cache else'Duplicate'if p['id']in v else'Pass'
 own=[];seen=set();removed=set();ret=None;thr=None;prebad=None;exebad=None;arg=None;policy=q['policy']
 if dup!='Pass':pre=count=exe=dup
 else:
  for i,j in p['inputs']:
   for k,x in v.items():
    if k!=p['id'] and k not in seen and (i,j)in map(tuple,x['inputs']):
     own.append(dict(owner=k,point=[i,j],rate_bits=None if k in q['missing']else bits(rate(x))));seen.add(k);break
  n=len(own);count='Forbidden'if policy=='Forbidden'and n else'NoDoubleSpend'if policy=='Mandatory'and n==0 else'TooManyOwners'if policy=='Mandatory'and n>1 else'Pass'
  pre=exe=count
  if q['known']:arg=bits(rate(p))
  if count=='Forbidden':prebad=exebad=own[0]['owner']
  if count=='Pass'and n:
   maxrate=0.
   for o in own:
    if o['rate_bits']is None:pre='MissingOwnerRate';prebad=o['owner'];break
    maxrate=max(maxrate,rate(v[o['owner']]))
   if pre=='Pass':thr=bits(maxrate)
   if q['context']:
    for z in own:
     k=z['owner']
     if not q['known']:exe='MissingIncomingRate';exebad=k;break
     if z['rate_bits']is None:exe='MissingOwnerRate';exebad=k;break
     if not rate(p)>rate(v[k]):exe='RateNotHigher';exebad=k;break
    if exe=='Pass':
     ret=own[0]['owner']
     for z in own:
      k=z['owner'];removed|={k}|desc(v,k)
  if not q['context']:exe='ContextBlocked';exebad=None
 remaining=sorted(v.keys()-removed);lost=sorted({i for i,_ in p['inputs']} & removed);room=None
 if q.get('room')and exe=='Pass':
  room=main_room({k:v[k]for k in remaining},p,q['count'],q['bytes_limit'])
 return dict(owners=own,pre=pre,count=count,exec=exe,threshold_bits=thr,incoming_bits=arg,prebad=prebad,exebad=exebad,returned=ret,removed=sorted(removed),remaining=remaining,orphans=orph,lost=lost,room=room)
def rust_status(status,owner):
 if status in ('Forbidden','MissingOwnerRate','MissingIncomingRate','RateNotHigher'):return 'DoubleSpend:'+owner
 return status
def rust_line(q,z):
 cap=''if z['room']is None else ('Pass:'+','.join(z['room']['selected'])if z['room']['enough'] else 'Full')
 return '|'.join([q['name'],rust_status(z['pre'],z['prebad']),rust_status(z['count'],z['owners'][0]['owner']if z['owners']else None),rust_status(z['exec'],z['exebad']),','.join(f'{x["owner"]}:{x["point"][0]}:{x["point"][1]}'for x in z['owners']),str(z['threshold_bits'])if z['threshold_bits']is not None else'',z['returned']or'',','.join(z['removed']),','.join(z['remaining']),','.join(z['orphans']),cap])
def extract(p,name):
 s=(R/p).read_text();m=re.search(r'^    (?:(?:pub\((?:crate|super)\)) )?fn '+name+r"(?:<'a>)?\(",s,re.M);assert m,(p,name)
 a=s.index('{',m.start());i=a+1;l=1
 while l:l+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[m.start():i].replace('pub(super) fn','pub(crate) fn',1)
def stage_ref(qs):
 files={n:prefix+'\n'+'\n'.join(extract(p,h)for h in names.split())+'\n}\n'for n,(p,prefix,names)in prev['methods'].items()}
 # Add original orphan removal update and main owner methods to prior std adapter.
 x=files['orphan_methods.rs'].rstrip();files['orphan_methods.rs']=x[:-1]+'\n'+ '\n'.join(extract('mining/src/mempool/model/orphan_pool.rs',n)for n in ('remove_redeemers_of','update_orphans_after_transaction_removed'))+'\n}\n'
 x=files['main_methods.rs'].rstrip();files['main_methods.rs']=x[:-1]+'\n'+'\n'.join(extract('mining/src/mempool/model/transactions_pool.rs',n)for n in ('check_double_spends','get_double_spend_transaction_ids','get_double_spend_owner'))+'\n}\n'
 files['spenders_methods.rs']='impl MempoolOutpointSpenders {\n'+'\n'.join(extract('mining/src/mempool/model/utxo_set.rs',n)for n in ('new','add_transaction','remove_transaction','get_outpoint_owner_id','check_double_spends','get_first_double_spend','get_double_spend_transaction_ids'))+'\n}\n'
 files['rbf_methods.rs']='impl Mempool {\n'+'\n'.join(extract('mining/src/mempool/replace_by_fee.rs',n)for n in ('get_replace_by_fee_constraint','validate_replace_by_fee_policy_constraints','execute_replace_by_fee','get_double_spend_feerate','validate_double_spending_transaction'))+'\n'+'\n'.join(extract('mining/src/mempool/validate_and_insert_transaction.rs',n)for n in ('validate_transaction_unacceptance','validate_transaction_not_duplicate','get_orphan_transaction_rbf_policy'))+'\n'+extract('mining/src/mempool/remove_transaction.rs','remove_transaction')+'\n}\n'
 old=(OLD/'reference_adapter.rs').read_text().replace('use std::sync::atomic','use std::sync::Arc;\nuse std::sync::atomic',1)
 old=old.replace('enum TxRemovalReason{MakingRoom,Expired}','enum TxRemovalReason{MakingRoom,Expired,Muted,DoubleSpend,ReplacedByFee}')
 old=old.replace('RejectMempoolIsFull\n}','RejectMempoolIsFull,RejectAlreadyAccepted(TransactionId),RejectDuplicate(TransactionId),RejectRbfNoDoubleSpend,RejectRbfTooManyDoubleSpendingTransactions,RejectDoubleSpendInMempool(TransactionOutpoint,TransactionId)\n}')
 old=old.replace('struct MutableTransaction{tx:Tx,','struct MutableTransaction{tx:Arc<Tx>,rate_present:bool,').replace('Some(self.fee as f64/self.mass as f64)','if self.rate_present{Some(self.fee as f64/self.mass as f64)}else{None}')
 old=old.replace('tx:Tx{id:id(i),inputs:ins,outputs:vec![();outputs]},fee,','tx:Arc::new(Tx{id:id(i),inputs:ins,outputs:vec![();outputs]}),rate_present:true,fee,')
 old=old.replace('struct TransactionsPool{config:Config,','struct TransactionsPool{spenders:MempoolOutpointSpenders,config:Config,')
 old=old.replace('let main=TransactionsPool{config:c,','let mut spenders=MempoolOutpointSpenders::new(); for x in &main {spenders.add_transaction(&x.mtx);} let main=TransactionsPool{spenders,config:c,')
 old=old.replace('include!("cases.rs");','include!("reference_extension.rs");')
 files['main.rs']=old
 files['reference_extension.rs']=(H/'reference_extension.rs').read_text()
 out=['fn main(){','assert_eq!(Mempool::get_orphan_transaction_rbf_policy(Priority::High),RbfPolicy::Forbidden);assert_eq!(Mempool::get_orphan_transaction_rbf_policy(Priority::Low),RbfPolicy::Allowed);']
 for q in qs:
  main=','.join(rl(x)for x in q['main']);orph=','.join(rl(x)for x in q['orphans']);cache=','.join(f'("{i}",{d})'for i,d in q['cache'])
  cfg=f'config({json.dumps(q["config"])},500,{q.get("count",64)},{q.get("bytes_limit",64000000000)},500000)'
  out.append(f'let c={cfg};let (t,o,a)=pools(c,vec![{main}],vec![{orph}],vec![{cache}],[0;5]);let mut m=Mempool{{config:c,transaction_pool:t,orphan_pool:o,accepted_transactions:a}};')
  missing=','.join(f'"{i}"'for i in q['missing'])
  out.append(f'run_rbf("{q["name"]}",&mut m,{rl(q["new"])},RbfPolicy::{q["policy"]},{truth(q["known"])},&[{missing}],{truth(q["context"])},{truth(q.get("room",False))});')
 out.append('}');files['rbf_cases.rs']='\n'.join(out)
 return files
def rust_run(files):
 rust=os.environ.get('RUSTC')or shutil.which('rustc')
 if not rust:raise SystemExit('RUSTC required for fresh original reference')
 ver=subprocess.check_output([rust,'--version'],text=True).strip()
 with tempfile.TemporaryDirectory(prefix='original-rbf-policy-')as t:
  p=Path(t)
  for n,val in files.items():(p/n).write_text(val)
  subprocess.run([rust,'--edition=2024','-C','opt-level=2','-Awarnings',str(p/'main.rs'),'-o',str(p/'run')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
  out=subprocess.check_output([str(p/'run')],text=True)
 return out.splitlines(),ver
def optid(v):return '.None' if v is None else '.Some('+sid(v)+')'
def bcheck(r,z,scope='Control'):
 out=[f' assert {r}.scope==PriorityScope.{scope}&&!{r}.current_admission',
 f' assert {r}.pre==RbfReviewStatus.{z["pre"]}&&{r}.count_only==RbfReviewStatus.{z["count"]}&&{r}.execute==RbfReviewStatus.{z["exec"]}',
 f' assert {r}.constraint_failed_owner=={optid(z["prebad"])}&&{r}.execute_failed_owner=={optid(z["exebad"])}&&{r}.returned_owner=={optid(z["returned"])}',
 f' assert {r}.main_removed=='+ids(z['removed'])+f'&&{r}.remaining_main=='+ids(z['remaining'])+f'&&{r}.remaining_orphans=='+ids(z['orphans'])+f'&&{r}.pending_parents_removed=='+ids(z['lost']),
 f' assert {r}.owners.len()=={len(z["owners"])}']
 for key,field in [('threshold_bits','threshold'),('incoming_bits','incoming_rate')]:
  b=z[key];out.append(f' assert {r}.{field}.is_none()'if b is None else f' assert std.f64.to_bits({r}.{field}.unwrap_or(-1.0))=={b}u64')
 for i,c in enumerate(z['owners']):
  out.append(f' assert {r}.owners[{i}].owner=='+sid(c['owner'])+f'&&{r}.owners[{i}].point==LifePoint{{id:'+sid(c['point'][0])+f',index:{c["point"][1]}}}')
  b=c['rate_bits'];out.append(f' assert {r}.owners[{i}].rate.is_none()'if b is None else f' assert std.f64.to_bits({r}.owners[{i}].rate.unwrap_or(-1.0))=={b}u64')
 return out
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--rerun-rust',action='store_true');o=a.parse_args()
 for p,h in ref.items():assert sha(R/p)==h,p
 corpus=survey();prior=P/'archive-mempool-priority-sequence/priority-oracle.json';assert sha(prior)=='2f7f1b16bf1b60aaff9049ccd9ece748eb0dabef31baba4598b4a7cb609bd7dc'
 x=json.loads(prior.read_text());z=json.loads((OLD/'lifecycle-oracle.json').read_text());ar=z['cases'][0]['main'];ao=z['cases'][0]['orphans'];child=z['cases'][1]
 byrow={r['row']:r for r in x['ready']};ad=x['descendant'];byid={r['id']:r for r in ar};d=next(r for r in ao if r['id']==ad['id']);r687=byid[byrow[687]['id']];r688=byid[byrow[688]['id']];r689=byid[byrow[689]['id']]
 cases=[]
 def q(name,main,new,policy='Allowed',orph=[],cache=[],known=True,missing=[],context=True,**kwargs):
  c=dict(name=name,main=main,orphans=orph,cache=cache,new=new,policy=policy,known=known,missing=missing,context=context,clock=[0]*5,config=prev['default'],**kwargs)
  c['expected']=oracle(c);cases.append(c)
 # Actual original signed candidates and true missing outpoint. The Rust
 # descriptor compare does not authorize signatures; Blood verifies later.
 q('archive_empty',[],r687,archive=688)
 for p in ['Forbidden','Allowed','Mandatory']:q('archive_distinct_'+p,[r687,r688],r689,p,archive=688)
 q('archive_duplicate',[r687,r688],r687,archive=688,known=False,context=False)
 q('archive_missing_parent',[r687,r688],d,archive=688,known=False,context=False)
 q('archive_waiting_parent',[r687,r688,r689],d,archive=688,known=False,context=False)
 q('archive_already_accepted',[],r689,cache=child['cache'],archive=691,known=False,context=False)
 q('archive_descendant_rooted',[],child['main'][0],cache=child['cache'],archive=691)
 A=e(1,[(100,0),(100,1)],fee=30,mass=100,outputs=2)
 B=e(2,[(1,0)],high=True,fee=100,mass=100)
 C=e(3,[(101,0)],fee=60,mass=100)
 D=e(4,[(2,0),(3,0)],fee=20,mass=100)
 E=e(5,[(105,0)],high=True,fee=100,mass=100)
 O=e(9,[(1,1),(109,0)],high=True)
 main=[A,B,C,D,E];one=e(10,[(100,1),(100,0)],fee=31);two=e(11,[(101,0),(100,1),(100,0)],fee=61)
 q('forbidden_first',main,two,'Forbidden',orph=[O])
 q('mandatory_same_owner_two_points',main,one,'Mandatory',orph=[O])
 q('mandatory_multiple_owners',main,two,'Mandatory')
 q('allowed_max_threshold',main,two,orph=[O])
 q('allowed_second_owner_fails_atomic',main,e(11,[(100,0),(101,0)],fee=40))
 q('allowed_equal_rate',main,e(12,[(100,0)],fee=30))
 q('absolute_fee_higher_rate_lower',main,e(13,[(100,0)],fee=50,mass=1000))
 q('allowed_overlap_removals',main,e(14,[(100,0),(1,0)],fee=150),orph=[O])
 q('allowed_missing_incoming',main,two,known=False)
 q('allowed_missing_owner',main,two,missing=[C['id']])
 q('allowed_missing_later_owner',main,two,missing=[A['id']])
 q('allowed_missing_context_count_only',main,two,context=False,known=False)
 q('mandatory_missing_context_multiple',main,two,'Mandatory',context=False,known=False)
 q('forbidden_missing_context',main,two,'Forbidden',context=False,known=False)
 q('duplicate_precedence',main,e(1,[(101,0)],fee=1000),'Mandatory')
 q('accepted_precedence',main,e(16,[(101,0)],fee=1000),'Mandatory',cache=[(hx(16),0)])
 q('no_conflict_unpopulated',main,e(17,[(117,0)],fee=0),known=False)
 q('no_conflict_mandatory',main,e(17,[(117,0)],fee=0),'Mandatory')
 q('f64_tie', [e(1,[(100,0)],fee=2**53,mass=1000)],e(2,[(100,0)],fee=2**53+1,mass=1000))
 q('post_rbf_room_failure',[A,E],e(18,[(100,0)],fee=100,bytes_=100),room=True,count=2,bytes_limit=20)
 q('post_rbf_room_success',[A,E],e(18,[(100,0)],fee=100,bytes_=10),room=True,count=2,bytes_limit=20)
 files=stage_ref(cases);hashes={n:hashlib.sha256(v.encode()).hexdigest()for n,v in files.items()}
 receipt=H/'rbf-oracle.json'
 if o.check and not o.rerun_rust:old=json.loads(receipt.read_text());native=old['rust_lines'];ver=old['rustc']
 else:native,ver=rust_run(files)
 expected=[rust_line(c,c['expected'])for c in cases]
 assert len(expected)==len(native)
 for got,want in zip(native,expected):assert got==want,(got,want)
 # Blood tests generated from same independent cases. Archive tests use
 # actual canonical raw publicly preserved bytes, no signing.
 tests=['namespace kaspa.mempool_validation','test "vm original rbf conflict and replacement controls" {',' assert orphan_priority_rbf(.High)==Rbf.Forbidden&&orphan_priority_rbf(.Low)==Rbf.Allowed']
 for i,c in enumerate(cases[9:]):
  tests += [f' let .Ok(model)={initial(c)} else{{assert false;return}}']
  new=bl(c['new']);p='Rbf.'+c['policy']
  if c.get('room'):
   tests += [f' let .Ok(room)=review_control_rbf_and_room(model,{new},{p},{c["count"]},{c["bytes_limit"]}) else{{assert false;return}}',
   ' let rr=room.policy']+bcheck('rr',c['expected'])
   room=c['expected']['room'];tests+=[' let .Some(v)=room.room else{assert false;return}',
    f' assert v.enough=={truth(room["enough"])}&&v.selected=='+ids(room['selected'])+'&&v.remaining=='+ids(room['remaining'])+'&&v.removed=='+ids(room['removed']),
    ' assert room.still_removed_after_capacity_failure=='+ids(c['expected']['removed']if not room['enough']else[])]
  else:
   tests += [f' let .Ok(rr)=review_control_rbf(model,{new},{p},RbfControlConditions{{incoming_populated:{truth(c["known"])},missing_owner_rates:'+ids(c['missing'])+f',context_ready:{truth(c["context"])}}}) else{{assert false;return}}']+bcheck('rr',c['expected'])
  tests+=[' assert lifecycle_graph(model).main_ids=='+ids(sorted(z['id']for z in c['main']))]
 tests+=[' let .Ok(model)='+initial(cases[9])+' else{assert false;return}',
 ' assert review_control_rbf(model,'+bl(one)+',.Allowed,RbfControlConditions{incoming_populated:true,missing_owner_rates:[[0u8;32]],context_ready:true}) is .Err(.WrongRoster)',
 ' assert review_control_rbf(model,'+bl(e(10,[(100,0),(100,0)]))+',.Allowed,RbfControlConditions{incoming_populated:true,missing_owner_rates:[],context_ready:true}) is .Err(.Bounds)',
 '}','test "native original archived rbf duplicate and verified parent review" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(pool)=new_fixture_pool(b,s,permissive_policy()) else{assert false;return}']
 for r in (687,688,689):tests+=[' let raw'+str(r)+':Vec<u8>='+arr(bytes.fromhex(byrow[r]['raw'])),f' let .Ok(c{r})=prepare(raw{r}) else{{assert false;return}}']
 tests+=[' let .Ok(dep)=prepare('+arr(bytes.fromhex(ad['raw']))+') else{assert false;return}']
 def arch(i,po,b,s,c,valid,rule):
  q=cases[i];rr=f'rr{i}'
  out=[f' let .Ok(v{i})=review_archived_rbf({po},{b},{s},{c},Rbf.{q["policy"]}) else{{assert false;return}}',
       f' assert v{i}.context_verified=={truth(valid)}&&v{i}.context_rule=='+('.None'if rule is None else'.Some(Rule.'+rule+')'),
       f' let {rr}=v{i}.policy']+bcheck(rr,q['expected'],'Archived')
  root=x['root']if q['archive']==688 else x['child691_root']
  out +=[f' assert {rr}.row==.Some({q["archive"]})&&{rr}.root=='+sid(root)]
  return out
 tests+=arch(0,'pool','b','s','c687',True,None)
 for r in [687,688]:
  tests+=[f' let .Ok(t)=submit_fixture(pool,b,s,c{r},Options{{allow_orphan:false,rbf:.Forbidden}}) else{{assert false;return}};pool=next_pool(t)']
 for i in [1,2,3]:tests+=arch(i,'pool','b','s','c689',True,None)
 tests+=arch(4,'pool','b','s','c687',False,'RejectDuplicate')
 # A bit-flip of an existing public signature is only a negative test:
 # id unchanged, full hash different, duplicate checked before signatures.
 tests+=[' let mutated=raw687.clone();mutated[55]=mutated[55]^1u8;let .Ok(mc)=prepare(mutated) else{assert false;return}',
 ' assert candidate_id(mc)==candidate_id(c687)&&candidate_full(mc)!=candidate_full(c687)',
 ' let .Ok(v)=review_archived_rbf(pool,b,s,mc,.Allowed) else{assert false;return};assert v.policy.pre==RbfReviewStatus.Duplicate&&!v.context_verified&&v.full_hash==candidate_full(mc)',
 ' let mutated2=raw689.clone();mutated2[55]=mutated2[55]^1u8;let .Ok(mc2)=prepare(mutated2) else{assert false;return}',
 ' let .Ok(v)=review_archived_rbf(pool,b,s,mc2,.Allowed) else{assert false;return};assert v.context_rule==.Some(Rule.InvalidSignature(0))&&!v.context_verified&&v.policy.execute==RbfReviewStatus.ContextBlocked']
 tests+=arch(5,'pool','b','s','dep',False,'MissingAvailability')
 tests+=[' let .Ok(ot)=submit_fixture(pool,b,s,dep,Options{allow_orphan:true,rbf:.Forbidden}) else{assert false;return};let orphaned=next_pool(ot)',
 ' let .Ok(t)=submit_fixture(pool,b,s,c689,Options{allow_orphan:false,rbf:.Forbidden}) else{assert false;return};pool=next_pool(t)']
 tests+=arch(6,'pool','b','s','dep',False,'AwaitingParentContext')
 tests+=[' let .Ok(proof)=kaspa.historical_indexed.accept_child(b,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let cb=kaspa.historical_indexed.child_bound(proof);let .Ok(cs)=kaspa.utxo_availability.from_archive(cb) else{assert false;return}',
 ' let .Ok(cp)=new_fixture_pool(cb,cs,permissive_policy()) else{assert false;return}',
 ' let .Ok(ac)=register_archive_accepted(cp,proof) else{assert false;return}']
 tests+=arch(7,'ac','cb','cs','c689',False,'RejectAlreadyAccepted')
 tests+=arch(8,'ac','cb','cs','dep',True,None)
 tests+=[' let .Ok(v)=retry_orphan(orphaned,ac,cb,cs,dep.id,Options{allow_orphan:false,rbf:.Forbidden}) else{assert false;return};assert ready_count(next_pool(v))==1',
 ' assert ready_count(pool)==3&&orphan_count(orphaned)==1&&accepted_count(ac)==4&&ready_count(ac)==0',
 ' assert review_archived_rbf(ac,b,s,dep,.Allowed) is .Err(.WrongRoot)','}']
 result=dict(scope='offline RBF exact policy on real signed archival nonconflict/duplicate and synthetic conflicts; no signatures, submission, state writes or current admission',refs=ref,corpus_survey=corpus,prior_lifecycle_sha256=sha(OLD/'lifecycle-oracle.json'),prior_priority_sha256=sha(prior),rustc=ver,reference_stage_hashes=hashes,cases=cases,rust_lines=native)
 for n,v in {'rbf-oracle.json':json.dumps(result,indent=2,sort_keys=True)+'\n','rbf_tests.blood':'\n'.join(tests)+'\n'}.items():
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('verified',len(cases),'exact original Rust/Python cases; public original distinct conflicting outpoints=0; fresh Rust',not o.check or o.rerun_rust)
if __name__=='__main__':main()

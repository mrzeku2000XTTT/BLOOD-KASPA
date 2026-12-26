#!/usr/bin/env python3
"""Compiled original ID/fee selection validation loop and independent oracle."""
import argparse,copy,hashlib,json,runpy
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;OLD=P/'archive-mempool-block-event';PROM=P/'archive-orphan-promotion'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(OLD/'SOURCE-SHA256.txt')=='1e0e7dcf4ab991ad2242309c895de0196f91f605715dc36a1c5732a5fad8f2b6'
for l in(OLD/'SOURCE-SHA256.txt').read_text().splitlines():
 h,n=l.split('  ');assert sha(OLD/n)==h,n
prev=runpy.run_path(str(OLD/'generate.py'),run_name='selection_prior_block_event')
ref={**prev['ref'],
'mining/src/manager.rs':'c784b12d49a362feee87b237fc53fdd9c58fe4f24ea243ad95fb65a513bf26cc',
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
}
pp=prev['pp'];hx=pp['hx'];hid=pp['hid'];ids=pp['ids'];pt=pp['pt'];rst_candidate=pp['rst_candidate']
def en(i,points,fee=1,mass=100,high=False):return dict(id=hx(i),inputs=[(hx(k),j)for k,j in points],outputs=2,fee=fee,mass=mass,high=high,bytes=100,added=10)
def verdict(e,rule='Valid',lane=0,gas=0,fee=None):return dict(id=e['id'],rule=rule,lane=(bytes([lane])+bytes(19)).hex(),gas=gas,fee=e['fee']if fee is None else fee)
def q(name,main,values=None,budget=500000,lanes=50,gas=1000000000,tapes=None,max_attempts=5,scope='Control'):
 return dict(name=name,main=main,verdicts=values or[verdict(e)for e in main],budget=budget,lanes=lanes,gas=gas,tapes=tapes if tapes is not None else[[]],max_attempts=max_attempts,scope=scope)
def frontier(m):return sorted((v for v in m.values()if not any(k in m for k,_ in v['inputs'])),key=lambda e:((float(e['fee'])/float(e['mass']))**3,e['fee'],e['id']),reverse=True)
def desc(m,k):
 if k not in m:return set()
 todo=[k];seen={k}
 while todo:
  p=todo.pop()
  for i,v in m.items():
   if i not in seen and any(k==p for k,_ in v['inputs']):seen.add(i);todo.append(i)
 return seen
def oracle(q):
 m={e['id']:copy.deepcopy(e)for e in q['main']};v={x['id']:x for x in q['verdicts']};attempts=[];lines=[]
 for i,tape in enumerate(q['tapes']):
  mode='Standard'if i+1<q['max_attempts']else'Infallible';fr=frontier(m);fi=[x['id']for x in fr];total=sum(x['mass']for x in fr);branch='TakeAll'if total<=q['budget']else'Sequence'if total>4*q['budget']else'Unsupported';assert branch!='Unsupported'
  remaining=fi.copy()if branch=='TakeAll'else list(tape);assert len(set(remaining))==len(remaining)and set(remaining)<=set(fi)
  batches=[];chosen=[];fees=[];invalid=[];lanes={};mass=0;sample_count=len(remaining);rejects=0
  while True:
   selected=[]
   for k in remaining:
    x=v[k];lane=x['lane'];gas=x['gas'];ma=m[k]['mass']
    if branch=='Sequence'and mass+ma>q['budget']:continue
    if lane not in lanes and len(lanes)>=q['lanes']:continue
    usage=lanes.get(lane,[0,0]); 
    if usage[1]+gas>q['gas']:continue
    lanes[lane]=[usage[0]+1,usage[1]+gas];mass+=ma;selected.append(k)
   batches.append(selected.copy());remaining=[]if branch=='TakeAll'else[k for k in remaining if k not in selected]
   rejected=False
   for k in selected:
    x=v[k]
    if x['rule']=='Valid':chosen.append(k);fees.append(x['fee'])
    else:
     rejected=True;invalid.append(x);rejects+=1
     if branch=='Sequence':
      mass-=m[k]['mass'];l=lanes[x['lane']];l[0]-=1;l[1]-=x['gas']
      if l[0]==0:del lanes[x['lane']]
   if not rejected:break
  success=branch=='TakeAll'or rejects==0 or float(mass)>q['budget']*.8 or float(rejects)<sample_count*.2
  returned=success or mode=='Infallible';gone=set();missing=[];other=[]
  if not returned:
   for x in sorted(invalid,key=lambda v:v['id']):
    k=x['id']
    if x['rule']=='Missing':missing.append(k);rm={k}if k in m else set()
    else:other.append(k);rm=desc(m,k)
    gone|=rm
    for t in rm:m.pop(t)
  z=dict(mode=mode,branch=branch,frontier=fi,batches=batches,valid=chosen,fees=fees,invalid=invalid,success=success,returned=returned,removed=sorted(gone),missing_roots=missing,invalid_roots=other)
  attempts.append(z)
  lines.append('|'.join([q['name']+'_'+str(i),mode,branch,','.join(fi),'/'.join(','.join(b)for b in batches),','.join(chosen),','.join(map(str,fees)),','.join(x['id']+':'+x['rule']for x in invalid),str(success).lower(),str(returned).lower(),','.join(sorted(gone))]))
  if returned:
   assert i+1==len(q['tapes']);end=dict(ids=chosen,fees=fees,main=sorted(m),frontier=[x['id']for x in frontier(m)])
   lines.append('|'.join([q['name']+'_final',','.join(chosen),','.join(map(str,fees)),','.join(end['main']),','.join(end['frontier'])]));return dict(attempts=attempts,final=end),lines
 raise AssertionError('no return')
ref.update({
'mining/src/mempool/model/frontier/selectors.rs':'edc109d0cf29561c30f984dc33ee67e35fbe5f83b17b9224e3e3e2efdc0e020e',
'mining/src/mempool/model/frontier.rs':'44c2487ee19f19db645770807762a25688e82d2cbc1a382a06eb4bd5d33878e6',
'mining/src/block_template/policy.rs':'818521e01139e546f372ceb0ee20bc40567aa8e7ecbf876065d405ca356f2210',
'mining/src/block_template/builder.rs':'5e6f1f88323781cf8f3926b030f8f0bc4ac8d1a96fb17e8589f32ea58844f140',
})
def stage_ref(qs):
 fs=prev['stage_ref']([]);m=fs['main.rs'].replace('struct Config{','struct Config{maximum_build_block_template_attempts:u64,',1).replace('->Config{Config{','->Config{Config{maximum_build_block_template_attempts:5,',1)
 m=m.replace('struct Tx{','struct Tx{subnetwork_id:[u8;20],',1).replace('Tx{id:id(i),','Tx{subnetwork_id:[0;20],id:id(i),',1)
 fs['main.rs']=m.replace('Unorphaned,Accepted}','Unorphaned,Accepted,InvalidInBlockTemplate}')
 p=fs['reference_preflight.rs'].replace('enum TxRuleError{','enum TxRuleError{MissingTxOutpoints,FixtureInvalid,',1)
 p=p.replace('trait ConsensusApi{','trait ConsensusApi{fn get_virtual_state_approx_id(&self)->u64{0}fn build_block_template(&self,_:MinerData,_:Box<dyn TemplateTransactionSelector>,_:TemplateBuildMode)->Result<BlockTemplate,BlockRuleError>{unreachable!()}',1)
 fs['reference_preflight.rs']=p
 fs['reference_block_event.rs']=fs['reference_block_event.rs'].replace('include!("block_event_cases.rs");','include!("reference_selection.rs");')
 fs.pop('block_event_cases.rs',None);fs['reference_selection.rs']=(H/'reference_selection.rs').read_text()
 source=(R/'mining/src/mempool/model/frontier/selectors.rs').read_text();fs['original_selectors.rs']=source[source.index('type LaneId ='):source.index('struct TreeSelectorSelection')]
 ex=prev['prev']['prev']['extract']
 fs['original_selection_virtual.rs']='impl VirtualProcessor{\n'+ex('consensus/src/pipeline/virtual_processor/processor.rs','build_block_template')+'\n}'
 fs['original_selection_manager.rs']='impl MiningManager{\n'+ex('mining/src/manager.rs','get_block_template')+'\n}\nimpl BlockTemplateBuilder{\n'+ex('mining/src/block_template/builder.rs','new')+'\n'+ex('mining/src/block_template/builder.rs','build_block_template')+'\n}'
 def rt(e):return 'entry("'+e['id']+'",vec!['+','.join(f'("{k}",{j})'for k,j in e['inputs'])+f'],{e["outputs"]},{e["added"]},{str(e["high"]).lower()},{e["fee"]},{e["mass"]},{e["bytes"]})'
 def rid(v):return 'vec!['+','.join('id("'+i+'")'for i in v)+']'
 v=['fn main(){']
 for q in qs:
  main=','.join(rt(x)for x in q['main'])
  v+=['let cfg=config([86400,60,60000,60,10,120,10,10000],500,64,64000000000,500000);let(t,o,a)=pools(cfg,vec!['+main+'],vec![],vec![],[0;5]);let m=Mempool{counters:Arc::new(Counters::default()),config:cfg,transaction_pool:t,orphan_pool:o,accepted_transactions:a};']
  vv=','.join('("'+x['id']+'",'+str(list(bytes.fromhex(x['lane'])))+f',{x["gas"]},{["Valid","Missing","Invalid"].index(x["rule"])},{x["fee"]})'for x in q['verdicts'])
  v+=[f'run_selection("{q["name"]}",m,vec![{vv}],Policy{{max_block_mass:{q["budget"]},lanes_per_block_limit:{q["lanes"]},gas_per_lane_limit:{q["gas"]}}},vec!['+','.join(rid(x)for x in q['tapes'])+f'],{q["max_attempts"]});']
 v+=['}'];fs['selection_cases.rs']='\n'.join(v)+'\n'
 return fs
def cases(a):
 p=en(1,[(100,0)],fee=2);p2=en(2,[(101,0)],fee=3);dep=en(3,[(1,0)],fee=9,high=True)
 xs=[q('takeall_frontier_excludes_dependent',[p,p2,dep]),
 q('takeall_invalid_omitted_but_not_evicted',[p,p2,dep],[verdict(p,'Missing'),verdict(p2,'Invalid'),verdict(dep)]),
 q('takeall_lane_skip_not_reconsidered_after_rejection',[p,p2],[verdict(p,lane=1),verdict(p2,'Invalid',lane=2)],lanes=1)]
 r=[en(i,[(100+i,0)],fee=10-i)for i in range(1,10)]
 v=[verdict(e,'Missing'if e['id']==hx(1)else'Valid')for e in r]
 xs+=[q('sequence_reject_then_refill_without_eviction',r,v,budget=100,tapes=[[hx(1),hx(2),hx(3),hx(4),hx(5),hx(6)]])]
 r2=r+[en(10,[(1,0)],fee=10,high=True)]
 vv=[verdict(e,'Missing'if e['id']==hx(1)else'Valid')for e in r2]
 xs+=[q('sequence_missing_non_cascade_child_becomes_ready',r2,vv,budget=100,tapes=[[hx(1)],[hx(10)]]),
 q('sequence_invalid_cascades_high_child',r2,[verdict(e,'Invalid'if e['id']==hx(1)else'Valid')for e in r2],budget=100,tapes=[[hx(1)],[hx(2)]])]
 vv=[verdict(e,'Invalid'if i<5 else'Valid')for i,e in enumerate(r)]
 xs+=[q('fifth_infallible_returns_filtered_without_fifth_eviction',r,vv,budget=100,tapes=[[hx(i)]for i in range(1,6)])]
 r=[en(1,[(101,0)],fee=3,mass=90)]+[en(i,[(100+i,0)],fee=1,mass=1)for i in range(2,7)]+[en(i,[(100+i,0)],fee=10,mass=100)for i in range(7,12)]
 vv=[verdict(e,'Invalid'if e['id']==hx(1)else'Valid')for e in r]
 xs+=[q('sequence_exact_twenty_percent_unsuccessful',r,vv,budget=100,tapes=[[hx(i)for i in range(1,6)],[hx(7)]]),
 q('sequence_below_twenty_percent_retains_invalid',r,vv,budget=100,tapes=[[hx(i)for i in range(1,7)]])]
 r=[en(i,[(100+i,0)],fee=1,mass=100)for i in range(1,7)]
 xs+=[q('sequence_lane_gas_reject_releases_resources',r,[verdict(x,'Invalid'if i==0 else'Valid',lane=i%2,gas=7)for i,x in enumerate(r)],budget=100,lanes=1,gas=7,tapes=[[hx(i)for i in range(1,7)]])]
 def arc(i,side):
  z=a['candidates'][str(i)];sp=z[side+'_spend'];return dict(id=z['id'],inputs=[z['point']],outputs=len(sp['add']),fee=sp['fee'],mass=max(sp['storage'],sp['compute'],sp['transient']//2),high=True,bytes=0,added=a[side+'_daa'])
 stale=[arc(i,'new')for i in (691,694,710)]
 fresh=[arc(i,'old')for i in (687,688,689,690,710)]
 xs += [q('actual_stale_691_rollback_688',stale,[verdict(stale[0],'Invalid',fee=0),verdict(stale[1],'Missing',fee=0),verdict(stale[2])],scope='Archived'),
 q('actual_reconciled_688_root',fresh,scope='Archived')]
 return xs
def be(x):
 return 'LifeEntry{id:'+hid(x['id'])+',inputs:['+','.join(pt(p)for p in x['inputs'])+f'],output_count:{x["outputs"]},added:{x["added"]},priority:.'+('High'if x['high']else'Low')+f',fee:{x["fee"]},mass:{x["mass"]},bytes:{x["bytes"]}'+'}'
def bv(x):return 'SelectionVerdict{id:'+hid(x['id'])+',lane:'+hid(x['lane'])+f',gas:{x["gas"]},rule:SelectRule.{x["rule"]},fee:{x["fee"]}'+'}'
def assertions(q,z,expr):
 t=[' let v='+expr,' assert v.scope==PriorityScope.'+q['scope']+'&&!v.current_admission&&v.final_ids=='+ids(z['final']['ids'])+'&&v.final_fees=='+str(z['final']['fees'])+'&&v.final_main=='+ids(z['final']['main'])+'&&v.final_frontier=='+ids(z['final']['frontier'])+f'&&v.attempts.len()=={len(z["attempts"])}']
 for i,a in enumerate(z['attempts']):
  t+=[' let r=v.attempts['+str(i)+']',' assert r.mode==AuditMode.'+a['mode']+'&&r.branch==SelectorBranch.'+a['branch']+'&&r.frontier=='+ids(a['frontier'])+f'&&r.batches.len()=={len(a["batches"])}&&r.valid=='+ids(a['valid'])+'&&r.fees=='+str(a['fees'])+f'&&r.invalid.len()=={len(a["invalid"])}',
  ' assert r.successful=='+str(a['success']).lower()+'&&r.returned=='+str(a['returned']).lower()+'&&r.removed=='+ids(a['removed'])+'&&r.missing_roots=='+ids(a['missing_roots'])+'&&r.invalid_roots=='+ids(a['invalid_roots'])]
  for j,b in enumerate(a['batches']):t+=[' assert r.batches['+str(j)+'].ids=='+ids(b)]
  for j,x in enumerate(a['invalid']):t+=[' assert r.invalid['+str(j)+'].id=='+hid(x['id'])+f'&&r.invalid[{j}].rule==SelectRule.{x["rule"]}']
 return t
def test_source(qs,a):
 t=['namespace kaspa.mempool_validation','test "vm original selection validation retry controls" {',' let .Some(cfg)=source_life_defaults(1000) else{assert false;return};let clk=LifeClock{main_daa:0,main_ms:0,orphan_daa:0,cache_daa:0,cache_ms:0}']
 for q in qs:
  if q['scope']!='Control':continue
  t+=[' let .Ok(s)=lifecycle_control(['+','.join(be(x)for x in q['main'])+'],[],[],clk,cfg) else{assert false;return}',
  ' let .Ok(v)=review_control_selection_validation(s,['+','.join(bv(x)for x in q['verdicts'])+f'],SequencePolicy{{mass:{q["budget"]},lanes:{q["lanes"]},gas:{q["gas"]}}},['+','.join('SelectionTape{ids:'+ids(x)+'}'for x in q['tapes'])+f'],{q["max_attempts"]}) else{{assert false;return}}']
  t+=assertions(q,q['expected'],'v');t+=[' assert lifecycle_graph(s).main_ids=='+ids(sorted(x['id']for x in q['main']))]
 t+=[' let p='+be(en(1,[(100,0)],mass=200)),' let .Ok(s)=lifecycle_control([p],[],[],clk,cfg) else{assert false;return}',
 ' assert review_control_selection_validation(s,['+bv(verdict(en(1,[(100,0)],mass=200)))+'],SequencePolicy{mass:100,lanes:1,gas:10},[SelectionTape{ids:[]}],5) is .Err(.Unsupported)',
 '}','test "native actual selection validation retry reorg distinction" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(base)=open_promotion(b,s,permissive_policy()) else{assert false;return}']
 for i in (687,688,689,690,691,694,710,1984):t+=[' let raw'+str(i)+':Vec<u8>='+hid(a['candidates'][str(i)]['raw'])]
 t+=[' let .Ok(p)=observe_promotion(base,raw694) else{assert false;return}']
 for i in (1984,687,688,689,690,710):t+=[' let .Ok(p)=observe_promotion(p,raw'+str(i)+') else{assert false;return}']
 t+=[' let .Ok(fwd)=accept_promotion_child(p,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let .Ok(next)=observe_promotion(promotion_next(fwd),raw691) else{assert false;return}',
 ' let .Ok(back)=rollback_promotion_child(next) else{assert false;return}',
 ' assert review_archived_selection_reorg(base,back) is .Err(.WrongProof)',
 ' let .Ok(arch)=review_archived_selection_reorg(next,back) else{assert false;return}',
 ' assert arch.pre_rollback_root=='+hid(a['new_root'])+'&&arch.rolled_root=='+hid(a['old_root'])+'&&!arch.current_admission']
 t+=assertions(qs[-2],qs[-2]['expected'],'arch.stale');t+=assertions(qs[-1],qs[-1]['expected'],'arch.reconciled')
 t+=[' assert arch.stale_context.len()==3&&arch.reconciled_context.len()==5']
 for i,rule in [('691','CoinbaseMaturity'),('694','MissingAvailability'),('710',None)]:
  z=a['candidates'][i];t+=[' let q:Option<ArchiveCandidateAudit>=for x in arch.stale_context{if x.id=='+hid(z['id'])+'{break .Some(x.clone())}}else{.None};let .Some(q)=q else{assert false;return}',
  ' assert q.full_hash=='+hid(z['full'])+'&&q.old_mass==2036']
  if rule:t+=[' assert q.reason==.Some(Rule.'+rule+')&&!q.signature_verified&&q.checked_fee.is_none()&&q.checked_mass.is_none()']
  else:t+=[' assert q.reason.is_none()&&q.signature_verified&&q.checked_fee==.Some(2)&&q.checked_mass==.Some(2036)']
 t+=[' let .Ok(old)=inspect_promotion(next) else{assert false;return};assert old.row==691&&old.ready==3',
 ' let .Ok(new)=inspect_promotion(promotion_next(back)) else{assert false;return};assert new.row==688&&new.ready==5',
 '}']
 return '\n'.join(t)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--rerun-rust',action='store_true');o=p.parse_args()
 for n,h in ref.items():assert sha(R/n)==h,n
 a=json.loads((PROM/'promotion-oracle.json').read_text());qs=cases(a);exp=[]
 for q in qs:q['expected'],ls=oracle(q);exp+=ls
 fs=stage_ref(qs);hashes={n:hashlib.sha256(v.encode()).hexdigest()for n,v in fs.items()}
 if o.check and not o.rerun_rust:old=json.loads((H/'selection-oracle.json').read_text());native=old['rust_lines'];ver=old['rustc']
 else:native,ver=pp['rust_run'](fs)
 assert len(native)==len(exp)
 for g,w in zip(native,exp):assert g==w,(g,w)
 data=dict(scope='original offline ID/fee selection-validation loop; no actual block/job/nonce/header',reference_sha256=ref,reference_stage_hashes=hashes,prior_promotion_sha256=sha(PROM/'promotion-oracle.json'),rustc=ver,cases=qs,rust_lines=native)
 for n,v in [('selection-oracle.json',json.dumps(data,indent=2,sort_keys=True)+'\n'),('selection_review_tests.blood',test_source(qs,a))]:
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('verified',len(qs),'original Rust/Python selection retry cases',len(exp),'outputs; fresh Rust',not o.check or o.rerun_rust)
if __name__=='__main__':main()

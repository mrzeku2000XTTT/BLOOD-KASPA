#!/usr/bin/env python3
"""Original full notification callback/cache, independent synthetic and archived oracle."""
import argparse,copy,hashlib,json,runpy
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;OLD=P/'archive-mempool-postflight';PROM=P/'archive-orphan-promotion'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(OLD/'SOURCE-SHA256.txt')=='da04527b8315817e94e0287a562905d1907a346f586df0a681d6faec12abc37f'
for l in(OLD/'SOURCE-SHA256.txt').read_text().splitlines():
 h,n=l.split('  ');assert sha(OLD/n)==h,n
prev=runpy.run_path(str(OLD/'generate.py'),run_name='block_event_original_postflight')
ref=prev['ref']
pp=prev['prev']['prev'];hx=pp['hx'];out=pp['out'];slot=pp['slot'];provisional=pp['provisional'];enc=pp['enc'];row=pp['row'];snap=pp['snap'];hid=pp['hid'];ids=pp['ids'];pt=pp['pt'];bo=pp['bo'];bs=pp['bs'];bc=pp['bc'];rst_out=pp['rst_out'];rst_candidate=pp['rst_candidate']
MAX=2**64-1
def c(i,points,outputs=None,slots=None,high=False):return pp['c'](i,points,outs=outputs,slots=slots,high=high)
def notice(i,points=(),outputs=None):return dict(id=hx(i),inputs=[(hx(k),j)for k,j in points],outputs=outputs or[out(100)])
def block(daa,*tx):return dict(op='block',daa=daa,tx=[notice(250)]+list(tx))
def expire(daa,ms):return dict(op='expire',daa=daa,ms=ms)
def filt(*ids):return dict(op='filter',ids=list(ids))
def q(name,main=(),orphans=(),cache=(),ops=(),archive=False):return dict(name=name,main=list(main),orphans=list(orphans),cache=list(cache),ops=list(ops),archive=archive)
def desc(m,k):
 if k not in m:return set()
 todo=[k];seen={k}
 while todo:
  p=todo.pop(0)
  for id,x in m.items():
   if id not in seen and any(i==p for i,_ in x['inputs']):seen.add(id);todo.append(id)
 return seen
def oracle(q):
 m={x['id']:copy.deepcopy(x)for x in q['main']};o={x['id']:copy.deepcopy(x)for x in q['orphans']};cache=dict(q['cache']);clock=[0,0];numbers=[0,0,0,0,0,0,0,0];logs=[];steps=[]
 def snapshot():return dict(main=[copy.deepcopy(m[i])for i in sorted(m)],orphans=[copy.deepcopy(o[i])for i in sorted(o)],cache=[[i,cache[i]]for i in sorted(cache)],counters=numbers.copy(),clock=clock.copy())
 def cache_enc():return ','.join(f'{i}:{cache[i]}'for i in sorted(cache))
 def count_enc():return ','.join(map(str,numbers))
 for i,x in enumerate(q['ops']):
  tag=q['name']+'_'+str(i)
  if x['op']=='block':
   bm=set(m);bo_=set(o);gone=set();fills=[];released=[];ordinary=x['tx'][1:]
   for t in ordinary:
    k=t['id']
    if k not in o and k in m:
     parent=m.pop(k)
     for u in o.values():
      if any(i==k and j<len(parent['outputs'])for i,j in u['inputs']):
       for j,(p,_) in enumerate(u['inputs']):
        if p==k:u['slots'][j]=None
    owners=sorted({i for i,v in m.items()if set(map(tuple,t['inputs']))&set(map(tuple,v['inputs']))})
    for k2 in owners:
     rm=desc(m,k2);gone|=rm
     for j in rm:m.pop(j)
    o.pop(k,None)
    if k not in cache:numbers[1]+=1;numbers[2]+=len(t['inputs']);numbers[3]+=len(t['outputs'])
    cache[k]=x['daa']
    for j,s in enumerate(t['outputs']):
     key=(k,j)
     for oi,v in list(o.items()):
      if key not in map(tuple,v['inputs']):continue
      at=list(map(tuple,v['inputs'])).index(key)
      if v['slots'][at]is None:
       sl=provisional(s);v['slots'][at]=sl;fills.append(dict(id=oi,index=at,slot=sl,point=key))
       if all(a is not None for a in v['slots']):
        o.pop(oi);owner=next((p for pt_ in v['inputs']for p,main in m.items()if tuple(pt_)in map(tuple,main['inputs'])),None)
        kind='DroppedAlreadyAccepted'if oi in cache else'DroppedForbiddenConflict'if v['high']and owner else'NeedsPostValidation'
        released.append(dict(id=oi,kind=kind,candidate=copy.deepcopy(v),owner=owner,rbf='Forbidden'if v['high']else'Allowed'))
      break
   numbers[0]+=len(ordinary);numbers[4]=len(m);numbers[5]=sum(not any(i in m for i,j in v['inputs'])for v in m.values());numbers[6]=len(o);numbers[7]=len(cache)
   z=dict(op='block',notices=[t['id']for t in ordinary],removed_main=sorted(bm-set(m)),removed_orphans=sorted(bo_-set(o)),cascaded=sorted(gone),fills=fills,released=released,after=snapshot())
   line='|'.join([tag,'block',','.join(z['removed_main']),','.join(z['removed_orphans']),','.join(row(a['candidate'])for a in released if a['kind']=='NeedsPostValidation'),snap(m),snap(o),cache_enc(),count_enc()])
  elif x['op']=='expire':
   scanned=x['daa']>=min(MAX,clock[0]+10)and x['ms']>=min(MAX,clock[1]+10000);removed=[]
   if scanned:
    for k,d in list(cache.items()):
     if x['daa']>min(MAX,d+120):removed.append(k);del cache[k]
    clock=[x['daa'],x['ms']]
   z=dict(op='expire',scanned=scanned,removed=sorted(removed),after=snapshot())
   line='|'.join([tag,'expire',','.join(z['removed']),cache_enc(),','.join(map(str,clock)),count_enc()])
  else:
   unaccepted=[k for k in x['ids']if k not in cache];unknown=[k for k in unaccepted if k not in m and k not in o]
   z=dict(op='filter',unaccepted=unaccepted,unknown=unknown);line='|'.join([tag,'filter',','.join(unaccepted),','.join(unknown)])
  steps.append(z);logs.append(line)
 return steps,logs
def stage_ref(qs):
 files=prev['stage_ref']([])
 m=files['main.rs'].replace('ReplacedByFee,Unorphaned}','ReplacedByFee,Unorphaned,Accepted}')
 files['main.rs']=m
 e=files['reference_extension.rs'].replace('macro_rules! format {','macro_rules! format {(" favouring {}", $value:expr)=>{std::format!(" favouring {}",hx($value))};',1)
 files['reference_extension.rs']=e
 f=files['reference_postflight.rs'].replace('struct Counters{tx_evicted_counts:AtomicU64}','struct Counters{tx_evicted_counts:AtomicU64,block_tx_counts:AtomicU64,tx_accepted_counts:AtomicU64,input_counts:AtomicU64,output_counts:AtomicU64,ready_txs_sample:AtomicU64,txs_sample:AtomicU64,orphans_sample:AtomicU64,accepted_sample:AtomicU64}')
 f=f.replace('include!("postflight_cases.rs");','include!("reference_block_event.rs");')
 files['reference_postflight.rs']=f;files.pop('postflight_cases.rs',None);files['reference_block_event.rs']=(H/'reference_block_event.rs').read_text()
 ex=prev['prev']['extract'];methods=[
 ('Mempool','mining/src/mempool/handle_new_block_transactions.rs',['handle_new_block_transactions','remove_double_spends']),
 ('Mempool','mining/src/mempool/mod.rs',['unaccepted_transactions','unknown_transactions']),
 ('AcceptedTransactions','mining/src/mempool/model/accepted_transactions.rs',['add','len','unaccepted']),
 ('TransactionsPool','mining/src/mempool/model/transactions_pool.rs',['get_outpoint_owner_id','ready_transaction_count'])]
 files['block_event_methods.rs']='\n'.join('impl '+t+'{\n'+'\n'.join(ex(p,n)for n in ns)+'\n}'for t,p,ns in methods)+'\n'
 def rt(t):return 'notice("'+t['id']+'",vec!['+','.join(f'("{k}",{j})'for k,j in t['inputs'])+'],vec!['+','.join(rst_out(x)for x in t['outputs'])+'])'
 v=['fn main(){']
 for q in qs:
  mm=','.join(rst_candidate(t)for t in q['main']);oo=','.join(rst_candidate(t)for t in q['orphans']);aa=','.join(f'("{i}",{d})'for i,d in q['cache'])
  v+=[f'let cfg=config([86400,60,60000,60,10,120,10,10000],500,64,64000000000,500000);let(t,o,a)=pools(cfg,vec![{mm}],vec![{oo}],vec![{aa}],[0;5]);let mut m=Mempool{{counters:Arc::new(Counters::default()),config:cfg,transaction_pool:t,orphan_pool:o,accepted_transactions:a}};']
  for i,x in enumerate(q['ops']):
   tag=q['name']+'_'+str(i)
   if x['op']=='block':v+=[f'run_block("{tag}",&mut m,{x["daa"]},vec!['+','.join(rt(t)for t in x['tx'])+']);']
   elif x['op']=='expire':v+=[f'run_cache("{tag}",&mut m,{x["daa"]},{x["ms"]});']
   else:v+=[f'run_filter("{tag}",&m,vec!['+','.join(f'id("{k}")'for k in x['ids'])+']);']
 v+=['}'];files['block_event_cases.rs']='\n'.join(v)+'\n'
 return files
def cases(a,blocks,ids_by_row):
 pk=out(100,script='20'+'01'*32+'ac');alt=out(101,script='21'+'02'*33+'ab')
 p=c(1,[(100,0)],outputs=[pk,alt]);child=c(2,[(1,0)],slots=[slot(pk)],high=True);orph=c(3,[(1,1),(101,0)],slots=[slot(alt),None],high=True)
 xs=[q('index_zero_ignored',[p],ops=[dict(op='block',daa=10,tx=[notice(1,[(100,0)],[pk,alt])]),filt(hx(1),hx(1),hx(99))]),
 q('accepted_main_non_cascade_and_orphan_refill',[p,child],[orph],ops=[block(10,notice(1,[(100,0)],[pk,alt])),filt(hx(1),hx(2),hx(3),hx(99))]),
 q('accepted_orphan_preserve_child',orphans=[c(1,[(100,0)],outputs=[pk]),c(2,[(1,0)],high=True)],ops=[block(10,notice(1,[(100,0)],[pk])),filt(hx(1),hx(2))]),
 q('accepted_other_double_spend_main_cascade',[p,child],orphans=[orph],ops=[block(10,notice(9,[(100,0)],[pk])),filt(hx(1),hx(2),hx(3),hx(9))]),
 q('two_conflict_owners_dedup',[p,c(2,[(101,0)],outputs=[pk]),c(3,[(1,0),(2,0)],high=True)],ops=[block(10,notice(9,[(100,0),(101,0)],[pk]))]),
 q('output_release_high_conflict_low_allowed',[c(11,[(1,0)]),c(12,[(1,1)])],orphans=[c(2,[(1,0)],high=True),c(3,[(1,1)])],ops=[block(10,notice(1,[(100,0)],[pk,alt]))]),
 q('release_already_accepted_cache_drop',orphans=[c(2,[(1,0)],high=True)],cache=[(hx(2),2)],ops=[block(10,notice(1,[(100,0)],[pk]))]),
 q('released_then_accepted_same_batch',orphans=[c(2,[(1,0)],high=True)],ops=[block(10,notice(1,[(100,0)],[pk]),notice(2,[(1,0)],[alt])),filt(hx(2),hx(2),hx(1),hx(99))]),
 q('repeat_refresh_counts_and_strict_cache_expiry',ops=[block(10,notice(1,[(100,0)],[pk])),block(20,notice(1,[(100,0)],[pk])),block(20,notice(2,[(101,0)],[alt])),
  filt(hx(1),hx(2),hx(99),hx(99)),expire(140,10000),expire(141,19999),expire(150,19999),expire(150,20000),filt(hx(1),hx(2),hx(1),hx(99))]),
 q('clock_daa_regressions',ops=[block(10,notice(1,[(100,0)],[pk])),expire(130,10000),expire(129,20000),expire(140,9999),expire(140,20000),filt(hx(1))])]
 def arc(i):
  t=a['candidates'][str(i)];b=blocks[i]['transactions'][1];u=t['old_input']
  output=lambda q:out(q['value'],int.from_bytes(bytes.fromhex(q['scriptPublicKey'])[:2],'little'),q['scriptPublicKey'][4:])
  return dict(id=t['id'],inputs=[t['point']],outputs=[output(o)for o in b['outputs']],slots=[None if u is None else dict(output=out(u['value'],u['version'],u['script']),daa=u['daa'],coinbase=u['coinbase'],kind='RootedArchive')],high=True)
 def original_notice(r,j):
  t=blocks[r]['transactions'][j];return dict(id=ids_by_row[r][j],inputs=[(i['previousOutpoint']['transactionId'],i['previousOutpoint']['index'])for i in t['inputs']],
 outputs=[out(x['value'],int.from_bytes(bytes.fromhex(x['scriptPublicKey'])[:2],'little'),x['scriptPublicKey'][4:])for x in t['outputs']])
 old=[arc(i)for i in (687,688,689,690,710)];orph=[arc(i)for i in (694,1984)]
 ops=[]
 for row_ in a['merge_order']:
  accepted=[t for t in a['accepted']if t['row']==row_]
  tx=[original_notice(row_,0)]+[original_notice(row_,t['ordinal'])for t in accepted]
  assert [t['id']for t in tx[1:]]==[t['id']for t in accepted]
  ops.append(dict(op='block',daa=a['new_daa'],tx=tx))
 k=a['candidates']['689']['id'];query=filt(k,k,a['candidates']['694']['id'],a['candidates']['710']['id'])
 xs +=[q('actual_archive_forward_and_equal_age',old,orph,ops=ops+[query,expire(810,10000),query],archive=True),
       q('actual_archive_forward_and_past_age',old,orph,ops=ops+[expire(811,10000),query],archive=True)]
 return xs
def bnotice(t):return 'BlockNoticeTx{id:'+hid(t['id'])+',inputs:['+','.join(pt(p)for p in t['inputs'])+'],outputs:['+','.join(bo(o)for o in t['outputs'])+']}'
def bcaches(v):return '['+','.join('CacheEntry{id:'+hid(k)+f',added:{d}'+'}'for k,d in v)+']'
def counters(expr,v):return ' assert '+'&&'.join(f'{expr}.{k}=={n}'for k,n in zip(['seen','newly_accepted','inputs','outputs','main','ready','orphans','cached'],v))
def check_snapshot(z,expr,scope):
 t=[' let v='+expr,' assert v.scope==PopScope.'+scope+'&&!v.current_admission',counters('v.counters',z['counters']),
 f' assert v.main.len()=={len(z["main"])}&&v.orphans.len()=={len(z["orphans"])}&&v.cache.len()=={len(z["cache"])}&&v.clock.cache_daa=={z["clock"][0]}&&v.clock.cache_ms=={z["clock"][1]}']
 for typ in ['main','orphans']:
  for j,x in enumerate(z[typ]):t+=[' assert be_test_candidate(v.'+typ+f'[{j}],'+bc(x)+')']
 for j,(k,d)in enumerate(z['cache']):t+=[' assert v.cache['+str(j)+'].id=='+hid(k)+f'&&v.cache[{j}].added=={d}']
 return t
def check_notice(z,expr,scope):
 t=[' let r='+expr,' assert r.notices=='+ids(z['notices'])+'&&r.removed_main=='+ids(z['removed_main'])+'&&r.removed_orphans=='+ids(z['removed_orphans'])+'&&r.cascaded=='+ids(z['cascaded'])+'&&!r.current_admission',
 f' assert r.fills.len()=={len(z["fills"])}&&r.released.len()=={len(z["released"])}']
 for j,x in enumerate(z['fills']):
  sl=x['slot'];t+=[' assert r.fills['+str(j)+'].orphan=='+hid(x['id'])+f'&&r.fills[{j}].input=={x["index"]}&&r.fills[{j}].slot.point=='+pt(x['point'])+f'&&r.fills[{j}].slot.daa==std.u64.MAX&&r.fills[{j}].slot.kind==SlotKind.Provisional&&!r.fills[{j}].slot.coinbase&&pop_output_eq(r.fills[{j}].slot.output,'+bo(sl['output'])+')']
 for j,x in enumerate(z['released']):
  t+=[' assert r.released['+str(j)+'].id=='+hid(x['id'])+f'&&r.released[{j}].kind==ReleaseKind.{x["kind"]}&&r.released[{j}].rbf==Rbf.{x["rbf"]}&&r.released[{j}].first_conflict=='+('.None'if x['owner']is None else'.Some('+hid(x['owner'])+')')+f'&&be_test_candidate(r.released[{j}].candidate,'+bc(x['candidate'])+')']
 t+=check_snapshot(z['after'],'inspect_block_events(block_event_next(r))',scope)
 return t
def test_source(qs,a):
 t=['namespace kaspa.mempool_validation','priv fn be_test_candidate(a:PopCandidate,b:PopCandidate)->bool{if a.id!=b.id||a.priority!=b.priority||a.inputs!=b.inputs||a.slots.len()!=b.slots.len()||a.outputs.len()!=b.outputs.len(){return false};for i in 0..a.outputs.len(){if !pop_output_eq(a.outputs[i],b.outputs[i]){return false}};for i in 0..a.slots.len(){if a.slots[i] is .Some(x){let .Some(y)=b.slots[i] else{return false};if x.point!=y.point||x.daa!=y.daa||x.coinbase!=y.coinbase||x.kind!=y.kind||!pop_output_eq(x.output,y.output){return false}}else if b.slots[i].is_some(){return false}};true}',
 'test "vm original block-notice and cache controls" {',' let .Some(cfg)=source_life_defaults(1000) else{assert false;return};let clk=LifeClock{main_daa:0,main_ms:0,orphan_daa:0,cache_daa:0,cache_ms:0}']
 for q in qs:
  if q['archive']:continue
  t+=[' let .Ok(s)=block_event_control(['+','.join(bc(x)for x in q['main'])+'],['+','.join(bc(x)for x in q['orphans'])+'],'+bcaches(q['cache'])+',clk,cfg) else{assert false;return}']
  for x,z in zip(q['ops'],q['expected']):
   if x['op']=='block':
    t+=[' let .Ok(r)=notify_control_block(s,['+','.join(bnotice(x)for x in x['tx'])+f'],{x["daa"]}) else{{assert false;return}}']
    t+=check_notice(z,'r','Control');t+=[' s=block_event_next(r)']
   elif x['op']=='expire':
    t+=[f' let .Ok(e)=expire_control_notice_cache(s,{x["daa"]},{x["ms"]}) else{{assert false;return}}',
    ' assert e.scanned=='+str(z['scanned']).lower()+'&&e.removed=='+ids(z['removed'])+'&&!e.current_admission',
    ' s=block_cache_after_expiry(e)'];t+=check_snapshot(z['after'],'inspect_block_events(s)','Control')
   else:
    t+=[' let .Ok(u)=block_cache_unaccepted(s,'+ids(x['ids'])+') else{assert false;return};assert u=='+ids(z['unaccepted']),
    ' let .Ok(u)=block_cache_unknown(s,'+ids(x['ids'])+') else{assert false;return};assert u=='+ids(z['unknown'])]
 t+=['}','test "native actual accepted block-notice and cache reorg lifecycle" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(base)=open_promotion(b,s,permissive_policy()) else{assert false;return}']
 for i in (687,688,689,690,710,694,1984):t+=[' let raw'+str(i)+':Vec<u8>='+hid(a['candidates'][str(i)]['raw'])]
 t+=[' let .Ok(p)=observe_promotion(base,raw694) else{assert false;return}']
 for i in (1984,687,688,689,690,710):t+=[' let .Ok(p)=observe_promotion(p,raw'+str(i)+') else{assert false;return}']
 t+=[' let .Ok(fwd)=accept_promotion_child(p,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let .Ok(back)=rollback_promotion_child(promotion_next(fwd)) else{assert false;return}',
 ' assert review_archive_block_lifecycle(base,fwd,back,raw689) is .Err(.WrongProof)',
 ' let .Ok(arch)=review_archive_block_lifecycle(p,fwd,back,raw689) else{assert false;return}',
 ' assert arch.before_root=='+hid(a['old_root'])+'&&arch.after_root=='+hid(a['new_root'])+'&&arch.rollback_root=='+hid(a['old_root'])+'&&!arch.current_admission&&arch.source_ids=='+ids([x['id']for x in a['accepted']])+'&&arch.own_unapplied==['+hid(a['candidates']['691']['id'])+']',
 ' assert arch.rollback_candidate=='+hid(a['candidates']['689']['id'])+'&&arch.rollback_rooted_valid&&arch.rollback_fee==.Some(2)&&arch.rollback_mass==.Some(2036)&&arch.rollback_original_cache_blocks&&arch.eligible_after_cache_expiry',
 ' assert arch.notifications.len()==4&&arch.released.len()==1&&arch.released[0].id=='+hid(a['candidates']['694']['id'])+'&&arch.released[0].original_kind==ReleaseKind.NeedsPostValidation&&arch.released[0].actual_ready&&arch.released[0].signature_verified&&arch.released[0].fee==.Some(2)&&arch.released[0].mass==.Some(2036)']
 for i,z in enumerate(qs[-2]['expected'][:4]):t+=check_notice(z,'arch.notifications['+str(i)+']','ArchiveComparison')
 t+=check_snapshot(qs[-2]['expected'][3]['after'],'arch.original_after','ArchiveComparison')
 ze=qs[-2]['expected'][-2];zp=qs[-1]['expected'][-2]
 for name,z in [('cache_age_equal',ze),('cache_age_past',zp)]:
  t+=[' assert arch.'+name+'.scanned&&arch.'+name+'.removed=='+ids(z['removed'])]
  t+=check_snapshot(z['after'],'inspect_block_events(block_cache_after_expiry(arch.'+name+'))','ArchiveComparison')
 t+=[' let .Ok(old)=inspect_promotion(p) else{assert false;return};assert old.row==688&&old.ready==5&&old.orphan==2&&old.observed_accepted==0',
 ' let .Ok(actual)=inspect_promotion(promotion_next(back)) else{assert false;return};assert actual.row==688&&actual.ready==5&&actual.orphan==2&&actual.observed_accepted==0',
 ' let bad=raw689.clone();bad[55]=bad[55]^1u8;assert review_archive_block_lifecycle(p,fwd,back,bad) is .Err(.WrongProof)',
 '}']
 return '\n'.join(t)+'\n'
def main():
 import gzip,itertools
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--rerun-rust',action='store_true');o=p.parse_args()
 for n,h in ref.items():assert sha(R/n)==h,n
 a=json.loads((PROM/'promotion-oracle.json').read_text());archive=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(archive)==a['archive_sha256']
 src=runpy.run_path(str(P/'historical-indexed-state-replay/generate_vectors.py'),run_name='notice_source')
 rows={int(i)for i in a['candidates']};blocks={}
 with gzip.open(archive,'rt')as f:
  next(f)
  for i,l in enumerate(f):
   if i in rows:blocks[i]=json.loads(l)
   if len(blocks)==len(rows):break
 ids_by_row={i:[src['tid'](t).hex()for t in b['transactions']]for i,b in blocks.items()}
 for i,z in a['candidates'].items():assert src['full'](blocks[int(i)]['transactions'][1]).hex()==z['raw'] and ids_by_row[int(i)][1]==z['id']
 qs=cases(a,blocks,ids_by_row);exp=[]
 for q in qs:q['expected'],l=oracle(q);exp+=l
 fs=stage_ref(qs);hashes={n:hashlib.sha256(v.encode()).hexdigest()for n,v in fs.items()}
 if o.check and not o.rerun_rust:old=json.loads((H/'block-event-oracle.json').read_text());native=old['rust_lines'];ver=old['rustc']
 else:native,ver=pp['rust_run'](fs)
 assert len(native)==len(exp)
 for g,w in zip(native,exp):assert g==w,(g,w)
 data=dict(scope='original block notice, cache and orphan-release policy with actual sealed archived acceptance and distinct rollback proof; no live state',reference_sha256=ref,reference_stage_hashes=hashes,prior_promotion_sha256=sha(PROM/'promotion-oracle.json'),archive_sha256=a['archive_sha256'],rustc=ver,cases=qs,rust_lines=native)
 for n,v in [('block-event-oracle.json',json.dumps(data,indent=2,sort_keys=True)+'\n'),('block_event_tests.blood',test_source(qs,a))]:
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('verified',len(qs),'actual original Rust/Python block/cache cases',len(exp),'transitions; fresh Rust',not o.check or o.rerun_rust)
if __name__=='__main__':main()

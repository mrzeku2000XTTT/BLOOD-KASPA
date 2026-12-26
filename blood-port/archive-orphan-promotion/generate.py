#!/usr/bin/env python3
"""Independent public-original source, exact complete state delta and signatures."""
import argparse,gzip,hashlib,json,runpy,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
src=P/'historical-indexed-state-replay/source-receipt.json';hs=P/'historical-indexed-state-replay/generate_vectors.py'
prior=P/'archive-mempool-priority-sequence/priority-oracle.json'
refs={
'blood-port/historical-indexed-state-replay/source-receipt.json':'67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53',
'blood-port/historical-indexed-state-replay/generate_vectors.py':'8017eb3319de0b7308272fb35085e3369c6118243207b2c16286664bc99b7bce',
'blood-port/historical-transaction-replay-later/generate_vectors.py':'c504951697eb8ed1006ab119c909a391aceb5bf336124c3cc812f27895d8c72b',
'blood-port/archive-mempool-priority-sequence/priority-oracle.json':'2f7f1b16bf1b60aaff9049ccd9ece748eb0dabef31baba4598b4a7cb609bd7dc',
'mining/src/mempool/validate_and_insert_transaction.rs':'a7b8a207f65dd2fd87b8c40e5ad2d2106f212ea39d74adc3989a640338638610',
'mining/src/mempool/handle_new_block_transactions.rs':'c91cb3514799b922facb277926dd3b390f4e783180d40079e85715c06f7ef793',
'mining/src/manager.rs':'c784b12d49a362feee87b237fc53fdd9c58fe4f24ea243ad95fb65a513bf26cc',
}
archive=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
archive_sha='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
def arr(v):return '['+','.join(str(x)for x in v)+']'
def hx(s):return arr(bytes.fromhex(s))
def ids(v):return '['+','.join(hx(x)for x in v)+']'
def rec(r):return {**r,'id':bytes.fromhex(r['id']),'script':bytes.fromhex(r['script'])}
def key(r):return r['id'],r['index']
def point(t):q=t['inputs'][0]['previousOutpoint'];return q['transactionId'],q['index']
def lit_record(r):
 return f'kaspa.utxostate.Record{{tx_id:{hx(r["id"])},index:{r["index"]},amount:{r["value"]},script_version:{r["version"]},script:{hx(r["script"])},daa_score:{r["daa"]},coinbase:{str(r["coinbase"]).lower()},covenant_id:.None}}'
def opt(v):return '.None'if v is None else'.Some('+str(v)+')'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');o=ap.parse_args()
 for p,h in refs.items():assert sha(R/p)==h,p
 assert sha(archive)==archive_sha
 # Load only necessary public source rows, not a new full source replay.
 wanted={687,688,689,690,691,694,710,1984}
 blocks={}
 with gzip.open(archive,'rt')as f:
  config=json.loads(next(f))
  for row,line in enumerate(f):
   if row in wanted:blocks[row]=json.loads(line)
   if row==max(wanted):break
 assert set(blocks)==wanted and config['blockrate']['target_time_per_block']==1000
 x=runpy.run_path(str(hs),run_name='prior_verified_archive_oracle')
 conv=x['x']['conv'];full=x['full'];tid=x['tid'];hash_=x['txhash'];verify=x['verify'];rr=x['rr'];hb=x['hb'];body=x['body']
 r=json.loads(src.read_text());p=json.loads(prior.read_text());old=r['selected_seeds']['688'];child=r['actual_children']['691']
 assert child['merges']==[688,690,687,689] and child['pov']==690
 for row in blocks:
  b=blocks[row];assert body['blake'](hb(b['header']),b'BlockHash').hex()==b['header']['hash']
  assert body['merkle']([hash_(t)for t in b['transactions']]).hex()==b['header']['hashMerkleRoot']
 assert old['root']==blocks[688]['header']['utxoCommitment'] and child['root']==blocks[691]['header']['utxoCommitment']
 assert rr([rec(z)for z in old['rows']]).hex()==old['root']
 assert rr([rec(z)for z in child['rows']]).hex()==child['root']
 before={key(z):z for z in old['rows']};after={key(z):z for z in child['rows']};state=before.copy();accepted=[]
 for q in child['coinbase_add']:
  assert key(q)not in state;state[key(q)]=q
 for s in child['sources']:
  assert blocks[s['row']]['header']['hash']==s['id']
  for a in s['accepted']:
   t=blocks[a['row']]['transactions'][a['ordinal']]
   want=conv(verify(t,[rec(state[point(t)])],child['pov'],a['row'],a['ordinal']))
   assert want==a,(a['row'],'independent exact spend mismatch')
   assert state.pop(key(a['spent']))==a['spent']
   for q in a['add']:assert key(q)not in state;state[key(q)]=q
   accepted.append(a)
 assert state==after and len(before)==1158 and len(after)==1164 and len(accepted)==4
 pre= blocks[688]['header']['daaScore'];post=blocks[691]['header']['daaScore'];assert pre==686 and post==690
 candidates={}
 for row in sorted(wanted):
  t=blocks[row]['transactions'][1];k=point(t);v=dict(row=row,id=tid(t).hex(),full=hash_(t).hex(),raw=full(t).hex(),point=list(k),
  old_input=before.get(k),new_input=after.get(k))
  for name,view,daa in [('old',before,pre),('new',after,post)]:
   if k in view and (not view[k]['coinbase'] or daa>=view[k]['daa']+200):
    v[name+'_spend']=conv(verify(t,[rec(view[k])],daa,row,1))
  candidates[row]=v
 dep=candidates[694];parent=candidates[689];other=candidates[1984];own=candidates[691];unaffected=candidates[710]
 assert dep['id']==p['descendant']['id'] and dep['raw']==p['descendant']['raw'] and dep['old_input']is None and dep['new_input']['id']==parent['id'] and dep['point'][1]==1
 assert dep['new_spend']['fee']==2 and dep['new_spend']['compute']==2036 and dep['new_spend']['storage']==0 and dep['new_spend']['transient']==1264
 assert other['old_input']is None and other['new_input']is None and other['id']==p['missing_original']['id']
 assert own['old_input']['coinbase'] and pre-own['old_input']['daa']<200 and own['new_spend']==child['own'][0]
 assert unaffected['old_spend']['digest']==unaffected['new_spend']['digest']
 assert all(candidates[a['row']]['new_input']is None for a in accepted)
 adds=len(child['coinbase_add'])+sum(len(a['add'])for a in accepted);removes=len(accepted)
 assert adds==10 and removes==4
 result=dict(scope='actual archived Custom450 skip-PoW selected-child event; observed local fixture queue only; no current admission or disk writes',archive_sha256=archive_sha,reference_sha256=refs,old_row=688,new_row=691,old_daa=pre,new_daa=post,old_root=old['root'],new_root=child['root'],old_count=len(before),new_count=len(after),merge_order=child['merges'],fee=child['fees'],masses=child['masses'],added=adds,removed=removes,accepted=accepted,own_verified_unapplied=own['new_spend'],candidates=candidates,independent_full_state_delta_match=True)
 # Generate exact native checks. Keep fixture raw immutable except two
 # negative tests (tampered header and existing sig bit flip).
 t=['namespace kaspa.mempool_validation',
 'priv fn promo_find(r:PromotionReport,id:[u8;32])->Option<PromotionView>{for x in r.views{if x.id==id{return .Some(x.clone())}};.None}',
 'priv fn change_find(r:PromotionReceipt,id:[u8;32])->Option<PromotionChange>{for x in r.changes{if x.id==id{return .Some(x.clone())}};.None}',
 'test "vm promotion exact record delta rejects mutation" {',
 ' let v:std.BTreeMap<Vec<u8>,kaspa.utxostate.Record>=std.BTreeMap.new();let a='+lit_record(dep['new_input']),
 ' assert promo_apply(mut v,kaspa.utxostate.Diff{add:[a.clone()],remove:[]}) is .Ok',
 ' assert promo_apply(mut v,kaspa.utxostate.Diff{add:[a.clone()],remove:[]}) is .Err(.Invariant)',
 ' let wrong=a.clone();wrong.amount=wrong.amount+1',
 ' assert promo_apply(mut v,kaspa.utxostate.Diff{add:[],remove:[wrong]}) is .Err(.Invariant)',
 ' assert promo_apply(mut v,kaspa.utxostate.Diff{add:[],remove:[a.clone()]}) is .Ok',
 '}', # rejected private apply leaves disposable map unchanged.
 'test "native original accepted parent event promotes actual archive orphan and rollback" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(base)=open_promotion(b,s,permissive_policy()) else{assert false;return}',
 ' assert rollback_promotion_child(base) is .Err(.NoHistory)']
 for row in sorted(candidates):t+=[' let raw'+str(row)+':Vec<u8>='+hx(candidates[row]['raw'])]
 t+=[' assert observe_promotion(base,raw691) is .Err(.Policy(.CoinbaseMaturity))',
 ' let .Ok(session)=observe_promotion(base,raw694) else{assert false;return}',
 ' assert observe_promotion(session,raw694) is .Err(.Duplicate)']
 for row in (1984,688,690,687,689,710):
  t+=[f' let .Ok(n)=observe_promotion(session,raw{row}) else{{assert false;return}};session=move n']
 t +=[' let .Ok(old)=inspect_promotion(session) else{assert false;return}',
 ' assert old.row==688&&old.daa==686&&old.utxos==1158&&old.ready==5&&old.orphan==2&&old.deferred==0&&old.accepted==0&&old.rejected==0&&old.root=='+hx(old['root']),
 ' let .Some(v)=promo_find(old,'+hx(dep['id'])+') else{assert false;return}',
 ' assert v.status==PromotionStatus.Orphan&&v.missing==[kaspa.utxo_availability.Key{id:'+hx(parent['id'])+',index:1}]&&!v.signature_verified&&v.fee.is_none()',
 ' assert accept_promotion_child(session,[ab687(),ab690(),ab689()],ab691()) is .Err(.Original(.InvalidMergeRoster))',
 ' let bad=ab691();bad.header[0]=bad.header[0]^1u8;assert accept_promotion_child(session,[ab690(),ab687(),ab689()],bad) is .Err(.Original(_))',
 ' let .Ok(step)=accept_promotion_child(session,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let event=step.receipt;assert event.previous_row==688&&event.next_row==691&&event.previous_root=='+hx(old['root'])+'&&event.next_root=='+hx(child['root'])+'&&event.revision==1',
 ' assert event.full_delta_matched&&event.added_records==10&&event.removed_records==4&&event.source_fees=='+str(child['fees'])+'&&event.source_masses=='+arr(child['masses'])+'&&!event.current_admission',
 ' assert event.accepted_sources.len()==4&&event.own_verified_unapplied==['+hx(own['id'])+']&&event.promoted==['+hx(dep['id'])+']']
 for i,a in enumerate(accepted):
  srow=a['row'];t+=[f' assert event.accepted_sources[{i}].row=={srow}&&event.accepted_sources[{i}].block=='+hx(blocks[srow]['header']['hash'])+f'&&event.accepted_sources[{i}].id=='+hx(a['id'])+f'&&event.accepted_sources[{i}].full_hash=='+hx(a['full_hash'])+f'&&event.accepted_sources[{i}].fee=={a["fee"]}&&event.accepted_sources[{i}].storage=={a["storage"]}&&event.accepted_sources[{i}].compute=={a["compute"]}&&event.accepted_sources[{i}].transient=={a["transient"]}']
 t +=[' let .Some(ch)=change_find(event,'+hx(dep['id'])+') else{assert false;return}',
 ' assert ch.old==PromotionStatus.Orphan&&ch.next==PromotionStatus.Ready&&ch.deltas.len()==1&&ch.deltas[0].change==InputChange.Appeared&&ch.deltas[0].before.is_none()',
 ' let .Some(row)=ch.deltas[0].after else{assert false;return};assert promo_record_eq(row,'+lit_record(dep['new_input'])+')',
 ' let .Some(origin)=ch.deltas[0].origin else{assert false;return};assert origin.kind==SourceKind.Ordinary&&origin.source_row==689&&origin.source_block=='+hx(blocks[689]['header']['hash'])+'&&origin.txid=='+hx(parent['id'])+'&&origin.full_hash==.Some('+hx(parent['full'])+')',
 ' let next=promotion_next(step);let .Ok(v)=inspect_promotion(next) else{assert false;return}',
 ' assert v.row==691&&v.daa==690&&v.utxos==1164&&v.ready==2&&v.orphan==1&&v.accepted==4&&v.rejected==0&&v.observed_accepted==4&&!v.current_admission',
 ' let .Some(r)=promo_find(v,'+hx(dep['id'])+') else{assert false;return}',
 ' assert r.status==PromotionStatus.Ready&&r.signature_verified&&r.missing.len()==0&&r.fee==.Some(2)&&r.normalized_mass==.Some(2036)&&r.compute_mass==2036&&r.transient_mass==1264&&r.storage_mass==0&&r.population.len()==1&&r.population[0].digest=='+hx(dep['new_spend']['digest'])+'&&promo_record_eq(r.population[0].record,'+lit_record(dep['new_input'])+')',
 ' let .Some(o)=promo_find(v,'+hx(other['id'])+') else{assert false;return};assert o.status==PromotionStatus.Orphan&&o.fee.is_none()&&!o.signature_verified',
 ' let .Some(a)=promo_find(v,'+hx(unaffected['id'])+') else{assert false;return};assert a.status==PromotionStatus.Ready&&a.fee==.Some('+str(unaffected['new_spend']['fee'])+')&&a.population[0].digest=='+hx(unaffected['new_spend']['digest']),
 ' assert observe_promotion(next,raw689) is .Err(.Policy(.RejectAlreadyAccepted))',
 ' let .Ok(own_next)=observe_promotion(next,raw691) else{assert false;return};let .Ok(own_report)=inspect_promotion(own_next) else{assert false;return}',
 ' let .Some(ownv)=promo_find(own_report,'+hx(own['id'])+') else{assert false;return};assert ownv.status==PromotionStatus.Ready&&ownv.signature_verified&&ownv.fee==.Some(1)&&own_report.accepted==4&&own_report.ready==3',
 ' assert ownv.population[0].digest=='+hx(own['new_spend']['digest']),
 ' assert accept_promotion_child(next,[ab690(),ab687(),ab689()],ab691()) is .Err(.Original(.UnsupportedChild))',
 ' assert open_promotion(b,next.full,permissive_policy()) is .Err(.WrongRoot)']
 for a in accepted:
  t +=[' let .Some(v)=promo_find(inspect_promotion(next).unwrap_or(old.clone()),'+hx(a['id'])+') else{assert false;return};assert v.status==PromotionStatus.Accepted&&v.source_full_matches&&v.source_full_hash==.Some('+hx(a['full_hash'])+')&&!v.signature_verified',
  ' let .Some(x)=change_find(event,'+hx(a['id'])+') else{assert false;return};assert x.old==PromotionStatus.Ready&&x.next==PromotionStatus.Accepted&&x.deltas[0].change==InputChange.Consumed&&x.deltas[0].after.is_none()']
 t +=[' let .Ok(back)=rollback_promotion_child(next) else{assert false;return};let bv=promotion_next(back);let .Ok(r)=inspect_promotion(bv) else{assert false;return}',
 ' assert r.row==688&&r.revision==2&&r.ready==5&&r.orphan==2&&r.accepted==0&&r.observed_accepted==0&&r.history==0',
 ' assert back.receipt.direction==PromotionDirection.Rollback&&back.receipt.full_delta_matched&&back.receipt.added_records==4&&back.receipt.removed_records==10',
 ' let .Some(d)=change_find(back.receipt,'+hx(dep['id'])+') else{assert false;return};assert d.old==PromotionStatus.Ready&&d.next==PromotionStatus.Orphan&&d.deltas[0].change==InputChange.ReorgRemoved',
 ' let .Ok(redo)=accept_promotion_child(bv,[ab690(),ab687(),ab689()],ab691()) else{assert false;return};let .Ok(r)=inspect_promotion(promotion_next(redo)) else{assert false;return}',
 ' assert r.row==691&&r.revision==3&&r.ready==2&&r.orphan==1&&r.accepted==4&&redo.receipt.promoted==['+hx(dep['id'])+']',
 ' let .Ok(original)=inspect_promotion(session) else{assert false;return};assert original.row==688&&original.ready==5&&original.orphan==2&&original.revision==0',
 # Parent-first deferred path: still no provisional output.
 ' let .Ok(p)=observe_promotion(base,raw689) else{assert false;return};let .Ok(p)=observe_promotion(p,raw694) else{assert false;return};let .Ok(r)=inspect_promotion(p) else{assert false;return}',
 ' assert r.ready==1&&r.orphan==0&&r.deferred==1;let .Some(v)=promo_find(r,'+hx(dep['id'])+') else{assert false;return};assert v.status==PromotionStatus.WaitingRootedParent&&!v.signature_verified&&v.population.len()==0',
 ' let .Ok(pf)=accept_promotion_child(p,[ab690(),ab687(),ab689()],ab691()) else{assert false;return};let .Ok(r)=inspect_promotion(promotion_next(pf)) else{assert false;return}',
 ' assert r.ready==1&&r.deferred==0&&r.accepted==1&&pf.receipt.promoted==['+hx(dep['id'])+']',
 # Genuine existing signature bit-flipped for negative check, never generated valid signature.
 ' let badsig=raw694.clone();badsig[55]=badsig[55]^1u8;let .Ok(q)=observe_promotion(base,badsig) else{assert false;return}',
 ' let .Ok(q)=observe_promotion(q,raw689) else{assert false;return}',
 ' let .Ok(nv)=accept_promotion_child(q,[ab690(),ab687(),ab689()],ab691()) else{assert false;return};let .Ok(r)=inspect_promotion(promotion_next(nv)) else{assert false;return}',
 ' assert nv.receipt.promoted.len()==0&&r.ready==0&&r.orphan==0&&r.accepted==1&&r.rejected==1',
 ' let .Some(v)=promo_find(r,'+hx(dep['id'])+') else{assert false;return};assert v.status==PromotionStatus.Rejected&&v.refusal==.Some(Rule.InvalidSignature(0))&&v.full_hash!='+hx(dep['full'])+'&&!v.signature_verified&&v.population.len()==0&&v.fee.is_none()',
 '}']
 # Old checked root is immutable even for deliberately failed application.
 out={'promotion-oracle.json':json.dumps(result,indent=2,sort_keys=True)+'\n','promotion_tests.blood':'\n'.join(t)+'\n'}
 for n,v in out.items():
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('actual roots 1158→1164, exact 10 additions/4 removals, four accepted signed sources, exact descendant digest',dep['new_spend']['digest'],flush=True)
if __name__=='__main__':main()

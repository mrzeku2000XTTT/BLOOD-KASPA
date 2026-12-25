#!/usr/bin/env python3
"""Source-pinned historical transaction admission review, actual Rust snippets and native Blood."""
import argparse,base64,gzip,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');p.add_argument('--evidence',type=Path);a=p.parse_args()
here=Path(__file__).resolve().parent;bp=here.parent
sha=lambda x:hashlib.sha256(x).hexdigest()
# Reuse exact previously verified public-source decoder and Rust mass/reward
# harness setup; execution stops before any prior fixtures or runner are made.
old=bp/'next-tn10-block-context-validation'/'verify.py';o=old.read_bytes();assert sha(o)=='37ea62aeb5496181997672a9c0eca961d067377f65e9366e0f13abdb1d893e84'
# Previous parser has no --evidence option. Pass only exact prior args.
import sys
args=sys.argv;sys.argv=[str(old),'--upstream',str(a.upstream)]+(['--native']if a.native else[])
ns={'__file__':str(old)};exec(compile(o.decode().split('# Original mass aggregation and actual commit-budget methods')[0],str(old),'exec'),ns);sys.argv=args
check,le,hx,arr,header,body,hashd,script,rsbytes,tx,block,method,prior,cfg,current,cur,src,rust=[ns[n]for n in ('check','le','hx','arr','header','body','hashd','script','rsbytes','tx','block','method','prior','cfg','current','cur','src','rust')]
assert subprocess.check_output(['git','-C',str(a.upstream),'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
assert sha((bp/'historical-indexed-state-replay/checkpoints/manifest.json').read_bytes())=='fb41bb5c68aa0b12a5cb741fd09220e9b1431d6a2bf3d31efe388adfd92abc7e'
with gzip.open(ns['archive'],'rt') as f:
 assert json.loads(next(f))==cfg;history=[json.loads(next(f))for _ in range(5001)]
actual=prior['actual_children'];targets=[691,1989,1990,4996,5000];source_rows=sorted({j for n in targets for j in actual[str(n)]['merges']+[n]});hids={b['header']['hash']:i for i,b in enumerate(history)}
# Assert pinned source uses own-context validation as a separate final chain
# qualification condition, and selected-parent earlier validated replay.
full=method(src['virtual'],'verify_expected_utxo_state');calc=method(src['virtual'],'calculate_utxo_state')
assert full.index('BadUTXOCommitment')<full.index('BadAcceptedIDMerkleRoot')<full.index('verify_coinbase_transaction')<full.index('verify_header_pruning_point')<full.index('WrongSelectedParentOrder')<full.index('InvalidTransactionsInUtxoContext')
assert 'header.daa_score,\n            header.daa_score,\n            TxValidationFlags::Full,' in full
assert 'let validation_flags = if is_selected_parent { TxValidationFlags::SkipScriptChecks } else { TxValidationFlags::Full };' in calc
assert 'self.headers_store.get_daa_score(merged_block).unwrap()' in calc
excerpt=calc[calc.index('let mut block_fee = 0u64;'):calc.index('let coinbase_data = self.coinbase_manager')].strip()
assert 'validated_transactions.iter()' in excerpt and 'then_some(AcceptedTxEntry' in excerpt and 'index_within_block: 0' in excerpt
# Compile the exact acceptance/fee accumulation excerpt in a small typed
# harness. Validator verdicts are provided by authenticated original archive
# receipts; the harness does not claim to rerun the Rust node validator.
part='''type Hash=[u8;32];
#[derive(Clone,Copy)]struct VTx{id:Hash,calculated_fee:u64}
impl VTx{fn id(&self)->Hash{self.id}}
#[derive(Debug)]struct AcceptedTxEntry{transaction_id:Hash,index_within_block:u32}
struct MergesetBlockAcceptanceData{block_hash:u64,accepted_transactions:Vec<AcceptedTxEntry>}
#[derive(Default)]struct Diff(Vec<(Hash,u64)>);impl Diff{fn add_transaction(&mut self,t:&VTx,d:u64)->Result<(),()>{self.0.push((t.id,d));Ok(())}}
#[derive(Default)]struct Context{mergeset_diff:Diff,mergeset_acceptance_data:Vec<MergesetBlockAcceptanceData>}
fn native_batch(is_selected_parent:bool,merged_block:u64,pov_daa_score:u64,validated_coinbase_id:Hash,validated_transactions:Vec<(VTx,u32)>)->(u64,Vec<AcceptedTxEntry>,Vec<(Hash,u64)>){
let mut ctx=Context::default();
EXACT_EXCERPT
let single=ctx.mergeset_acceptance_data.pop().unwrap();assert_eq!(single.block_hash,merged_block);(block_fee,single.accepted_transactions,ctx.mergeset_diff.0)
}
fn lhex(x:Hash)->String{x.iter().map(|b|format!("{:02x}",b)).collect()}
'''.replace('EXACT_EXCERPT',excerpt)
rust=rust.replace('fn main(){',part+'\nfn main(){',1)
# Header/body/full IDs recomputed directly from immutable original source.
# Parent/merged order and all-blue/DAA eligible status are archive pinned,
# then independently checked against all direct parents and score deltas.
receipts={};rr=[];mass_rows=[]
# A txid is derived from original canonical bytes independently with the
# existing public Rust-compatible Python codec; v1 coinbase ID uses BLAKE3.
idpath=bp/'block-body-validation'/'generate.py';check(idpath,'d94eb460790fb99d6c5b78bb0a158f273d04c62b00e7ebcb86492593b42974ea')
codec=runpy.run_path(str(idpath),run_name='admission_id_oracle')
def rid(t):return codec['txid'](t)
# Resolve the exact independently pinned ID function's return type.
for n in targets:
 e=actual[str(n)];order=e['merges'];selected=order[0];ch=history[n]['header'];ph=history[selected]['header'];assert sorted(hids[x]for x in ch['parentsByLevel'][0])==sorted(order);assert hids[ch['parentsByLevel'][0][0]]==selected
 assert ch['blueScore']-ph['blueScore']==ch['daaScore']-ph['daaScore']==len(order)
 assert order[1:]==sorted(order[1:],key=lambda j:(int(history[j]['header']['blueWork'],16),hx(history[j]['header']['hash'])))
 # Source payout membership is all-blue by exact fixture roster + score.
 rr.append('let gd=GhostdagData{mergeset_blues:vec!'+arr(order)+',mergeset_reds:vec![],blue_score:'+str(ch['blueScore'])+'};let mut rewards=HashMap::new();')
 batches=[]
 for i,j in enumerate(order):
  b=history[j];hh=b['header'];f=e['sources'][i];assert f['row']==j and f['id']==hh['hash'];assert not f['declined'] and len(f['accepted'])==len(b['transactions'])-1
  raw=hx(b['transactions'][0]['payload']);source_sub=int.from_bytes(raw[8:16],'little');source_script=raw[16:18]+raw[19:19+raw[18]]
  assert int.from_bytes(raw[:8],'little')==hh['blueScore'];fee=0;slots=[];checks=[]
  coin=rid(b['transactions'][0]);assert len(coin)==32
  slots.append(dict(row=j,ordinal=0,id=coin.hex(),full_hash=hashd(body(b)[0],b'TransactionHash').hex(),outcome='AcceptedSelectedCoinbase'if i==0 else'ExcludedNonselectedCoinbase',fee=0))
  for k,v in enumerate(f['accepted'],1):
   t=b['transactions'][k];tid=rid(t);assert tid.hex()==v['id'];full_hash=hashd(body(b)[k],b'TransactionHash');assert full_hash.hex()==v['full_hash'];assert v['spent']['id']==t['inputs'][0]['previousOutpoint']['transactionId'] and v['spent']['index']==t['inputs'][0]['previousOutpoint']['index'];actual_fee=v['spent']['value']-sum(x['value']for x in t['outputs']);assert actual_fee==v['fee'];fee+=actual_fee
   checks.append(f'(VTx{{id:{arr(tid)},calculated_fee:{actual_fee}}},{k})');slots.append(dict(row=j,ordinal=k,id=tid.hex(),full_hash=full_hash.hex(),outcome='AcceptedOrdinary',fee=actual_fee))
  assert fee==f['fees'];rr.append(f'rewards.insert({j},BlockRewardData{{subsidy:{source_sub},total_fees:{fee},script_public_key:{script(source_script)}}});')
  rr.append(f'let (fee,entries,diff)=native_batch({str(i==0).lower()},{j},{ch["daaScore"]},{arr(coin)},vec!['+','.join(checks)+']);assert_eq!(fee,'+str(fee)+');assert_eq!(diff.len(),'+str(len(checks))+');println!("batch '+str(n)+' '+str(j)+' {} {} {}",fee,entries.iter().map(|e|format!("{}:{}",e.index_within_block,lhex(e.transaction_id))).collect::<Vec<_>>().join(","),diff.iter().map(|(id,daa)|format!("{}:{}",lhex(*id),daa)).collect::<Vec<_>>().join(","));')
  batches.append(dict(row=j,id=hh['hash'],source_daa=hh['daaScore'],pov_daa=ch['daaScore'],fee=fee,subsidy=source_sub,reward=source_sub+fee,slots=slots))
 child=history[n];raw=hx(child['transactions'][0]['payload']);child_script=raw[16:18]+raw[19:19+raw[18]];extra=raw[19+raw[18]:];sub=int.from_bytes(raw[8:16],'little');assert int.from_bytes(raw[:8],'little')==ch['blueScore'];payouts=[o['value']for o in child['transactions'][0]['outputs']];assert payouts==[b['reward']for b in batches]
 rr.append(f'let r=m.expected_coinbase_transaction({ch["daaScore"]},MinerData{{script_public_key:{script(child_script)},extra_data:{rsbytes(extra)}}},&gd,&rewards,&HashSet::new()).unwrap();let actual='+tx(child['transactions'][0])+';assert_eq!(r.tx.outputs,actual.outputs);assert_eq!(r.tx.payload,actual.payload);assert_eq!(r.tx.version,actual.version);println!("payout '+str(n)+' {}",r.tx.outputs.iter().map(|o|o.value.to_string()).collect::<Vec<_>>().join(","));')
 own=[];own_fee=0
 for k,t in enumerate(child['transactions']):
  f=0
  if k:
   v=e['own'][k-1];assert v['id']==rid(t).hex() and v['full_hash']==hashd(body(child)[k],b'TransactionHash').hex();f=v['spent']['value']-sum(x['value']for x in t['outputs']);assert f==v['fee'];own_fee+=f
  own.append(dict(row=n,ordinal=k,id=rid(t).hex(),full_hash=hashd(body(child)[k],b'TransactionHash').hex(),outcome='OwnCoinbaseCheckedNotApplied'if k==0 else'OwnOrdinaryCheckedNotApplied',fee=f))
 receipts[str(n)]=dict(row=n,id=ch['hash'],parent_id=ph['hash'],prior_root=ph['utxoCommitment'],prior_rows=len(prior['selected_seeds'][str(selected)]['rows'])if str(selected) in prior['selected_seeds'] else actual[str(selected)]['row_count'],root=ch['utxoCommitment'],rows=e['row_count'],batches=batches,own=own,fees=e['fees'],own_fees=own_fee,accepted=e['accepted']+1,ordinary_declines=e['declined'],excluded_coinbases=len(order)-1,payouts=payouts,payout_total=sum(payouts),own_subsidy=sub,coinbase_hash=own[0]['full_hash'])
# A clearly synthetic verdict partition used only to test exact Rust excerpt
# gaps and nonselected CB behavior. Does not assert a real declined tx.
rr.append('let (_,a,_)=native_batch(false,1,7,[9;32],vec![(VTx{id:[1;32],calculated_fee:2},1),(VTx{id:[4;32],calculated_fee:5},4)]);assert_eq!(a.iter().map(|e|e.index_within_block).collect::<Vec<_>>(),vec![1,4]);let (f,a,d)=native_batch(false,1,7,[9;32],vec![]);assert_eq!((f,a.len(),d.len()),(0,0,0));println!("synthetic partition 2");')
for j in source_rows:
 mass_rows.append('let b='+block(history[j])+';let m=v.check_block_mass(&b).unwrap();println!("mass '+str(j)+' {} {} {}",m.0.compute_mass,m.0.transient_mass,m.1.0);')
rust=rust.replace('MASS_RUNS','\n'.join(mass_rows)).replace('PAYOUT_RUNS','\n'.join(rr))
# Generate only test sources, not executable code from untrusted archive data.
# The exact hex decoder/packed public row shape comes from old checked tests.
helpers=check(bp/'historical-indexed-state-replay/basic_tests.blood','281d97a8edf69e73983067ab40ad1b9e0f0418d507f26eb27929360a484774e1').decode()
helpers=helpers[helpers.index('fn hex_bytes'):helpers.index('test "packed fixture')]
funcs=[]
def bb(n):
 b=history[n];return f'fn arch{n}()->kaspa.historical_indexed.ArchiveBlock{{kaspa.historical_indexed.ArchiveBlock{{row:{n},header:hex_bytes("{header(b["header"]).hex()}"),body:['+','.join('hex_bytes("'+x.hex()+'")'for x in body(b))+']}}'
lines=['namespace kaspa.tn10_archive_admission',helpers]+[bb(n) for n in source_rows]
def hs(h):return 'hex_bytes("'+h+'")'
def asserts(q,w):
 out=[f'assert {q}.row=={w["row"]}&&{q}.id=={hs(w["id"])}&&{q}.parent_id=={hs(w["parent_id"])}&&{q}.prior_root=={hs(w["prior_root"])}&&{q}.prior_rows=={w["prior_rows"]}&&{q}.root=={hs(w["root"])}&&{q}.rows=={w["rows"]}']
 out += [f'assert {q}.fees=={w["fees"]}&&{q}.own_fees=={w["own_fees"]}&&{q}.accepted=={w["accepted"]}&&{q}.ordinary_declines=={w["ordinary_declines"]}&&{q}.excluded_coinbases=={w["excluded_coinbases"]}&&{q}.payouts=={w["payouts"]}&&{q}.payout_total=={w["payout_total"]}&&{q}.own_subsidy=={w["own_subsidy"]}&&{q}.coinbase_hash=={hs(w["coinbase_hash"])}',f'assert {q}.archive_transaction_qualified&&!{q}.chain_qualified&&!{q}.virtual_transition_applied&&!{q}.current_authorized',f'assert {q}.batches.len()=={len(w["batches"])}&&{q}.own.len()=={len(w["own"])}']
 def slotcheck(s,x):return f'assert {s}.row=={x["row"]}&&{s}.ordinal=={x["ordinal"]}&&{s}.id=={hs(x["id"])}&&{s}.full_hash=={hs(x["full_hash"])}&&{s}.outcome==.{x["outcome"]}&&{s}.fee=={x["fee"]}'
 for j,b in enumerate(w['batches']):
  s=f'{q}.batches[{j}]';out.append(f'assert {s}.row=={b["row"]}&&{s}.id=={hs(b["id"])}&&{s}.source_daa=={b["source_daa"]}&&{s}.pov_daa=={b["pov_daa"]}&&{s}.fee=={b["fee"]}&&{s}.subsidy=={b["subsidy"]}&&{s}.reward=={b["reward"]}&&{s}.slots.len()=={len(b["slots"])}')
  out.extend(slotcheck(f'{s}.slots[{k}]',x)for k,x in enumerate(b['slots']))
 out.extend(slotcheck(f'{q}.own[{j}]',x)for j,x in enumerate(w['own']))
 return out
with tempfile.TemporaryDirectory(prefix='historical-block-admit-',dir=os.environ.get('BLOOD_ADMISSION_TMP')) as tmp:
 w=Path(tmp);(w/'oracle.rs').write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 result=subprocess.run([str(w/'oracle')],capture_output=True,text=True,check=True).stdout.splitlines();mass=[x for x in result if x.startswith('mass ')];batch=[x for x in result if x.startswith('batch ')];payout=[x for x in result if x.startswith('payout ')];assert len(mass)==len(source_rows) and len(batch)==17 and len(payout)==5 and result[-1]=='synthetic partition 2'
 for line in mass:
  _,n,c,t,s=line.split();n=int(n);lines.extend([f'test "actual archived body {n} compiled Rust mass" {{',f'let .Ok(b)=body(arch{n}()) else{{assert false;return}}',f'assert b.mass.compute=={c}&&b.mass.transient=={t}&&b.mass.storage_commitment=={s}', '}'])
 for line in batch:
  _,n,j,fee,accepted,diff=line.split();b=next(b for b in receipts[n]['batches']if b['row']==int(j));assert int(fee)==b['fee'];assert accepted==','.join(str(s['ordinal'])+':'+s['id']for s in b['slots']if s['outcome'] in ['AcceptedSelectedCoinbase','AcceptedOrdinary']);assert diff==','.join(s['id']+':'+str(b['pov_daa'])for s in b['slots']if s['outcome']=='AcceptedOrdinary')
 for line in payout:
  _,n,v=line.split();assert list(map(int,v.split(',')))==receipts[n]['payouts']
 for n in targets:
  e=actual[str(n)];o=e['merges'];lines.extend([f'test "actual ordered membership and payout shape {n}" {{',f'let .Ok(p)=body(arch{o[0]}()) else{{assert false;return}}',f'let .Ok(h)=body(arch{n}()) else{{assert false;return}}']+[f'let .Ok(m{k})=body(arch{j}()) else{{assert false;return}}'for k,j in enumerate(o[1:])]+['let ms=['+','.join('m'+str(k)for k in range(len(o)-1))+']','assert membership(p,ms,h) is .Ok(_)','assert payload(h) is .Ok(_)','assert membership(p,[],h) is .Err(.Parent)','}'])
 # Private synthetic ordinary decline: genuine body, fabricated verdict used
 # only for partition and selected-parent refusal; cannot mint Admission.
 d=receipts['691']['batches'][1]['slots'][1];sid=arr(hx(receipts['691']['batches'][1]['id']));lines+=['test "diagnostic only ordinary decline and selected refusal" {','let .Ok(b)=body(arch690()) else{assert false;return}',f'let r=kaspa.historical_indexed.SourceReceipt{{row:690,id:{sid},accepted:[],declined:[kaspa.historical_indexed.Declined{{row:690,ordinal:1,id:{arr(hx(d["id"]))},full_hash:{arr(hx(d["full_hash"]))},reason:.MissingOutpoint}}],fees:0,storage:0,compute:0,transient:0}}','let .Ok(x)=batch(b,r,false,690) else{assert false;return}','assert x.slots[0].outcome==.ExcludedNonselectedCoinbase&&x.slots[1].outcome==.DeclinedOrdinary&&x.fee==0&&x.reward==x.subsidy','assert batch(b,r,true,690) is .Err(.Outcome)','r.declined[0].ordinal=0;assert batch(b,r,false,690) is .Err(.Outcome)','}']
 lines+=['test "no rooted proof means no archival or current authority" {','assert review(arch688(),[],[arch690(),arch687(),arch689()],arch691()) is .Err(.PriorRoot)',f'let .Ok(r)=wait_current({hs(current["header_hex"])},{hs(current["hash"])},['+','.join(hs(x)for x in current['tx_preimages'])+']) else{assert false;return}',f'assert r.block_id=={hs(current["hash"])}&&r.unresolved_input_count=={sum(len(t["inputs"])for t in cur["transactions"])}&&!r.current_authorized&&!r.archive_transaction_qualified','}']
 native=lines.copy()
 for seed in [688,1984,4994]:
  records=prior['selected_seeds'][str(seed)]['rows'];raw=b''.join(hx(x['id'])+le(x['index'],4)+le(x['daa'])+le(x['value'])+bytes([x['coinbase']])+le(x['version'],2)+le(len(hx(x['script'])))+hx(x['script'])for x in records)
  native.extend([f'fn seed{seed}()->Vec<kaspa.utxostate.Record>{{','let raw:Vec<u8>=[]']+['raw.push_bytes('+hs(raw[i:i+8192].hex())+')'for i in range(0,len(raw),8192)]+['decode_seed(raw)','}'])
 for chain in [[691],[1989,1990],[4996,5000]]:
  native.append(f'test "native exact archived transaction qualification chain ending {chain[-1]}" {{')
  for k,n in enumerate(chain):
   e=actual[str(n)];o=e['merges'];parent=o[0];ms='['+','.join(f'arch{j}()'for j in o[1:])+']';call=f'review(arch{parent}(),seed{parent}(),{ms},arch{n}())'if k==0 else f'extend(a{chain[k-1]},arch{parent}(),{ms},arch{n}())'
   native.extend([f'let .Ok(a{n})={call} else{{assert false;return}}',f'let r{n}=report(a{n})']+asserts(f'r{n}',receipts[str(n)]))
   native.append(f'assert archive_rows(a{n}).len()==r{n}.rows')
   # Closed boundary: cannot replay with an unrelated predecessor or missing merge roster.
   if k==0 and len(chain)>1:native.append(f'assert extend(a{n},arch{parent}(),[],arch{chain[k+1]}()) is .Err(.Identity)')
  native.append('}')
 mods={'history':('historical-indexed-state-replay','archive_roster index replay'),'header':('core-workspace/header','header hash parse'),'body':('core-workspace/body','parse'),'txcodec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'isolation':('transaction-validation','validation'),'blockbody':('block-body-validation','body_isolation'),'context':('transaction-context-validation','contextual'),'mass':('storage-mass','mass'),'digest':('script-crypto','hash_ops sighash'),'verification':('signature-verification','verify'),'sigcontext':('script-signature-context','context'),'utxo':('utxo-state','state'),'commitment':('utxo-commitment','commitment'),'coinbase':('coinbase-reward','coinbase params subsidies genesis'),'roster':('next-tn10-tx-context-integration','roster'),'review':(here.name,'admission')}
 for alias,(folder,names)in mods.items():
  dst=w/alias;dst.mkdir();shutil.copyfile(bp/folder/'package.blood',dst/'package.blood')
  for name in names.split():shutil.copyfile(bp/folder/(name+'.blood'),dst/(name+'.blood'))
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods))+',toolchain:"0.0.22"}\n')
 print('Actual compiled pinned Rust: source body masses',len(mass),'ordered acceptance batches',len(batch),'exact coinbase outputs/payloads',len(payout),'synthetic diagnostic groups 2; historical ordinary accepted',sum(x['accepted']-1 for x in receipts.values()),'nonselected coinbases excluded',sum(x['excluded_coinbases']for x in receipts.values()),'genuine ordinary declines',sum(x['ordinary_declines']for x in receipts.values()),flush=True)
 for engine,tests in [('vm',lines)]+([('native',native)]if a.native else[]):
  (w/'review/fixtures.blood').write_text('\n'.join(tests)+'\n')
  for cmd in [['blood','check'],['blood','test','--engine',engine,'--timeout','360'],['blood','lint']]:subprocess.run(cmd,cwd=w,check=True)
 if a.evidence:a.evidence.write_text(json.dumps(dict(pin='2607c4629fe3eddad4e957247c6955358fc96e04',scope='original normalized Custom450 archive transaction qualification only',archive_sha256=sha(ns['archive'].read_bytes()),source_receipt_sha256='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53',rust_exact_excerpt_sha256=sha(excerpt.encode()),rust_reference_hashes=ns['refs'],actual=receipts,rust_oracle=result,vm_test_count=len([x for x in lines if x.startswith('test ')]),native_test_count=len([x for x in native if x.startswith('test ')])if a.native else None),indent=2)+'\n')

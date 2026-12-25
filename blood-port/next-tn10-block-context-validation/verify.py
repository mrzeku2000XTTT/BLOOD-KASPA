#!/usr/bin/env python3
"""Exact pinned public original bodies, sealed archive replay and actual Rust mass/reward methods."""
import argparse,base64,gzip,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
here=Path(__file__).resolve().parent;bp=here.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def check(p,w):b=p.read_bytes();assert sha(b)==w,p;return b
le=lambda x,w=8:int(x).to_bytes(w,'little');hx=bytes.fromhex;arr=lambda b:'['+','.join(map(str,b))+']'
archive=a.upstream/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
check(archive,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
with gzip.open(archive,'rt') as f:
 cfg=json.loads(next(f));history=[json.loads(next(f)) for _ in range(692)]
assert cfg['blockrate']['ghostdag_k']==20 and cfg['blockrate']['target_time_per_block']==1000 and cfg['pre_crescendo_target_time_per_block']==100 and cfg['crescendo_activation']==0 and cfg['storage_mass_parameter']==10000 and cfg['skip_proof_of_work']
assert cfg['block_mass_limits']=={'compute':500000,'storage':500000,'transient':1000000}
cp=bp/'historical-indexed-state-replay/checkpoints';manifest=json.loads((cp/'manifest.json').read_bytes())['files']['source-receipt.json'];c=gzip.decompress(b''.join(base64.b64decode(check(cp/x['file'],x['sha256']))for x in manifest['chunks']));assert sha(c)=='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53';prior=json.loads(c);assert prior['config']==cfg
rows=prior['selected_seeds']['688']['rows'];expected=prior['actual_children']['691'];order=expected['merges'];assert order==[688,690,687,689]
check(bp/'cli-replay/replay_go_bodies.py','4aa516070cebf0e8695c71dc25ab6d3b0a3e6ebe723cea04af3922b738d660c3')
codec=runpy.run_path(str(bp/'cli-replay/replay_go_bodies.py'),run_name='original_encoder');hashd=codec['hashd']
def header(h):
 out=le(h['version'],2)+le(len(h['parentsByLevel']))
 for level in h['parentsByLevel']:out+=le(len(level))+b''.join(hx(x) for x in level)
 w=hx(h['blueWork']).lstrip(b'\0');out+=b''.join(hx(h[k]) for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(w))+w+hx(h['pruningPoint']);assert hashd(out,b'BlockHash').hex()==h['hash'];return out
def body(b):
 out=[codec['tx'](t) for t in b['transactions']];assert codec['merkle']([hashd(x,b'TransactionHash')for x in out]).hex()==b['header']['hashMerkleRoot'];return out
# Source full hashes are independently recomputed; fee derives from actual
# authenticated historical receipt rows, never assumed from coinbase outputs.
for i,n in enumerate(order):
 r=expected['sources'][i];t=history[n]['transactions'][1]
 assert r['row']==n and r['id']==history[n]['header']['hash'] and len(r['accepted'])==1 and not r['declined']
 z=r['accepted'][0];assert z['full_hash']==hashd(body(history[n])[1],b'TransactionHash').hex()
 assert z['spent']['id']==t['inputs'][0]['previousOutpoint']['transactionId'] and z['spent']['index']==t['inputs'][0]['previousOutpoint']['index']
 assert z['spent']['value']-sum(o['value']for o in t['outputs'])==r['fees']==z['fee']
x=expected['own'][0];assert x['spent']['value']-sum(o['value']for o in history[691]['transactions'][1]['outputs'])==x['fee']
# Pin unchanged actual Rust method bodies. Compile independent reduced typed
# harness; no Cargo/SDK, no network, no secret material.
refs={
'body':('consensus/src/pipeline/body_processor/body_validation_in_isolation.rs','d8278a4e88859717eb369dc77eda66018ccb40d7530793db779e9745ca5ca218'),
'mass':('consensus/core/src/mass/mod.rs','044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718'),
'units':('consensus/core/src/mass/units.rs','5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098'),
'coinbase':('consensus/src/processes/coinbase.rs','db3929a6754b5092fcad081a6cf8af5ab75af854f839ebecc538ae1bb33c0e14'),
'virtual':('consensus/src/pipeline/virtual_processor/utxo_validation.rs','dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0'),
 'tx':('consensus/core/src/tx.rs','23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695')}
src={key:check(a.upstream/f,h).decode()for key,(f,h)in refs.items()}
def method(text,n):
 at=text.index('fn '+n);i=text.index('{',at)+1;d=1
 while d:d+=(text[i]=='{')-(text[i]=='}');i+=1
 return text[at:i]
# Actual 24h-era TN10 captured body, no authenticated accepted-past state.
current=json.loads(check(bp/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
cur=json.loads(check(bp/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))['blocks'][0]
assert len(cur['transactions'])==len(current['tx_preimages'])
assert hashd(hx(current['header_hex']),b'BlockHash').hex()==current['hash']

def rsbytes(b):return 'vec!'+arr(b)
def script(b):return 'ScriptPublicKey('+str(int.from_bytes(b[:2],'little'))+','+rsbytes(b[2:])+')'
def tx(t):
 inputs=[];outputs=[]
 for i in t['inputs']:
  mode='SigopCount('+str(i['sigOpCount'])+')' if t['version']==0 else 'ComputeBudget('+str(i['computeBudget'])+')'
  inputs.append('TransactionInput{signature_script:vec![0;'+str(len(hx(i['signatureScript'])))+'],compute_commit:ComputeCommit::'+mode+'}')
 for o in t['outputs']:
  spk=o['scriptPublicKey'];raw=hx(spk) if isinstance(spk,str) else le(spk['version'],2)+hx(spk['scriptPublicKey']);assert not o.get('covenant');outputs.append('TransactionOutput{value:'+str(o.get('value',o.get('amount')))+',script_public_key:'+script(raw)+',covenant:None}')
 return 'Transaction{version:'+str(t['version'])+',inputs:vec!['+','.join(inputs)+'],outputs:vec!['+','.join(outputs)+'],subnetwork_id:'+arr(hx(t['subnetworkId']))+',gas:'+str(t['gas'])+',payload:'+rsbytes(hx(t['payload']))+',storage_mass:'+str(t.get('storageMass',t.get('mass')))+'}'
def block(b):return 'Block{transactions:vec!['+','.join(tx(t)for t in b['transactions'])+']}'
rust='''#![allow(dead_code,unused_mut)]
use std::{collections::{HashMap,HashSet,hash_map::Entry},sync::Arc};
type SubnetworkId=[u8;20]; const SUBNETWORK_ID_SIZE:usize=20; const HASH_SIZE:usize=32;
const TRANSIENT_BYTE_TO_MASS_FACTOR:u64=4;
UNITS
#[derive(Clone,Copy)]enum ComputeCommit{SigopCount(u8),ComputeBudget(u16)}
impl ComputeCommit{COMMIT_METHODS}
#[derive(Clone,Copy)]struct ScriptUnits(u64);
impl ScriptUnits{fn saturating_add(self,x:Self)->Self{Self(self.0.saturating_add(x.0))}}
impl From<ComputeCommit> for ScriptUnits{fn from(c:ComputeCommit)->Self{Self(match c{ComputeCommit::SigopCount(n)=>n as u64*SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT,ComputeCommit::ComputeBudget(n)=>n as u64*SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT})}}
#[derive(Clone,Debug,Eq,PartialEq)]struct ScriptPublicKey(u16,Vec<u8>);
impl ScriptPublicKey{fn script(&self)->&[u8]{&self.1}fn version(&self)->u16{self.0}}
struct TransactionInput{signature_script:Vec<u8>,compute_commit:ComputeCommit}
#[derive(Clone,Debug,Eq,PartialEq)]struct TransactionOutput{value:u64,script_public_key:ScriptPublicKey,covenant:Option<()>}
impl TransactionOutput{fn new(value:u64,script_public_key:ScriptPublicKey)->Self{Self{value,script_public_key,covenant:None}}}
struct Transaction{version:u16,inputs:Vec<TransactionInput>,outputs:Vec<TransactionOutput>,subnetwork_id:SubnetworkId,gas:u64,payload:Vec<u8>,storage_mass:u64}
impl Transaction{fn storage_mass(&self)->u64{self.storage_mass}fn is_coinbase(&self)->bool{self.subnetwork_id==subnets::SUBNETWORK_ID_COINBASE}fn new(version:u16,inputs:Vec<TransactionInput>,outputs:Vec<TransactionOutput>,_lock:u64,subnetwork_id:SubnetworkId,gas:u64,payload:Vec<u8>)->Self{Self{version,inputs,outputs,subnetwork_id,gas,payload,storage_mass:0}}}
struct NonContextualMasses{compute_mass:u64,transient_mass:u64}
impl NonContextualMasses{fn new(compute_mass:u64,transient_mass:u64)->Self{Self{compute_mass,transient_mass}}}
struct ContextualMasses(u64);impl ContextualMasses{fn new(x:u64)->Self{Self(x)}}
struct Mass(NonContextualMasses,ContextualMasses);impl Mass{fn new(n:NonContextualMasses,c:ContextualMasses)->Self{Self(n,c)}}
struct MassCalculator{mass_per_tx_byte:u64,mass_per_script_pub_key_byte:u64}
SIZE_METHODS
impl MassCalculator{MASS_METHOD}
struct Block{transactions:Vec<Transaction>}
#[derive(Copy,Clone)]struct BlockMassLimits{compute:u64,transient:u64,storage:u64}
struct BlockLaneLimits{lanes_per_block:usize,gas_per_lane:u64}
struct BlockBodyProcessor{block_mass_limits:BlockMassLimits,block_lane_limits:BlockLaneLimits,mass_calculator:MassCalculator}
#[derive(Debug)]enum RuleError{ExceedsComputeMassLimit(u64,u64),ExceedsTransientMassLimit(u64,u64),ExceedsStorageMassLimit(u64,u64),ExceedsLanesPerBlockLimit(usize,usize),ExceedsGasPerLaneLimit(SubnetworkId,u64,u64)}
type BlockProcessResult<T>=Result<T,RuleError>;
impl BlockBodyProcessor{BLOCK_METHOD}
mod constants{pub const TX_VERSION_TOCCATA:u16=1;}mod subnets{pub const SUBNETWORK_ID_COINBASE:[u8;20]=[1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0];}
type BlockHashMap<T>=HashMap<u64,T>;type BlockHashSet=HashSet<u64>;
struct GhostdagData{mergeset_blues:Vec<u64>,mergeset_reds:Vec<u64>,blue_score:u64}
struct BlockRewardData{subsidy:u64,total_fees:u64,script_public_key:ScriptPublicKey}
struct MinerData<T>{script_public_key:ScriptPublicKey,extra_data:T}
struct CoinbaseData<T>{blue_score:u64,subsidy:u64,miner_data:MinerData<T>}
#[derive(Debug)]enum CoinbaseError{PayloadScriptPublicKeyLenAboveMax(usize,u8)}
type CoinbaseResult<T>=Result<T,CoinbaseError>;
struct CoinbaseTransactionTemplate{tx:Transaction,has_red_reward:bool}
#[derive(Clone,Copy)]struct Activation(u64);impl Activation{fn is_active(&self,x:u64)->bool{x>=self.0}fn daa_score(&self)->u64{self.0}}
#[derive(Clone,Copy)]struct ForkedParam<T>{pre:T,post:T,activation:Activation}
impl ForkedParam<u64>{fn before(&self)->u64{self.pre}fn after(&self)->u64{self.post}fn activation(&self)->&Activation{&self.activation}}
const SECONDS_PER_MONTH:u64=2629800;const LENGTH_OF_BLUE_SCORE:usize=8;const LENGTH_OF_SUBSIDY:usize=8;
type SubsidyByMonthTable=[u64;426];TABLE
struct CoinbaseManager{coinbase_payload_script_public_key_max_len:u8,max_coinbase_payload_len:usize,deflationary_phase_daa_score:u64,pre_deflationary_phase_base_subsidy:u64,bps_history:ForkedParam<u64>,subsidy_by_month_table_before:SubsidyByMonthTable,subsidy_by_month_table_after:SubsidyByMonthTable,crescendo_activation_daa_score:u64}
impl CoinbaseManager{COIN_METHODS}
fn main(){
 let v=Arc::new(BlockBodyProcessor{block_mass_limits:BlockMassLimits{compute:500000,transient:1000000,storage:500000},block_lane_limits:BlockLaneLimits{lanes_per_block:50,gas_per_lane:1000000000},mass_calculator:MassCalculator{mass_per_tx_byte:1,mass_per_script_pub_key_byte:10}});
 MASS_RUNS
 let m=CoinbaseManager::new(150,204,0,5000000000,ForkedParam{pre:10,post:1,activation:Activation(0)});
 let cm=CoinbaseManager::new(150,204,15519600,50000000000,ForkedParam{pre:1,post:10,activation:Activation(88657000)});
 PAYOUT_RUNS
}
'''
units='\n'.join(re.search(fr'pub const {n}: [^;]+;',src['units'])[0] for n in ('GRAMS_PER_COMPUTE_BUDGET_UNIT','GRAMS_PER_SIGOP_COUNT_UNIT','SCRIPT_UNITS_PER_GRAM','SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT','SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT'))+'\n'+method(src['units'],'free_script_units_per_input')
rust=rust.replace('UNITS\n',units+'\n',1).replace('COMMIT_METHODS','\n'.join(method(src['tx'],n)for n in ('sig_op_count','compute_budget','version_expects_compute_budget_field','allowed_script_units')))
rust=rust.replace('SIZE_METHODS','\n'.join(method(src['mass'],n)for n in ('transaction_estimated_serialized_size','transaction_input_estimated_serialized_size','outpoint_estimated_serialized_size','transaction_output_estimated_serialized_size'))).replace('MASS_METHOD',method(src['mass'],'calc_non_contextual_masses')).replace('BLOCK_METHOD',method(src['body'],'check_block_mass'))
rust=rust.replace('TABLE\n',re.search(r'const SUBSIDY_BY_MONTH_TABLE: \[u64; 426\] = \[.*?\];',src['coinbase'],re.S)[0]+'\n').replace('COIN_METHODS','\n'.join(method(src['coinbase'],n)for n in ('new(','expected_coinbase_transaction','serialize_coinbase_payload','calc_block_subsidy','subsidy_month')))
# `new(` occurs first in PayloadParser; select exact CoinbaseManager impl.
rust=rust.replace(method(src['coinbase'],'new('),method(src['coinbase'].split('impl CoinbaseManager {',1)[1],'new('))
# Original mass aggregation and actual commit-budget methods for five archive body
# rows and one captured current block.
mass_rows=[history[n]for n in order+[691]]+[cur]
runs=[]
for j,b in enumerate(mass_rows):
 runs.append('let b='+block(b)+';let m=v.check_block_mass(&b).unwrap();let q=b.transactions.iter().flat_map(|t|&t.inputs).map(|i|i.compute_commit.allowed_script_units().0).sum::<u64>();println!("mass '+str(j)+' {} {} {} {}",m.0.compute_mass,m.0.transient_mass,m.1.0,q);')
rust=rust.replace('MASS_RUNS','\n'.join(runs))
# Whole actual reward method (ordered scripts, blue/red exclusion, subsidy and
# canonical payload from actual miner data) for genuine original current block.
child=history[691];payload=hx(child['transactions'][0]['payload']);current_script=payload[16:18]+payload[19:19+payload[18]];extra=payload[19+payload[18]:]
source_reward=[]
for i,n in enumerate(order):
 raw=hx(history[n]['transactions'][0]['payload']); sub=int.from_bytes(raw[8:16],'little'); s=raw[16:18]+raw[19:19+raw[18]]
 source_reward.append((i+1,sub,expected['sources'][i]['fees'],s))
runs=['let gd=GhostdagData{mergeset_blues:vec![1,2,3,4],mergeset_reds:vec![],blue_score:691};let mut rewards=HashMap::new();']
for j,sub,fee,s in source_reward:runs.append(f'rewards.insert({j},BlockRewardData{{subsidy:{sub},total_fees:{fee},script_public_key:{script(s)}}});')
runs.append('let r=m.expected_coinbase_transaction(690,MinerData{script_public_key:'+script(current_script)+',extra_data:'+rsbytes(extra)+'},&gd,&rewards,&HashSet::new()).unwrap();let actual='+tx(child['transactions'][0])+';assert_eq!(r.tx.outputs,actual.outputs);assert_eq!(r.tx.payload,actual.payload);assert_eq!(r.tx.version,actual.version);println!("actual reward {}",r.tx.outputs.iter().map(|o|o.value.to_string()).collect::<Vec<_>>().join(","));')
# Additional pure accounting edge cases with original upstream function;
# no synthetic test can create an accepted state or historical receipt.
scenarios=[]
for j in range(96):
 blues=[];reds=[]
 for i in range(4):
  target=blues if i<2 else reds
  target.append((i+1,(j+i)%4*17,(j//3+i)%5*3,((j>>i)&1)==1))
 scenarios.append((blues,reds))
 runs.append('let gd=GhostdagData{mergeset_blues:vec![1,2],mergeset_reds:vec![3,4],blue_score:691};let mut rewards=HashMap::new();let mut excluded=HashSet::new();')
 for i,s,f,e in blues+reds:
  runs.append(f'rewards.insert({i},BlockRewardData{{subsidy:{s},total_fees:{f},script_public_key:ScriptPublicKey(0,vec![{i}])}});'+(f'excluded.insert({i});' if e else ''))
 runs.append(f'let r=m.expected_coinbase_transaction(690,MinerData{{script_public_key:ScriptPublicKey(0,vec![0]),extra_data:vec![]}},&gd,&rewards,&excluded).unwrap();println!("case {j} {{}}",r.tx.outputs.iter().map(|o|o.value.to_string()).collect::<Vec<_>>().join(","));')
score_list=[0,1,690,2629799,2629800,2629801,31557600,2629800*425,2629800*500,2**63-1]
for d in score_list:runs.append(f'println!("sub {d} {{}}",m.calc_block_subsidy({d}));')
runs.append('println!("tn10sub {}",cm.calc_block_subsidy('+str(cur['header']['daaScore'])+'));')
rust=rust.replace('PAYOUT_RUNS','\n'.join(runs))
# Source output script comparison only original archived fixture. No signing.
def af(n):
 b=history[n];return f'fn block{n}()->kaspa.historical_indexed.ArchiveBlock{{kaspa.historical_indexed.ArchiveBlock{{row:{n},header:{arr(header(b["header"]))},body:['+','.join(arr(x)for x in body(b))+']}}'
lines=['namespace kaspa.tn10_block_context']+[af(n) for n in order+[691]]
# Only tests on archive data and exact current body are exposed.
with tempfile.TemporaryDirectory(prefix='block-context-validation-') as tmp:
 w=Path(tmp);(w/'oracle.rs').write_text(rust)
 subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 out=subprocess.run([str(w/'oracle')],capture_output=True,text=True,check=True).stdout.splitlines();assert len(out)==6+1+96+len(score_list)+1
 mass=[list(map(int,x.split()[2:]))for x in out[:6]];rewards=list(map(int,out[6].split()[2].split(',')));assert rewards==[o['value']for o in child['transactions'][0]['outputs']]
 for j,n in enumerate(order):assert mass[j][:3]==[expected['sources'][j]['masses'][1],expected['sources'][j]['masses'][2],expected['sources'][j]['masses'][0]]
 assert mass[4][:3]==[x['compute'],x['transient'],x['storage']]
 nrefs=sum(len(t['inputs'])for t in cur['transactions']);tsig=sum(i['sigOpCount']for t in cur['transactions']if t['version']==0 for i in t['inputs']);bud=sum(i['computeBudget']for t in cur['transactions']if t['version']==1 for i in t['inputs']);tnsub=int(out[-1].split()[-1]);assert tnsub==int.from_bytes(hx(cur['transactions'][0]['payload'])[8:16],'little')
 for j,n in enumerate(order+[691]):
  c,t,s,units=mass[j];lines.extend([f'test "Rust mass aggregate actual archive block {n}" {{',f'let b=block{n}()',f'let .Ok(r)=summarize(b.header,b.body,true) else{{assert false;return}}',f'assert r.mass.compute=={c}&&r.mass.transient=={t}&&r.mass.storage_commitment=={s}&&r.declared_sigops==1&&r.declared_compute_budget==0&&r.declared_allowed_script_units=={units}', 'assert r.verified_inputs==0&&r.fees==0','}'])
 c,t,s,units=mass[5];lines+=['test "actual captured TN10 candidate remains unresolved with real declarations" {',f'let h:Vec<u8>={arr(hx(current["header_hex"]))}', 'let b:Vec<Vec<u8>>=['+','.join(arr(hx(x))for x in current['tx_preimages'])+']', f'let .Ok(r)=wait_current(h,{arr(hx(current["hash"]))},b) else{{assert false;return}}',f'assert r.body.mass.compute=={c}&&r.body.mass.transient=={t}&&r.body.mass.storage_commitment=={s}&&r.body.declared_sigops=={tsig}&&r.body.declared_compute_budget=={bud}&&r.body.declared_allowed_script_units=={units}',f'assert r.unresolved_inputs=={nrefs}&&r.declared_coinbase_subsidy=={tnsub}&&!r.reward_context_available&&!r.accepted_context_available&&!r.live_admission_allowed&&r.body.verified_inputs==0', 'assert verify_custom691(block688(),[],[],block691()) is .Err(.Scope)','}']
 for j,(bs,rs)in enumerate(scenarios):
  xout=out[7+j].split(' ',2)[-1];want=[int(x)for x in xout.split(',')if x]
  if j%12==0:lines.append(f'test "Rust actual ordered reward method edge cases {j}" {{')
  rr=lambda r:'kaspa.coinbase_reward.RewardRecord{block_id:Vec.filled(32,'+str(r[0])+'u8),subsidy:'+str(r[1])+',total_fees:'+str(r[2])+',non_daa:'+str(r[3]).lower()+'}'
  lines.append('assert payout_amounts(['+','.join(rr(r)for r in bs)+'],['+','.join(rr(r)for r in rs)+'])==.Ok('+str(want)+')')
  if j%12==11:lines.append('}')
 lines+=['test "Rust actual custom subsidy schedule boundaries" {']+[f'assert archive_subsidy({d})=={out[103+i].split()[-1]}'for i,d in enumerate(score_list)]+['}']
 lines += ['test "incomplete archive authority or substituted source refuses" {',
 'assert verify_custom691(block688(),[],[block687(),block690(),block689()],block691()) is .Err(.Membership)',
 'assert verify_custom691(block688(),[],[block690(),block687(),block689()],block691()) is .Err(.Proof)',
 'let b=block688();assert summarize(b.header,[],true) is .Err(.Body)',
 'assert wait_current(b.header,Vec.filled(32,0u8),b.body) is .Err(.Body)',
 'assert payout_amounts([kaspa.coinbase_reward.RewardRecord{block_id:Vec.filled(32,1u8),subsidy:std.u64.MAX,total_fees:1,non_daa:false}],[]) is .Err(.Reward)',
 '}']
 # Complete actual historical root witness, prior independent checkpoint;
 # native adapter must recompute full root and replay all five signatures.
 def row(x):return 'kaspa.utxostate.Record{tx_id:'+arr(hx(x['id']))+',index:'+str(x['index'])+',amount:'+str(x['value'])+',script_version:'+str(x['version'])+',script:'+arr(hx(x['script']))+',daa_score:'+str(x['daa'])+',coinbase:'+str(x['coinbase']).lower()+',covenant_id:.None}'
 native=lines+['fn selected_rows()->Vec<kaspa.utxostate.Record>{['+','.join(row(x)for x in rows)+']}','test "actual archival multi-source block context review: rooted inputs, mass and rewards" {','let .Ok(r)=verify_custom691(block688(),selected_rows(),[block690(),block687(),block689()],block691()) else{assert false;return}',f'assert r.root=={arr(hx(expected["root"]))}&&r.point=={arr(hx(expected["header"]))}&&r.coinbase_hash=={arr(hashd(body(child)[0],b"TransactionHash"))}',f'assert r.source_fee==5&&r.source_storage==1690&&r.source_compute==7732&&r.source_transient==4848&&r.source_verified_inputs==4&&r.source_verified_units==400004&&r.source_allowed_units==439996',f'assert r.payouts=={rewards}&&r.output_total=={sum(rewards)}&&r.own_subsidy==44000000000','assert r.own_body.fees==1&&r.own_body.verified_inputs==1&&r.own_body.mass.compute==2036&&r.own_body.mass.transient==1264&&r.own_body.mass.storage_commitment==0&&r.own_body.verified_script_units==100001&&r.own_body.allowed_script_units==109999','assert r.archive_value_context_checked&&!r.current_accepted_context&&!r.live_admission_allowed','assert r.source_bodies.len()==4','}']
 mods={'history':('historical-indexed-state-replay','archive_roster index replay'),'header':('core-workspace/header','header hash parse'),'body':('core-workspace/body','parse'),'txcodec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'isolation':('transaction-validation','validation'),'blockbody':('block-body-validation','body_isolation'),'context':('transaction-context-validation','contextual'),'mass':('storage-mass','mass'),'digest':('script-crypto','hash_ops sighash'),'verification':('signature-verification','verify'),'sigcontext':('script-signature-context','context'),'utxo':('utxo-state','state'),'commitment':('utxo-commitment','commitment'),'coinbase':('coinbase-reward','coinbase params subsidies genesis'),'roster':('next-tn10-tx-context-integration','roster'),'review':(here.name,'review')}
 for alias,(folder,names) in mods.items():
  dst=w/alias;dst.mkdir();shutil.copyfile(bp/folder/'package.blood',dst/'package.blood')
  for name in names.split():shutil.copyfile(bp/folder/(name+'.blood'),dst/(name+'.blood'))
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods))+',toolchain:"0.0.22"}\n')
 print('actual compiled Rust oracle masses',mass,'archive subsidy/payouts',rewards,'actual TN10 unresolved',nrefs,'sigops/budgets',tsig,bud,'subsidy',tnsub,'96 payout scenarios, 10 subsidy boundaries; 5 original archive bodies, seed rows',len(rows),flush=True)
 for backend,tests in [('vm',lines)]+([('native',native)]if a.native else[]):
  (w/'review/fixtures.blood').write_text('\n'.join(tests)+'\n')
  for cmd in [['blood','check'],['blood','test','--engine',backend,'--timeout','240'],['blood','lint']]:subprocess.run(cmd,cwd=w,check=True)

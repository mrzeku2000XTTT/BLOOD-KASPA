#!/usr/bin/env python3
"""Actual archived compact parent sequence witness; native accepted-source replay; pinned Rust composition oracle."""
import argparse,base64,gzip,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args();here=Path(__file__).resolve().parent;bp=here.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def check(p,d):b=p.read_bytes();assert sha(b)==d,p;return b
hx=bytes.fromhex;arr=lambda b:'['+','.join(map(str,b))+']';le=lambda x,w=8:int(x).to_bytes(w,'little');Z=bytes(32);CB=b'\1'+bytes(19);NATIVE=bytes(20)
arc=a.upstream/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';check(arc,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
with gzip.open(arc,'rt') as f:cfg=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(692)]
assert cfg['skip_proof_of_work'] and cfg['blockrate']['finality_depth']==200 and cfg['blockrate']['target_time_per_block']==1000 and cfg['crescendo_activation']==0
cp=bp/'historical-indexed-state-replay/checkpoints';manifest=json.loads((cp/'manifest.json').read_bytes())['files']['source-receipt.json'];raw=gzip.decompress(b''.join(base64.b64decode(check(cp/x['file'],x['sha256']))for x in manifest['chunks']));assert sha(raw)=='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53';prior=json.loads(raw);assert prior['config']==cfg
expected=prior['actual_children']['691'];order=expected['merges'];assert order==[688,690,687,689];rows=prior['selected_seeds']['688']['rows']
check(bp/'cli-replay/replay_go_bodies.py','4aa516070cebf0e8695c71dc25ab6d3b0a3e6ebe723cea04af3922b738d660c3');ce=runpy.run_path(str(bp/'cli-replay/replay_go_bodies.py'),run_name='original_encoder');hashd=ce['hashd']
check(bp/'block-body-validation/generate.py','d94eb460790fb99d6c5b78bb0a158f273d04c62b00e7ebcb86492593b42974ea');txid=runpy.run_path(str(bp/'block-body-validation/generate.py'),run_name='original_txid')['txid']
ref_b3=check(bp/'transaction-codec/fixtures/blake3_fixture.py','5e3decca19ed68fad817c1ebcaeef67910b4949ee800b6e3d3ee9b5d2e1a58c6');b3env={};exec(compile(ref_b3,'public_reference_blake3','exec'),b3env);keyed=b3env['keyed']
branch=lambda a,b:keyed(a+b,b'SeqCommitmentMerkleBranchHash');h=lambda tag,b:keyed(b,tag.encode());lane_key=lambda lane:h('SeqCommitLaneKey',lane)
def merkle(leaves):
 if not leaves:return Z
 while len(leaves)>1:leaves=[branch(leaves[i],leaves[i+1]if i+1<len(leaves)else Z)for i in range(0,len(leaves),2)]
 return leaves[0]
empty=[Z]
for _ in range(256):empty.append(h('SeqCommitActiveNode',empty[-1]*2))
def smt(entries,depth=0):
 if not entries:return empty[256-depth]
 if len(entries)==1:return h('SeqCommitActiveCollapsedNode',entries[0][0]+entries[0][1])
 assert depth<256;bit=lambda k:bool(k[depth//8]&(0x80>>(depth%8)))
 return h('SeqCommitActiveNode',smt([x for x in entries if not bit(x[0])],depth+1)+smt([x for x in entries if bit(x[0])],depth+1))
def lane_root(lanes):return smt([(k,h('SeqCommitActiveLeaf',v['tip']+le(v['last'])))for k,v in lanes.items()])
def head(hd):
 b=le(hd['version'],2)+le(len(hd['parentsByLevel']))
 for x in hd['parentsByLevel']:b+=le(len(x))+b''.join(hx(y)for y in x)
 w=hx(hd['blueWork']).lstrip(b'\0');b+=b''.join(hx(hd[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(hd['timestamp'])+le(hd['bits'],4)+le(hd['nonce'])+le(hd['daaScore'])+le(hd['blueScore'])+le(len(w))+w+hx(hd['pruningPoint']);assert hashd(b,b'BlockHash').hex()==hd['hash'];return b
def body(b):
 raw=[ce['tx'](t)for t in b['transactions']];assert ce['merkle']([hashd(t,b'TransactionHash')for t in raw]).hex()==b['header']['hashMerkleRoot'];return raw
# Authentic original source identities/body Merkle roots from all 692 rows.
for b in blocks:head(b['header']);body(b)
def source(n,ordinals):
 b=blocks[n];hd=b['header'];ts=b['transactions'];return dict(id=hx(hd['hash']),work=hx(hd['blueWork']),payload=hx(ts[0]['payload']),accepted=[(i,txid(ts[i]),ts[i]['version'],hx(ts[i]['subnetworkId']))for i in ordinals])
def collect(sources):
 groups={};pls=[];ids=[]
 for s in sources:
  w=s['work'].lstrip(b'\0');pls.append(h('SeqCommitMinerPayloadLeaf',s['id']+le(len(w))+w+h('PayloadDigest',s['payload'])))
  for _,id,v,lane in s['accepted']:
   groups.setdefault(lane,[]).append(h('SeqCommitActivityLeaf',id+le(v,2)+le(len(ids),4)));ids.append(id)
 return groups,pls,ids
def resolve(lanes,blue,f,seq,ctx,groups):
 active={k:v.copy()for k,v in lanes.items()if blue-v['last']<=f};expired=len(lanes)-len(active);updates=[]
 for lane,leaves in sorted(groups.items()):
  k=lane_key(lane);new=k not in active;old=seq if new else active[k]['tip'];digest=merkle(leaves);tip=h('SeqCommitLaneTip',old+k+digest+ctx);active[k]=dict(id=lane,tip=tip,last=blue);updates.append(dict(id=lane,key=k,prior=old,digest=digest,tip=tip,new=new,count=len(leaves)))
 return active,expired,updates
ids={b['header']['hash']:i for i,b in enumerate(blocks)};heads=[b['header']for b in blocks];past=[{0}];states={0:dict(seq=hx(heads[0]['acceptedIdMerkleRoot']),lanes={},chain=[0],payload_context=None,root=empty[256],activity=None,shortcut=0)};rec={}
def work(bits):
 exp=bits>>24;man=bits&0xffffff;target=man>>(8*(3-exp))if exp<=3 else man<<(8*(exp-3));return (1<<256)//(target+1)
key=lambda i:(int(heads[i]['blueWork'],16),heads[i]['hash'])
for i in range(1,692):
 hd=heads[i];ps=[ids[x]for x in hd['parentsByLevel'][0]];sp=max(ps,key=key);assert sp==ps[0]
 anc={i}.union(*(past[j]for j in ps));past.append(anc);ordered=[sp]+sorted(anc-past[sp]-{i},key=key)
 assert hd['blueScore']==heads[sp]['blueScore']+len(ordered) and int(hd['blueWork'],16)==int(heads[sp]['blueWork'],16)+sum(work(heads[j]['bits'])for j in ordered)
 assert hd['daaScore']==heads[sp]['daaScore']+sum(j!=0 and heads[j]['blueScore']>=max(0,hd['blueScore']-64)for j in ordered)
 # Only original candidate roster, not a claim of native full UTXO replay
 # from 0 to 688. Every derived original header sequence checks; final
 # actual child source receipts below independently establish acceptance.
 src=[source(j,([0]if j==sp else [])+list(range(1,len(blocks[j]['transactions']))))for j in ordered]
 if i==691:
  assert ordered==order
  for j,s in enumerate(expected['sources']):
   accepted=[(v['ordinal'],hx(v['id']),hx(v['full_hash']))for v in s['accepted']];assert s['row']==ordered[j] and not s['declined']
   assert [(o,tid,hashd(body(blocks[s['row']])[o],b'TransactionHash'))for o,tid,v,l in src[j]['accepted']if o!=0]==accepted
 ctx=h('SeqCommitMergesetContext',le(heads[sp]['timestamp'])+le(hd['daaScore'])+le(hd['blueScore']))
 parent=states[sp];groups,pls,acc=collect(src);active,expired,updates=resolve(parent['lanes'],hd['blueScore'],200,parent['seq'],ctx,groups)
 short=next((r for r in reversed(parent['chain'])if heads[r]['blueScore']<=hd['blueScore']-201),0)
 lr=lane_root(active);pr=merkle(pls);pd=branch(ctx,pr);ar=h('SeqCommitActivityRoot',hx(heads[short]['acceptedIdMerkleRoot'])+lr);sr=branch(ar,pd);seq=branch(parent['seq'],sr)
 assert seq.hex()==hd['acceptedIdMerkleRoot'],i
 states[i]=dict(seq=seq,lanes=active,chain=parent['chain']+[i],payload_context=pd,root=lr,activity=ar,shortcut=short,sp=sp)
 if i in (688,691):rec[i]=dict(src=src,accepted=acc,ctx=ctx,groups=groups,pls=pls,updates=updates,expired=expired,pr=pr,pd=pd,ar=ar,sr=sr,lr=lr,seq=seq,short=short)
parent=states[688];child=states[691];q=rec[691];q0=rec[688];assert parent['sp']<688 and child['sp']==688 and len(parent['lanes'])==2 and len(q['accepted'])==5
path=list(reversed(parent['chain'][parent['chain'].index(parent['shortcut']):]));assert len(path)==71 and path[0]==688 and path[-1]==487 and child['shortcut']==489
refs={'utxo':('consensus/src/pipeline/virtual_processor/utxo_validation.rs','dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0'),'processor':('consensus/src/pipeline/virtual_processor/processor.rs','dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb'),'bounds':('consensus/src/pipeline/virtual_processor/bounds.rs','5b6f7e5b796ddcfc99282733bf9bb30bf16d5ca7f6f9c6a00d6494e864b07123'),'hashing':('consensus/seq-commit/src/hashing.rs','e69eb032711b40df1f4524c3a2d165c821beedf92a689a4762e2c80ce192c46b'),'domains':('crypto/hashes/src/hashers.rs','752f6e6353b1316732e3141c8ac8a92094be70314e47ea83bb6dd68d5ca951c5'),'merkle':('crypto/merkle/src/lib.rs','b426e604708756a1077c0bbfe24a5f3e985dec0d897335eee06de5f28ad6ae7c'),'smtstore':('consensus/smt-store/src/processor.rs','25ebb900e4456c8007422ade85a319f8b14615b1d133b64172ab844d83d7cca4')};rs={n:check(a.upstream/f,d).decode()for n,(f,d)in refs.items()}
def method(src,n):
 m=re.search(r'fn '+n+r'(?:<[^\n]*?>)?\(',src);assert m,n;i=src.index('{',m.start())+1;d=1
 while d:d+=(src[i]=='{')-(src[i]=='}');i+=1
 return src[m.start():i]
# Compile actual Rust collect/resolve/bounds/hash functions. Typed in-memory
# store simulates canonical already-bound lanes; independent test-only keyed
# BLAKE3 implementation emits actual hashes (not prerecorded Rust outputs).
rust=r'''#![allow(dead_code,unused_mut)]
use std::{collections::{BTreeMap,HashMap},ops::RangeInclusive};
type Hash=[u8;32];const ZERO_HASH:Hash=[0;32];type LaneId=[u8;20];
const IV:[u32;8]=[0x6A09E667,0xBB67AE85,0x3C6EF372,0xA54FF53A,0x510E527F,0x9B05688C,0x1F83D9AB,0x5BE0CD19];const PERM:[usize;16]=[2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8];
fn g(s:&mut[u32;16],a:usize,b:usize,c:usize,d:usize,x:u32,y:u32){s[a]=s[a].wrapping_add(s[b]).wrapping_add(x);s[d]=(s[d]^s[a]).rotate_right(16);s[c]=s[c].wrapping_add(s[d]);s[b]=(s[b]^s[c]).rotate_right(12);s[a]=s[a].wrapping_add(s[b]).wrapping_add(y);s[d]=(s[d]^s[a]).rotate_right(8);s[c]=s[c].wrapping_add(s[d]);s[b]=(s[b]^s[c]).rotate_right(7);}
fn compress(cv:[u32;8],block:&[u8],flags:u32)->[u32;8]{let mut z=[0u8;64];z[..block.len()].copy_from_slice(block);let mut m:[u32;16]=std::array::from_fn(|i|u32::from_le_bytes(z[i*4..i*4+4].try_into().unwrap()));let mut s=[0u32;16];s[..8].copy_from_slice(&cv);s[8..12].copy_from_slice(&IV[..4]);s[14]=block.len()as u32;s[15]=flags;for i in 0..7{g(&mut s,0,4,8,12,m[0],m[1]);g(&mut s,1,5,9,13,m[2],m[3]);g(&mut s,2,6,10,14,m[4],m[5]);g(&mut s,3,7,11,15,m[6],m[7]);g(&mut s,0,5,10,15,m[8],m[9]);g(&mut s,1,6,11,12,m[10],m[11]);g(&mut s,2,7,8,13,m[12],m[13]);g(&mut s,3,4,9,14,m[14],m[15]);if i<6{m=std::array::from_fn(|j|m[PERM[j]])}}std::array::from_fn(|i|s[i]^s[i+8])}
fn keyed(tag:&[u8],data:&[u8])->Hash{assert!(tag.len()<=32&&data.len()<=1024);let mut k=[0u8;32];k[..tag.len()].copy_from_slice(tag);let mut v=std::array::from_fn(|i|u32::from_le_bytes(k[i*4..i*4+4].try_into().unwrap()));let n=data.len().div_ceil(64).max(1);for i in 0..n{v=compress(v,&data[i*64..(i*64+64).min(data.len())],16+if i==0{1}else{0}+if i==n-1{10}else{0});}let mut out=[0u8;32];for i in 0..8{out[i*4..i*4+4].copy_from_slice(&v[i].to_le_bytes())}out}
trait HasherBase{fn new()->Self;fn update(&mut self,d:impl AsRef<[u8]>)->&mut Self;fn finalize(self)->Hash;}
trait Hasher:HasherBase+Default{}macro_rules! domain{($n:ident,$tag:literal)=>{struct $n(Vec<u8>);impl Default for $n{fn default()->Self{Self::new()}}impl HasherBase for $n{fn new()->Self{Self(vec![])}fn update(&mut self,d:impl AsRef<[u8]>)->&mut Self{self.0.extend_from_slice(d.as_ref());self}fn finalize(self)->Hash{keyed($tag,&self.0)}}impl Hasher for $n{}}}
DOMAINS
fn cold_path_empty()->Hash{ZERO_HASH}MERKLE
mod kaspa_seq_commit{use super::*;pub mod types{use super::*;pub struct MergesetContext{pub timestamp:u64,pub daa_score:u64,pub blue_score:u64}pub struct MinerPayloadLeafInput<'a>{pub block_hash:&'a Hash,pub blue_work_be_bytes:&'a[u8],pub payload:&'a[u8]}pub struct LaneTipInput<'a>{pub parent_ref:&'a Hash,pub lane_key:&'a Hash,pub activity_digest:&'a Hash,pub context_hash:&'a Hash}pub struct SeqCommitInput<'a>{pub parent_seq_commit:&'a Hash,pub state_root:&'a Hash}pub struct SeqState<'a>{pub activity_root:&'a Hash,pub payload_and_ctx_digest:&'a Hash}pub struct SmtLeafInput<'a>{pub lane_tip:&'a Hash,pub blue_score:u64}}
pub mod hashing{use super::*;use super::types::*;HASH_METHODS}}
use kaspa_seq_commit::{hashing::*,types::*};
struct Subnet(LaneId);impl Subnet{fn as_bytes(&self)->&LaneId{&self.0}}
struct Tx{version:u16,subnetwork_id:Subnet,payload:Vec<u8>}
struct Work([u8;24]);impl Work{fn to_be_bytes(&self)->[u8;24]{self.0}}
struct Header{blue_work:Work}struct HeaderStore(HashMap<Hash,Header>);impl HeaderStore{fn get_header(&self,h:Hash)->Option<&Header>{self.0.get(&h)}}
struct BodyStore(HashMap<Hash,Vec<Tx>>);impl BodyStore{fn get(&self,h:Hash)->Option<&Vec<Tx>>{self.0.get(&h)}}
struct Accepted{transaction_id:Hash,index_within_block:u32}struct Acceptance{block_hash:Hash,accepted_transactions:Vec<Accepted>}struct UtxoProcessingContext{mergeset_acceptance_data:Vec<Acceptance>}
struct MergesetSeqData{lane_activities:BTreeMap<[u8;20],Vec<Hash>>,miner_payload_leaves:Vec<Hash>}
struct ResolvedLaneUpdate{lane_key:Hash,new_tip:Hash,is_new:bool}
#[derive(Clone,Copy)]struct SmtReadBounds{target:u64,min:u64}impl SmtReadBounds{fn new(target:u64,min:u64)->Self{Self{target,min}}}
#[derive(Clone,Copy)]struct SeqCommitBounds{parent_blue_score:u64,parent_active_min:u64,current_active_min:u64}
impl SeqCommitBounds{BOUNDS}
struct Version{data:Hash,score:u64,block_hash:Hash}impl Version{fn data(&self)->&Hash{&self.data}}
struct SmtStores(HashMap<Hash,Version>);impl SmtStores{fn get_lane(&self,k:Hash,b:SmtReadBounds,canonical:impl Fn(Hash)->bool)->Option<&Version>{self.0.get(&k).filter(|v|v.score>=b.min&&v.score<=b.target&&canonical(v.block_hash))}}
struct Processor{headers_store:HeaderStore,block_transactions_store:BodyStore,smt_stores:SmtStores,finality_depth:u64}
impl Processor{fn is_smt_canonical(&self,_:Hash,_:Hash)->bool{true}COLLECT RESOLVE}
fn hex(x:Hash)->String{x.iter().map(|b|format!("{b:02x}")).collect()}
fn main(){RUNS}
'''
domains=['SeqCommitMerkleBranch','PayloadDigest','SeqCommitLaneKey','SeqCommitLaneTip','SeqCommitActivityLeaf','SeqCommitMergesetContext','SeqCommitMinerPayloadLeaf','SeqCommitActivityRoot','SeqCommitActiveLeaf','SeqCommitActiveNode','SeqCommitActiveCollapsedNode'];rust=rust.replace('DOMAINS','\n'.join('domain!('+n+','+re.search(fr'struct {n} => (b"[^"]+")',rs['domains'])[1]+');'for n in domains))
rust=rust.replace('MERKLE\n',method(rs['merkle'],'merkle_hash_with_hasher')+'\n'+method(rs['merkle'],'calc_merkle_root_with_hasher')+'\n')
hm=['lane_key','activity_leaf','activity_digest_lane','lane_tip_next','mergeset_context_hash','activity_root_hash','miner_payload_hash','write_blue_work_be','miner_payload_leaf','miner_payload_root','smt_leaf_hash','payload_and_context_digest','seq_state_root','seq_commit']
# Within harness module methods must be visible to actual imported use lines.
rust=rust.replace('HASH_METHODS','\n'.join('pub '+method(rs['hashing'],n)for n in hm)).replace('COLLECT RESOLVE',method(rs['utxo'],'collect_mergeset_seq_data')+'\n'+method(rs['utxo'],'resolve_lane_updates'))
rust=rust.replace('BOUNDS','\n'.join(method(rs['bounds'],n)for n in ('new','selected_parent_read_bounds','newly_expired_range')).replace('fn new(','const fn new(').replace('fn selected_parent_read_bounds(','fn selected_parent_read_bounds('))
# Exact SmtReadBounds::new has upper/lower semantics; current explicit stub
# only reads already canonical witness rows, no claim persistent storage.
# Actual original acceptance case and pure synthetic boundary/expiry cases.
scenarios=[(parent['lanes'],688,687,690,691,200,parent['seq'],q['ctx'],q['src'])]
# Additional pure synthetic variants exercise exact retained edge, expiry and
# reactivation; rejected source coinbase never becomes accepted activity.
for j,(pblue,cblue,f)in enumerate([(100,105,10),(100,112,10),(100,101,10),(10,11,10)]):
 lanes={lane_key(l):dict(id=l,tip=bytes([40+i])*32,last=max(0,pblue-f)+i)for i,l in enumerate([NATIVE,CB,b'\x07'*20])}
 src=[dict(id=bytes([11+j])*32,work=bytes(22)+b'\x12\x34',payload=b'fixture',accepted=[(0,bytes([101+j])*32,1,CB),(1,bytes([111+j])*32,0,NATIVE)]),dict(id=bytes([21+j])*32,work=bytes(24),payload=b'empty accepted',accepted=[])]
 ctx=bytes([88+j])*32;seq=bytes([99+j])*32;scenarios.append((lanes,0,pblue,0,cblue,f,seq,ctx,src))
runs=[];wants=[]
for j,(lanes,_,pblue,_,cblue,f,pseq,ctx,src)in enumerate(scenarios):
 groups,pls,accepted=collect(src);active,expired,updates=resolve(lanes,cblue,f,pseq,ctx,groups);wants.append((groups,pls,accepted,active,expired,updates))
 runs.append('let mut hs=HashMap::new();let mut txs=HashMap::new();let mut acc=vec![];let mut lanes=HashMap::new();')
 for s in src:
  runs.append('hs.insert('+arr(s['id'])+',Header{blue_work:Work('+arr(s['work'].rjust(24,b'\0'))+')});')
  ords={x[0]:x for x in s['accepted']};n=max([0]+list(ords))+1;ts=[]
  for i in range(n):
   if i in ords:_,tid,v,l=ords[i]
   else:tid=Z;v=1;l=CB
   pl=s['payload']if i==0 else b'';ts.append('Tx{version:'+str(v)+',subnetwork_id:Subnet('+arr(l)+'),payload:vec!'+arr(pl)+'}')
  runs.append('txs.insert('+arr(s['id'])+',vec!['+','.join(ts)+']);acc.push(Acceptance{block_hash:'+arr(s['id'])+',accepted_transactions:vec!['+','.join('Accepted{transaction_id:'+arr(tid)+',index_within_block:'+str(o)+'}'for o,tid,v,l in s['accepted'])+']});')
 for k,v in lanes.items():runs.append('lanes.insert('+arr(k)+',Version{data:'+arr(v['tip'])+',score:'+str(v['last'])+',block_hash:[1;32]});')
 runs.append('let p=Processor{headers_store:HeaderStore(hs),block_transactions_store:BodyStore(txs),smt_stores:SmtStores(lanes),finality_depth:'+str(f)+'};let data=p.collect_mergeset_seq_data(&UtxoProcessingContext{mergeset_acceptance_data:acc});let ctx='+arr(ctx)+';let seq='+arr(pseq)+';let updates=p.resolve_lane_updates(&data,&ctx,'+str(cblue)+','+str(pblue)+','+arr(src[0]['id'])+',seq);')
 runs.append(f'for x in &data.miner_payload_leaves{{println!("payload {j} {{}}",hex(*x));}}for (k,leaves) in &data.lane_activities{{println!("group {j} {{}} {{}}",hex(lane_key(k)),leaves.iter().map(|v|hex(*v)).collect::<Vec<_>>().join(","));}}for u in updates{{println!("update {j} {{}} {{}} {{}}",hex(u.lane_key),hex(u.new_tip),u.is_new);}}')
 runs.append(f'let b=SeqCommitBounds::new({pblue},{cblue},{f});println!("bounds {j} {{}} {{}}",b.current_active_min,b.newly_expired_range().map_or("none".to_string(),|v|format!("{{}}:{{}}",v.start(),v.end())));')
 if j==0:
  runs.append('let pr=miner_payload_root(data.miner_payload_leaves.into_iter());let pd=payload_and_context_digest(&ctx,&pr);let ar=activity_root_hash(&'+arr(hx(heads[q['short']]['acceptedIdMerkleRoot']))+',&'+arr(q['lr'])+');let sr=seq_state_root(&SeqState{activity_root:&ar,payload_and_ctx_digest:&pd});let sc=seq_commit(&SeqCommitInput{parent_seq_commit:&seq,state_root:&sr});println!("compose {} {} {} {} {}",hex(pr),hex(pd),hex(ar),hex(sr),hex(sc));')
rust=rust.replace('RUNS','\n'.join(runs))
# Actual current captured body (no admitted history). Exact original header
# and transaction bytes are reused, not a synthesized new candidate.
current=json.loads(check(bp/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0];cur=json.loads(check(bp/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))['blocks'][0]
def lane_b(k,v):return 'kaspa.active_sequence.Lane{id:'+arr(v['id'])+',key:'+arr(k)+',tip:'+arr(v['tip'])+',last_blue:'+str(v['last'])+'}'
def source_b(s):return 'kaspa.active_sequence.Source{id:'+arr(s['id'])+',blue_work_be:'+arr(s['work'])+',miner_payload:'+arr(s['payload'])+',accepted:['+','.join('kaspa.active_sequence.Accepted{ordinal:'+str(o)+',id:'+arr(t)+',version:'+str(v)+',lane_id:'+arr(l)+'}'for o,t,v,l in s['accepted'])+']}'
def row_b(r):return 'kaspa.utxostate.Record{tx_id:'+arr(hx(r['id']))+',index:'+str(r['index'])+',amount:'+str(r['value'])+',script_version:'+str(r['version'])+',script:'+arr(hx(r['script']))+',daa_score:'+str(r['daa'])+',coinbase:'+str(r['coinbase']).lower()+',covenant_id:.None}'
with tempfile.TemporaryDirectory(prefix='blood-seq-context-')as tmp:
 w=Path(tmp);(w/'oracle.rs').write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True);out=subprocess.run([str(w/'oracle')],capture_output=True,text=True,check=True).stdout.splitlines()
 # Byte-for-byte actual compiled Rust output vs independently calculated
 # true public archive / synthetic pure expected data.
 expected_lines=[]
 for j,(scenario,want)in enumerate(zip(scenarios,wants)):
  lanes,_,pb,_,blue,f,pseq,ctx,src=scenario;groups,pls,acc,active,expired,up=want
  expected_lines += [f'payload {j} {x.hex()}'for x in pls]+[f'group {j} {lane_key(k).hex()} '+','.join(x.hex()for x in v)for k,v in sorted(groups.items())]+[f'update {j} {x["key"].hex()} {x["tip"].hex()} {str(x["new"]).lower()}'for x in up]
  pc=max(0,pb-f);cc=max(0,blue-f);expected_lines+=[f'bounds {j} {cc} '+(f'{pc}:{cc-1}'if cc>pc else 'none')]
  if j==0:expected_lines+=['compose '+' '.join(q[k].hex()for k in ('pr','pd','ar','sr','seq'))]
 assert out==expected_lines,(out,expected_lines)
 print('691 original sequence commitments reconstructed; exact row688 compact root',parent['root'].hex(),'row691 seq',q['seq'].hex(),'lane root',q['lr'].hex(),'activity root',q['ar'].hex(),'actual Rust output lines',len(out),'reference parent path',len(path),'shortcuts',parent['shortcut'],child['shortcut'],flush=True)
 lines=['namespace kaspa.tn10_seq_context','fn hex_bytes(v:[u8])->Vec<u8>{let r:Vec<u8>=[];for i in 0..v.len()/2{let a=v[i*2];let b=v[i*2+1];let x=if a<=57{a-48}else{a-87};let y=if b<=57{b-48}else{b-87};r.push((x<<4)|y)};move r}']
 # Exact public linked header path and lane witness (no UTXO test-only massive rows in VM).
 lines+=['fn witness()->ParentWitness{ParentWitness{path:['+','.join('hex_bytes(b"'+head(heads[n]).hex()+'")'for n in path)+'],lanes:['+','.join(lane_b(k,v)for k,v in parent['lanes'].items())+'],lanes_root:'+arr(parent['root'])+',payload_context:'+arr(parent['payload_context'])+',parent_seq:'+arr(states[parent['sp']]['seq'])+',count:2}}','test "original exact compact parent active root and latest linked cutoff" {','let w=witness()','let .Ok(p)=seal_parent(w,691) else{assert false;return}',f'assert p.id=={arr(hx(heads[688]["hash"]))}&&p.sequence=={arr(parent["seq"])}&&p.lanes_root=={arr(parent["root"])}&&p.activity_root=={arr(parent["activity"])}&&p.path_length==71',f'assert p.parent_shortcut=={arr(hx(heads[parent["shortcut"]]["hash"]))}&&p.parent_shortcut_blue=={heads[parent["shortcut"]]["blueScore"]}&&p.child_shortcut=={arr(hx(heads[child["shortcut"]]["hash"]))}&&p.child_shortcut_blue=={heads[child["shortcut"]]["blueScore"]}','let bad=w.clone();bad.lanes[0].tip[0]^=1;assert seal_parent(bad,691) is .Err(.LaneRoot)','let bad=w.clone();bad.payload_context[0]^=1;assert seal_parent(bad,691) is .Err(.Metadata)','let bad=w.clone();bad.path.truncate(70);assert seal_parent(bad,691) is .Err(.MissingShortcut)','let bad=w.clone();bad.path[1]=bad.path[2].clone();assert seal_parent(bad,691) is .Err(.Path)','let bad=w.clone();bad.lanes[0].last_blue=486;assert seal_parent(bad,691) is .Err(.LaneRange)','}']
 for j,(scenario,want) in enumerate(zip(scenarios,wants)):
  lanes,_,pb,_,blue,f,pseq,ctx,src=scenario;groups,pls,acc,active,expired,up=want
  lines += [f'test "actual Rust collect and resolve case {j}" {{','let sources:Vec<kaspa.active_sequence.Source>=['+','.join(source_b(s)for s in src)+']','let .Ok(c)=collect(sources) else{assert false;return}','assert c.payloads==['+','.join(arr(x)for x in pls)+']&&c.ids==['+','.join(arr(x)for x in acc)+']',f'assert c.ordinals=={list(range(len(acc)))}&&c.groups.len()=={len(groups)}','let lanes:Vec<kaspa.active_sequence.Lane>=['+','.join(lane_b(k,v)for k,v in lanes.items())+']',f'let .Ok(r)=resolve(lanes,{pb},{blue},{f},{arr(pseq)},{arr(ctx)},c.groups) else{{assert false;return}}',f'assert r.expired=={expired}&&r.added=={sum(x["new"]for x in up)}&&r.lanes.len()=={len(active)}']
  for k,x in enumerate(up):lines +=[f'assert r.updates[{k}].key=={arr(x["key"])}&&r.updates[{k}].new_tip=={arr(x["tip"])}&&r.updates[{k}].prior=={arr(x["prior"])}&&r.updates[{k}].digest=={arr(x["digest"])}&&r.updates[{k}].is_new=={str(x["new"]).lower()}']
  lines+= [f'let .Some(e)=kaspa.active_sequence.engine({f}) else{{assert false;return}}',f'assert kaspa.active_sequence.lane_root(e,r.lanes)==.Some({arr(lane_root(active))})','}']
 refs_count=sum(len(t['inputs'])for t in cur['transactions']);assert refs_count==48
 lines+=['test "real current TN10 own body cannot mint accepted-past sequence context" {',f'let pre=hex_bytes(b"{current["header_hex"]}")','let body:Vec<Vec<u8>>=['+','.join('hex_bytes(b"'+x+'")'for x in current['tx_preimages'])+']',f'let .Ok(r)=wait_current(pre,{arr(hx(current["hash"]))},body) else{{assert false;return}}',f'assert r.declared_sequence=={arr(hx(cur["header"]["acceptedIdMerkleRoot"]))}&&r.previous_output_refs==48&&r.direct_parent_refs==3&&r.canonical_body_bound&&!r.selected_sequence_authenticated&&!r.selected_active_root_authenticated&&!r.inactivity_cutoff_authenticated&&!r.accepted_order_authenticated&&!r.current_smt_import_allowed&&!r.live_admission_allowed','}']
 # Native real underlying selected 1158 UTXO rows and five original
 # transaction validations. Parent seed and exact accepted sequence independent.
 native=lines+['fn original_rows()->Vec<kaspa.utxostate.Record>{['+','.join(row_b(x)for x in rows)+']}']
 for n in order+[691]:native +=[f'fn block{n}()->kaspa.historical_indexed.ArchiveBlock{{kaspa.historical_indexed.ArchiveBlock{{row:{n},header:hex_bytes(b"{head(heads[n]).hex()}"),body:['+','.join('hex_bytes(b"'+x.hex()+'")'for x in body(blocks[n]))+']}}']
 native +=['test "actual compact prior sequence root to accepted 688 690 687 689 ->691 activity transition" {','let .Ok(r)=review_custom691(witness(),block688(),original_rows(),[block690(),block687(),block689()],block691()) else{assert false;return}',f'assert r.seq=={arr(q["seq"])}&&r.previous_sequence=={arr(parent["seq"])}&&r.previous_lanes_root=={arr(parent["root"])}&&r.previous_activity_root=={arr(parent["activity"])}&&r.context=={arr(q["ctx"])}',f'assert r.utxo_root=={arr(hx(expected["root"]))}&&r.lanes_root=={arr(q["lr"])}&&r.activity_root=={arr(q["ar"])}&&r.payload_context=={arr(q["pd"])}&&r.state_root=={arr(q["sr"])}&&r.payload_root=={arr(q["pr"])}','assert r.accepted_ids==['+','.join(arr(x)for x in q['accepted'])+']&&r.global_ordinals==[0,1,2,3,4]&&r.source_ids==['+','.join(arr(s['id'])for s in q['src'])+']','assert r.path_length==71&&r.active_before==2&&r.expired==0&&r.added==0&&r.active_after==2&&r.own_ordinary_excluded==1&&r.archive_fixture_root_checked&&!r.live_admission_allowed&&!r.current_history_authenticated&&!r.current_smt_import_allowed','assert review_custom691(witness(),block688(),[],[block690(),block687(),block689()],block691()) is .Err(.Acceptance)','}']
 mods={'history':('historical-indexed-state-replay','archive_roster index replay'),'header':('core-workspace/header','header hash parse'),'body':('core-workspace/body','parse'),'txcodec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'isolation':('transaction-validation','validation'),'blockbody':('block-body-validation','body_isolation'),'context':('transaction-context-validation','contextual'),'mass':('storage-mass','mass'),'digest':('script-crypto','hash_ops sighash'),'verification':('signature-verification','verify'),'sigcontext':('script-signature-context','context'),'utxo':('utxo-state','state'),'commitment':('utxo-commitment','commitment'),'roster':('next-tn10-tx-context-integration','roster'),'seq':('sequence-commit','primitive short_hash tags'),'active':('active-sequence-state','state'),'adapter':(here.name,'context')}
 for alias,(folder,names) in mods.items():
  dest=w/alias;dest.mkdir();mf=(bp/folder/'package.blood').read_text();(dest/'package.blood').write_text(mf.replace('  toolchain: "0.0.22"\n','')if alias=='seq'else mf)
  for name in names.split():shutil.copyfile(bp/folder/(name+'.blood'),dest/(name+'.blood'))
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods))+',toolchain:"0.0.22"}\n')
 # Exact 71-header compact seal exceeded default VM 64 MiB allocation
 # cap; keep the actual full proof and negative variants in native only.
 # VM still independently checks all collect/resolve/current candidate cases.
 start=lines.index('test "original exact compact parent active root and latest linked cutoff" {');end=lines.index('}',start)
 vm=lines[:start]+lines[end+1:]+['test "incomplete compact metadata cannot mint parent" {','let w=ParentWitness{path:[],lanes:[],lanes_root:Vec.filled(32,0u8),payload_context:[],parent_seq:[],count:0}','assert seal_parent(w,691) is .Err(.Metadata)','}']
 for engine,ts in [('vm',vm)]+([('native',native)]if a.native else[]):
  (w/'adapter/tests.blood').write_text('\n'.join(ts)+'\n')
  for cmd in [['blood','check'],['blood','lint'],['blood','test','--engine',engine,'--timeout','240']]:subprocess.run(cmd,cwd=w,check=True)

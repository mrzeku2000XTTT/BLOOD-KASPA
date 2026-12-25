#!/usr/bin/env python3
"""Pinned unchanged Rust temporal methods + existing original archive and Blood review."""
import argparse,gzip,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args();here=Path(__file__).resolve().parent;bp=here.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def check(p,d):b=p.read_bytes();assert sha(b)==d,p;return b
hx=bytes.fromhex;arr=lambda b:'['+','.join(map(str,b))+']';le=lambda x,w=8:int(x).to_bytes(w,'little')
arc=a.upstream/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';check(arc,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
with gzip.open(arc,'rt') as f:
 cfg=json.loads(next(f));history=[json.loads(next(f))for _ in range(321)]
assert cfg['skip_proof_of_work'] and cfg['difficulty_window_size']==32 and cfg['min_difficulty_window_size']==16 and cfg['past_median_time_window_size']==27 and cfg['blockrate']['difficulty_sample_rate']==2
prior=bp/'full-window-history-authority';receipt=json.loads(check(prior/'source-receipt.json','602e05170c8bbf6c9fb1572275dacfccbced3a22d98da7912dd4be88931a4113'));claims=[receipt['archive_claims'][str(n)] for n in (283,320)]
check(bp/'cli-replay/replay_go_bodies.py','4aa516070cebf0e8695c71dc25ab6d3b0a3e6ebe723cea04af3922b738d660c3');ce=runpy.run_path(str(bp/'cli-replay/replay_go_bodies.py'),run_name='canonical_original');hashd=ce['hashd']
headers={b['header']['hash']:b['header']for b in history}
def header(h):
 b=le(h['version'],2)+le(len(h['parentsByLevel']))
 for x in h['parentsByLevel']:b+=le(len(x))+b''.join(hx(y)for y in x)
 w=hx(h['blueWork']).lstrip(b'\0');b+=b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(w))+w+hx(h['pruningPoint']);assert hashd(b,b'BlockHash').hex()==h['hash'];return b
for x in claims:
 c=x['claim']
 for m in [c['selected'],c['subject']]+sum([c[k]for k in ('parent_daa','parent_pmt','ordered_mergeset','local_daa','local_pmt','non_daa','retained_daa','retained_pmt')],[]):
  h=headers[m['id']];header(h);assert (h['bits'],h['timestamp'],h['blueScore'],h['daaScore'],int(h['blueWork'],16))==(m['bits'],m['ts'],m['blue'],m['daa'],int(m['work'],16))
for n in (283,320):
 b=history[n];t=[ce['tx'](x)for x in b['transactions']];assert len(t)==2 and ce['merkle']([hashd(y,b'TransactionHash')for y in t]).hex()==b['header']['hashMerkleRoot'];assert b['transactions'][1]['inputs'][0]['signatureScript']
refs={
'diff':('consensus/src/processes/difficulty.rs','06119bc7d5e818f7be3ab207f4df5f5407e7e879e0e62af2dbcbd6a166a80c0d'),
'pmt':('consensus/src/processes/past_median_time.rs','448e77fc7acc97138191d1e47b1053a6263d45abffe0ea77e2fad8e9a53e0798'),
'gd':('consensus/src/processes/ghostdag/protocol.rs','dbfd1297d2f10daa35b200ad1fe579acd7b9ecb93498f0e422c1dd0ac4e6a16a'),
'order':('consensus/src/processes/ghostdag/ordering.rs','8b6716afbaddd2becd1910e8d80108747daaa97970669cb50c22ff0fca0dc47f'),
'body':('consensus/src/pipeline/body_processor/body_validation_in_context.rs','69b316fe40aeb1f35b57258085cb2fa1fd0d8fd10251eb058568bfd2a864d2f0'),
'lock':('consensus/src/processes/transaction_validator/tx_validation_in_header_context.rs','3790dbc361c1adc6acf4e74ea503361910e7f09658caac097edd3f1e6b393abb'),
'pre':('consensus/src/pipeline/header_processor/pre_pow_validation.rs','eb7fff5ab623244161ccb68ef9b4e3c67d6900c7dc2607e39e39ea667ffc3c04'),
'post':('consensus/src/pipeline/header_processor/post_pow_validation.rs','0858b59dd43b1435ee548ee5af97320fca6b8c70b9bde51b9cef49d5b016e970'),
'status':('consensus/core/src/blockstatus.rs','2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73'),
'math':('math/src/lib.rs','c1b80d0cd569e45f8f893b259f15f639f256c16d2672c2d00e8159eeabd5e26e')}
s={k:check(a.upstream/f,d).decode()for k,(f,d)in refs.items()}
def method(src,n):
 at=src.index('fn '+n+'(');i=src.index('{',at)+1;d=1
 while d:d+=(src[i]=='{')-(src[i]=='}');i+=1
 return src[at:i]
# Public arithmetic only: typed fixed-width OpenSSL BN test backend (no crypto
# secret operation). The actual consensus/numeric method bodies are unchanged.
rust=r'''#![allow(dead_code,unused_mut)]
use std::{collections::{HashMap,HashSet},cmp::{Ordering,max},ops::{Add,Div,Mul,Shl,Shr,Not},iter::Sum,sync::Arc,cell::LazyCell as Lazy,ffi::c_void};
#[link(name="crypto")] unsafe extern "C"{
fn BN_new()->*mut c_void;fn BN_free(x:*mut c_void);fn BN_bin2bn(b:*const u8,n:i32,r:*mut c_void)->*mut c_void;fn BN_bn2binpad(x:*const c_void,b:*mut u8,n:i32)->i32;
fn BN_add(r:*mut c_void,a:*const c_void,b:*const c_void)->i32;fn BN_mul(r:*mut c_void,a:*const c_void,b:*const c_void,c:*mut c_void)->i32;
fn BN_div(r:*mut c_void,rem:*mut c_void,a:*const c_void,b:*const c_void,c:*mut c_void)->i32;
fn BN_lshift(r:*mut c_void,a:*const c_void,n:i32)->i32;fn BN_rshift(r:*mut c_void,a:*const c_void,n:i32)->i32;
fn BN_CTX_new()->*mut c_void;fn BN_CTX_free(c:*mut c_void);
}
#[derive(Clone,Copy,Eq,PartialEq,Ord,PartialOrd,Debug)]struct Big<const N:usize>([u8;N]);
impl<const N:usize> Big<N>{const ZERO:Self=Self([0;N]);fn from_u64(v:u64)->Self{let mut a=[0;N];a[N-8..].copy_from_slice(&v.to_be_bytes());Self(a)}fn as_u64(self)->u64{u64::from_be_bytes(self.0[N-8..].try_into().unwrap())}fn bits(self)->u32{self.0.iter().position(|x|*x!=0).map_or(0,|i|((N-i)as u32)*8-self.0[i].leading_zeros())}fn bin(self,b:Self,op:u8)->Self{unsafe{let a=BN_bin2bn(self.0.as_ptr(),N as i32,std::ptr::null_mut());let b=BN_bin2bn(b.0.as_ptr(),N as i32,std::ptr::null_mut());let r=BN_new();let c=BN_CTX_new();assert!(!a.is_null()&&!b.is_null()&&!r.is_null()&&!c.is_null());assert_eq!(match op{0=>BN_add(r,a,b),1=>BN_mul(r,a,b,c),2=>BN_div(r,std::ptr::null_mut(),a,b,c),_=>unreachable!()},1);let mut out=[0;N];assert_eq!(BN_bn2binpad(r,out.as_mut_ptr(),N as i32),N as i32);BN_free(a);BN_free(b);BN_free(r);BN_CTX_free(c);Self(out)}}fn shift(self,n:u32,left:bool)->Self{unsafe{let a=BN_bin2bn(self.0.as_ptr(),N as i32,std::ptr::null_mut());let r=BN_new();assert!(!a.is_null()&&!r.is_null());assert_eq!(if left{BN_lshift(r,a,n as i32)}else{BN_rshift(r,a,n as i32)},1);let mut out=[0;N];assert_eq!(BN_bn2binpad(r,out.as_mut_ptr(),N as i32),N as i32);BN_free(a);BN_free(r);Self(out)}}fn hex(self)->String{self.0.iter().map(|b|format!("{b:02x}")).collect()}}
impl<const N:usize>Add for Big<N>{type Output=Self;fn add(self,b:Self)->Self{self.bin(b,0)}}impl<const N:usize>Add<u64> for Big<N>{type Output=Self;fn add(self,b:u64)->Self{self+Self::from_u64(b)}}
impl<const N:usize>Mul<u64> for Big<N>{type Output=Self;fn mul(self,b:u64)->Self{self.bin(Self::from_u64(b),1)}}impl<const N:usize>Div for Big<N>{type Output=Self;fn div(self,b:Self)->Self{self.bin(b,2)}}impl<const N:usize>Div<u64> for Big<N>{type Output=Self;fn div(self,b:u64)->Self{self/Self::from_u64(b)}}impl<const N:usize>Not for Big<N>{type Output=Self;fn not(self)->Self{Self(self.0.map(|b|!b))}}
impl<const N:usize>Shl<u32>for Big<N>{type Output=Self;fn shl(self,n:u32)->Self{self.shift(n,true)}}impl<const N:usize>Shr<u32>for Big<N>{type Output=Self;fn shr(self,n:u32)->Self{self.shift(n,false)}}impl<const N:usize>Sum for Big<N>{fn sum<I:Iterator<Item=Self>>(it:I)->Self{it.fold(Self::ZERO,|a,b|a+b)}}
type Uint256=Big<32>;type Uint320=Big<40>;type BlueWorkType=Big<24>;type Hash=[u8;32];type BlockHashSet=HashSet<Hash>;
impl From<Uint256> for Uint320{fn from(a:Uint256)->Self{let mut b=[0;40];b[8..].copy_from_slice(&a.0);Self(b)}}
impl TryFrom<Uint320> for Uint256{type Error=();fn try_from(a:Uint320)->Result<Self,()>{if a.0[..8]!=[0;8]{return Err(())}Ok(Self(a.0[8..].try_into().unwrap()))}}
impl TryFrom<Uint256> for BlueWorkType{type Error=();fn try_from(a:Uint256)->Result<Self,()>{if a.0[..8]!=[0;8]{return Err(())}Ok(Self(a.0[8..].try_into().unwrap()))}}
impl Uint256{MATH}
#[derive(Clone,Eq)]struct SortableBlock{hash:Hash,blue_work:BlueWorkType}
impl PartialEq for SortableBlock{ORDER_EQ}impl PartialOrd for SortableBlock{ORDER_PARTIAL}impl Ord for SortableBlock{ORDER_CMP}
#[derive(Eq)]struct DifficultyBlock{timestamp:u64,bits:u32,sortable_block:SortableBlock}
impl PartialEq for DifficultyBlock{DIFF_EQ}impl PartialOrd for DifficultyBlock{DIFF_PARTIAL}impl Ord for DifficultyBlock{DIFF_CMP}
// Actual retained window records are unique. The two extrema positions
// honor the min-first, max-last ordering contract of upstream Itertools.
trait PositionMinMax:Iterator+Sized{fn position_minmax(self)->Option<(usize,usize)>where Self::Item:Ord{let mut it=self.enumerate();let (first,v)=it.next()?;let (mut mi,mut ma,mut low,mut high)=(first,first,&v,&v);let mut rest:Vec<_>=it.collect();for(i,x)in &rest{if x<low{mi=*i;low=x}if x>=high{ma=*i;high=x}}Some((mi,ma))}}impl<T:Iterator> PositionMinMax for T{}
trait IntoOption<T>{fn into_option(self)->Option<T>;}impl<T>IntoOption<T>for Option<T>{fn into_option(self)->Option<T>{self}}
#[derive(Clone,Copy)]struct Data{timestamp:u64,bits:u32,blue:u64,daa:u64,work:BlueWorkType}
struct Store(HashMap<Hash,Data>);impl Store{fn get_compact_header_data(&self,h:Hash)->Option<Data>{self.0.get(&h).copied()}fn get_timestamp(&self,h:Hash)->Option<u64>{self.0.get(&h).map(|x|x.timestamp)}fn get_bits(&self,h:Hash)->Option<u32>{self.0.get(&h).map(|x|x.bits)}fn get_daa_score(&self,h:Hash)->Option<u64>{self.0.get(&h).map(|x|x.daa)}fn get_blue_score(&self,h:Hash)->Option<u64>{self.0.get(&h).map(|x|x.blue)}fn get_blue_work(&self,h:Hash)->Option<BlueWorkType>{self.0.get(&h).map(|x|x.work)}}
trait GhostdagStoreReader{fn get_blue_score(&self,h:Hash)->Option<u64>;}impl GhostdagStoreReader for Store{fn get_blue_score(&self,h:Hash)->Option<u64>{Store::get_blue_score(self,h)}}
type BlockWindowHeap=Vec<(SortableBlock,)>;
struct GhostdagData{selected_parent:Hash,blue_score:u64,mergeset_blues:Vec<Hash>}
impl GhostdagData{fn mergeset_size(&self)->usize{self.mergeset_blues.len()}fn unordered_mergeset(&self)->impl Iterator<Item=Hash>+'_ {self.mergeset_blues.iter().copied()}}
struct Manager{headers_store:Store,genesis_hash:Hash,genesis_bits:u32,max_difficulty_target:Uint320,difficulty_window_size:usize,min_difficulty_window_size:usize,difficulty_sample_rate:u64,target_time_per_block:u64}
impl Manager{fn headers_store(&self)->&Store{&self.headers_store}DIFF_METHODS PMT
 fn blue_work(&self,selected_parent:Hash,new_block_data:GhostdagData)->(u64,BlueWorkType,BlueWorkType){let level_work=BlueWorkType::ZERO;let ghostdag_store=&self.headers_store;WORK_RECURRENCE}}
CALC_WORK
#[derive(Clone,Copy,Debug)]enum BlockStatus{StatusInvalid,StatusUTXOValid,StatusUTXOPendingVerification,StatusDisqualifiedFromChain,StatusHeaderOnly}
impl BlockStatus{HAS_BODY}
#[derive(Clone,Debug)]enum RuleError{MissingParents(Vec<Hash>),TxInContextFailed(Hash,TxRuleError),MissingMedian}
#[derive(Clone,Debug)]enum TxRuleError{NotFinalized(usize)}type BlockProcessResult<T>=Result<T,RuleError>;type TxResult<T>=Result<T,TxRuleError>;
struct Input{sequence:u64}struct Transaction{lock_time:u64,inputs:Vec<Input>,id:Hash}impl Transaction{fn id(&self)->Hash{self.id}}
struct Header{daa_score:u64,parents:Vec<Hash>,id:Hash}impl Header{fn direct_parents(&self)->&[Hash]{&self.parents}}
struct Block{header:Header,transactions:Vec<Transaction>}impl Block{fn hash(&self)->Hash{self.header.id}}
const LOCK_TIME_THRESHOLD:u64=500000000000;enum LockTimeType{Finalized,DaaScore,Time}enum LockTimeArg{Finalized,DaaScore(u64),MedianTime(u64)}
struct TransactionValidator;impl TransactionValidator{LOCK_METHODS}
struct StatusStore(HashMap<Hash,BlockStatus>);impl StatusStore{fn read(&self)->&Self{self}fn get(&self,h:Hash)->Result<Option<BlockStatus>,()>{Ok(self.0.get(&h).copied())}}
trait Optional{fn optional(self)->Self;}impl Optional for Result<Option<BlockStatus>,()>{fn optional(self)->Self{self}}
struct WindowManager(Option<u64>);impl WindowManager{fn calc_past_median_time_for_known_hash(&self,_h:Hash)->BlockProcessResult<u64>{self.0.ok_or(RuleError::MissingMedian)}}
struct BlockBodyProcessor{statuses_store:StatusStore,window_manager:WindowManager,transaction_validator:TransactionValidator}
impl BlockBodyProcessor{BODY_METHODS}
fn main(){ RUNS }
'''
# Exact actual `ghostdag_from_mergeset` recurrence (not coloring). Replace
# only the enclosing host field accesses to use the same source-backed store.
wcode=re.search(r'let blue_score = self\.ghostdag_store\.get_blue_score\(selected_parent\).*?let blue_work: BlueWorkType = self\.ghostdag_store\.get_blue_work\(selected_parent\)\.unwrap\(\) \+ added_blue_work;',s['gd'],re.S)[0]
# Keep actual recurrence verbatim by providing same named fields in Manager.
rust=rust.replace('struct Manager{headers_store:Store,','struct Manager{headers_store:Store,ghostdag_store:Store,level_work:BlueWorkType,').replace('let level_work=BlueWorkType::ZERO;let ghostdag_store=&self.headers_store;WORK_RECURRENCE',wcode+'(blue_score,added_blue_work,blue_work)')
rust=rust.replace('MATH}',method(s['math'],'from_compact_target_bits')+method(s['math'],'compact_target_bits')+'}')
for tag,src in [('ORDER',s['order']),('DIFF',s['diff'][s['diff'].index('impl PartialEq for DifficultyBlock'):])]:
 for mark,n in [('EQ','eq'),('PARTIAL','partial_cmp'),('CMP','cmp')]:rust=rust.replace(tag+'_'+mark,method(src,n))
rust=rust.replace('DIFF_METHODS','\n'.join(method(s['diff'],n)for n in ('internal_calc_daa_score','get_difficulty_blocks','difficulty_full_window_size','lowest_daa_blue_score','calc_daa_score_and_mergeset_non_daa_blocks','calculate_difficulty_bits'))).replace(' PMT\n',' '+method(s['pmt'],'calc_past_median_time')+'\n').replace('CALC_WORK',method(s['diff'],'calc_work'))
rust=rust.replace('HAS_BODY',method(s['status'],'has_block_body')).replace('LOCK_METHODS','\n'.join(method(s['lock'],n)for n in ('get_lock_time_type','validate_tx_in_header_context','check_tx_is_finalized'))).replace('BODY_METHODS','\n'.join(method(s['body'],n)for n in ('check_parent_bodies_exist','check_block_transactions_in_context')))
# Current real candidate sample body uses same source pin as previous bundle test.
current=json.loads(check(bp/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0];cur=json.loads(check(bp/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))['blocks'][0];assert current['hash']==receipt['current_header_id']
# Actual claims source-pinned from original archive; independently reconstruct
# expected values using actual Rust functions and raw original headers.
runs=[];finality_cases=[]
for n,pr in zip((283,320),claims):
 c=pr['claim'];b=history[n];subject=c['subject'];selected=c['selected'];m={r['id']:headers[r['id']]for r in [selected,subject]+c['retained_daa']+c['retained_pmt']+c['ordered_mergeset']}
 runs.append('let mut records=HashMap::new();')
 for id,h in m.items():runs.append(f'records.insert({arr(hx(id))},Data{{timestamp:{h["timestamp"]},bits:{h["bits"]},blue:{h["blueScore"]},daa:{h["daaScore"]},work:Big({arr(hx(h["blueWork"]).rjust(24,bytes(1)))})}});')
 runs.append('let gd=GhostdagData{selected_parent:'+arr(hx(selected['id']))+',blue_score:'+str(subject['blue'])+',mergeset_blues:vec!['+','.join(arr(hx(r['id']))for r in c['ordered_mergeset'])+']};')
 runs.append('let mgr=Manager{headers_store:Store(records.clone()),ghostdag_store:Store(records),level_work:BlueWorkType::ZERO,genesis_hash:[0;32],genesis_bits:0,max_difficulty_target:Uint320::from(Big('+arr((2**255-1).to_bytes(32,'big'))+')),difficulty_window_size:32,min_difficulty_window_size:16,difficulty_sample_rate:2,target_time_per_block:1000};')
 for name,k in [('dw','retained_daa'),('pw','retained_pmt')]:runs.append('let '+name+':BlockWindowHeap=vec!['+','.join('(SortableBlock{hash:'+arr(hx(r['id']))+',blue_work:Big('+arr(hx(r['work']))+')},)' for r in c[k])+'];')
 runs.append('let bits=mgr.calculate_difficulty_bits(&dw,&gd);let pm=mgr.calc_past_median_time(&pw,gd.selected_parent).unwrap();let (daa,non)=mgr.calc_daa_score_and_mergeset_non_daa_blocks(&gd,&mgr.headers_store);let work=mgr.blue_work(gd.selected_parent,gd);')
 runs.append(f'println!("window {n} {{bits}} {{pm}} {{daa}} {{}} {{}} {{}} {{}}",work.0,work.1.hex(),work.2.hex(),non.len());')
 parent_list=b['header']['parentsByLevel'][0];parent_code='vec!['+','.join(arr(hx(z))for z in parent_list)+']';status='HashMap::from(['+','.join('('+arr(hx(z))+',BlockStatus::StatusUTXOPendingVerification)'for z in parent_list)+'])'
 runs.append('let processor=Arc::new(BlockBodyProcessor{statuses_store:StatusStore('+status+'),window_manager:WindowManager(Some(pm)),transaction_validator:TransactionValidator});')
 tx=lambda lock,seqs,j:'Transaction{lock_time:'+str(lock)+',inputs:vec!['+','.join('Input{sequence:'+str(s)+'}'for s in seqs)+'],id:['+str(j)+';32]}'
 block_expr=lambda ts:'Block{header:Header{daa_score:daa,id:'+arr(hx(subject['id']))+',parents:'+parent_code+'},transactions:vec!['+','.join(ts)+']}'
 txs=[tx(t['lockTime'],[x['sequence']for x in t['inputs']],i+1)for i,t in enumerate(b['transactions'])]
 runs.append('let original='+block_expr(txs)+';assert!(processor.check_parent_bodies_exist(&original).is_ok());assert!(processor.check_block_transactions_in_context(&original).is_ok());')
 # Parent status refusal in actual Rust (no live consensus status is inferred).
 runs.append('let missing=Arc::new(BlockBodyProcessor{statuses_store:StatusStore(HashMap::new()),window_manager:WindowManager(Some(pm)),transaction_validator:TransactionValidator});assert!(matches!(missing.check_parent_bodies_exist(&original),Err(RuleError::MissingParents(m)) if m==original.header.parents));')
 for lock in (0,c['expected_daa']-1,c['expected_daa'],c['expected_daa']+1,499999999999,500000000000,c['expected_pmt']-1,c['expected_pmt'],c['expected_pmt']+1,2**64-1):
  for seqs in ([],[0],[2**64-1],[2**64-1,0],[0,2**64-1]):
   j=len(finality_cases);finality_cases.append((n,lock,seqs,c['expected_daa'],c['expected_pmt']))
   runs.append('let b='+block_expr([tx(0,[],1),tx(lock,seqs,2)])+f';let res=processor.check_block_transactions_in_context(&b);println!("clock {j} {{}}",match res{{Ok(())=>-1,Err(RuleError::TxInContextFailed(_,TxRuleError::NotFinalized(i)))=>i as i64,_=>-2}});')
 # Upstream lazy PMT actually yields failure on time lock with no PMT even if final seqs.
 runs.append('let no_pmt=Arc::new(BlockBodyProcessor{statuses_store:StatusStore(HashMap::new()),window_manager:WindowManager(None),transaction_validator:TransactionValidator});let b='+block_expr([tx(500000000000,[2**64-1],1)])+';assert!(matches!(no_pmt.check_block_transactions_in_context(&b),Err(RuleError::MissingMedian)));')
rust=rust.replace('RUNS','\n'.join(runs))
# Generate small current body and current fixed proof helper; use original
# source-only 320-row native fixture, not another stored copy.
archive_code=check(prior/'native_fixture_tests.blood','c98e6c8b8bd93fc95d521bef6d84de4c4c062f8b7d67670b8cc20b682d4b4816').decode().replace('namespace kaspa.full_window_authority','namespace kaspa.tn10_temporal',1)
lines=['namespace kaspa.tn10_temporal','fn unhex(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for i in 0..s.len()/2{let a=s[i*2];let b=s[i*2+1];let x=if a<=57{a-48}else{a-87};let y=if b<=57{b-48}else{b-87};v.push((x<<4)|y)};move v}',f'fn current_input()->kaspa.tn10_bundle.Input{{kaspa.tn10_bundle.Input{{id:{arr(hx(current["hash"]))},preimage:unhex(b"{current["header_hex"]}")}}}}','fn current_body()->Vec<Vec<u8>>{['+','.join('unhex(b"'+x+'")'for x in current['tx_preimages'])+']}']
with tempfile.TemporaryDirectory(prefix='blood-temporal-context-')as tmp:
 w=Path(tmp);(w/'oracle.rs').write_text(rust)
 subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 outs=subprocess.run([str(w/'oracle')],capture_output=True,text=True,check=True).stdout.splitlines()
 rw={int(l.split()[1]):l.split()[2:]for l in outs if l.startswith('window ')};fc={int(l.split()[1]):int(l.split()[2])for l in outs if l.startswith('clock ')};assert len(fc)==len(finality_cases) and len(rw)==2
 for n,pr in zip((283,320),claims):
  c=pr['claim'];bits,pm,daa,blue,added,past,non=rw[n];assert (int(bits),int(pm),int(daa),int(blue),past,int(non))==(c['expected_bits'],c['expected_pmt'],c['expected_daa'],c['subject']['blue'],c['subject']['work'],len(c['non_daa']))
  # A second independent Python target/work reconstruction from original
  # data ensures typed BN harness's numeric results not derived from Blood.
  to_target=lambda bits:(bits&0xffffff)>>(8*(3-(bits>>24))) if bits>>24<=3 else (bits&0xffffff)<<(8*((bits>>24)-3))
  expected_added=sum((1<<256)//(to_target(x['bits'])+1)for x in c['ordered_mergeset']);assert int(added,16)==expected_added and int(past,16)==int(c['selected']['work'],16)+expected_added
  ts=[r['ts']for r in c['retained_pmt']];ts.sort();i=(len(ts)+11+1)//2;assert (sum(ts[i-11:i])+5)//11==int(pm)
  d=c['retained_daa'];lo=min(d,key=lambda r:(r['ts'],int(r['work'],16),hx(r['id'])));av=(sum(to_target(r['bits'])for r in d)-to_target(lo['bits']))//31;target=min((2**255-1),av*max(max(r['ts']for r in d)-lo['ts'],1)//62000);sz=(target.bit_length()+7)//8;cp=(target<<8*(3-sz))if sz<=3 else target>>8*(sz-3);sz+=int(bool(cp&0x800000));cp=cp>>8 if cp&0x800000 else cp;assert cp|(sz<<24)==int(bits)
  print('archive row',n,'actual Rust bits/PMT/DAA/blue/added/past/non-DAA',rw[n],flush=True)
 for j,(n,lock,seqs,daa,pmt)in enumerate(finality_cases):
  if j%10==0:lines.append(f'test "actual Rust containing-block finality boundary group {j}" {{')
  result=fc[j];want='.Checked(1)'if result==-1 else f'.NotFinalized(1,{result})';lines.append(f'assert timing_one({lock},{seqs},1,.Some([{daa},{pmt}]))=={want}')
  if j%10==9:lines.append('}')
 lines+=['test "missing clocks cannot be supplied by max sequences or wall time" {','assert timing_one(500000000000,[std.u64.MAX],1,.None)==.MissingMedian(1)','assert timing_one(1,[std.u64.MAX],1,.None)==.MissingDaa(1)','assert timing_one(0,[0],1,.None)==.Checked(1)','assert add24(Vec.filled(24,255u8),Vec.filled(24,1u8)) is .Err(.Overflow)','}']
 lines+=['test "genuine actual TN10 candidate fixed proof and body do not confer accepted temporal history" {','let .Some(g)=kaspa.genesis_bootstrap.bootstrap(.Testnet10) else{assert false;return}','let .Ok(p)=kaspa.full_window_authority.seal_genesis(g) else{assert false;return}','let i=current_input()',f'let .Ok(b)=kaspa.tn10_bundle.open_bundle([i.clone()],{arr(hx(receipt["current_bundle_pin"]))},1798150300000) else{{assert false;return}}','let .Ok(r)=wait_current(p,b,i,current_body()) else{assert false;return}','assert r.actual_fixed_pow_checked&&r.prior_tn10&&r.missing_direct_predecessors.len()==3&&r.required_daa_capacity==661&&r.required_pmt_capacity==27&&r.unresolved_inputs==48&&r.declared_daa==658139602&&r.declared_coinbase_subsidy==259565436','assert r.temporal==.Checked(7)&&!r.predecessor_authorized&&!r.activation_history_authenticated&&!r.daa_window_authenticated&&!r.pmt_window_authenticated&&!r.processing_pruning_authenticated&&!r.live_parent_body_status_authenticated&&!r.past_work_authenticated&&!r.live_admission_allowed','assert wait_current(p,b,i,[]) is .Err(.Body)','}']
 native=lines+['test "two actual full-window archive bodies: cumulative work, DAA, PMT, source parents and finality" {','let .Some(g)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else{assert false;return}','let src=original_archive()','let .Ok(a)=kaspa.archive_context.reconstruct(g,src) else{assert false;return}']
 for n,pr in zip((283,320),claims):
  c=pr['claim'];bits,pm,daa,blue,added,past,non=rw[n];b=history[n];h=header(b['header']);source=arr(hx(receipt['archive_header_identity_pin']));pin=arr(hx(pr['proof_pin']));native += [f'let head{n}=unhex(b"{h.hex()}")',f'let .Ok(r{n})=review_archive(a,g,{n},head{n},{source},{pin}) else{{assert false;return}}',f'assert r{n}.bits=={bits}&&r{n}.pmt=={pm}&&r{n}.daa=={daa}&&r{n}.blue_score=={blue}&&r{n}.added_work=={arr(hx(added))}&&r{n}.past_work=={arr(hx(past))}&&r{n}.daa_count==32&&r{n}.pmt_count==27',f'assert r{n}.id=={arr(hx(c["subject"]["id"]))}&&r{n}.selected=={arr(hx(c["selected"]["id"]))}&&r{n}.parent_bodies=={len(b["header"]["parentsByLevel"][0])}&&r{n}.temporal==.Checked(2)&&r{n}.original_signed_ordinary==1&&r{n}.subsidy==44000000000&&r{n}.archive_scope_only&&r{n}.skip_pow&&!r{n}.live_parent_status_authenticated&&!r{n}.current_admission_allowed']
 native+= [f'assert review_archive(a,g,283,head320,{source},{arr(hx(claims[0]["proof_pin"]))}) is .Err(.Header)',f'assert review_archive(a,g,283,head283,{source},Vec.filled(32,0u8)) is .Err(.Proof)',f'assert review_archive(a,g,250,head283,{source},Vec.filled(32,0u8)) is .Err(.Proof)','let i=current_input()',f'let .Ok(b)=kaspa.tn10_bundle.open_bundle([i.clone()],{arr(hx(receipt["current_bundle_pin"]))},1798150300000) else{{assert false;return}}',f'let .Ok(p)=kaspa.full_window_authority.seal_archive(a,g,283,{source}) else{{assert false;return}}','let .Ok(w)=wait_current(p,b,i,current_body()) else{assert false;return}','assert !w.prior_tn10&&!w.predecessor_authorized&&!w.past_work_authenticated&&!w.live_admission_allowed','}']
 # Adapt existing known full-window staging; only manifests resolve existing
 # duplicate identical namespaces. No prior production/test source edits.
 names=['utxo-state','utxo-commitment','block-work','sequence-commit','peer-block-body-transport/body','peer-block-body-transport/deps/transaction-codec','peer-block-body-transport/deps/merkle','peer-block-body-transport/deps/peer-header/transport','peer-block-body-transport/deps/peer-header/deps/header-parser','coinbase-context-validation','genesis-bootstrap','genesis-to-first-child','pow-validation','ghostdag-bounded-archive','archive-context-windows','tn10-header-bundle-context','full-window-history-authority','core-workspace/body','block-body-validation','transaction-validation','transaction-context-validation','storage-mass','script-crypto','signature-verification','script-signature-context','next-tn10-tx-context-integration',here.name]
 allowed={'core-workspace/body':('parse','package'),'block-body-validation':('body_isolation','package'),'transaction-validation':('validation','package'),'transaction-context-validation':('contextual','package'),'storage-mass':('mass','package'),'script-crypto':('hash_ops','sighash','package'),'signature-verification':('verify','package'),'script-signature-context':('context','package'),'next-tn10-tx-context-integration':('roster','package')}
 for folder in names:
  dst=w/folder;dst.mkdir(parents=True)
  for f in sorted((bp/folder).glob('*.blood')):
   if folder in allowed and f.stem not in allowed[folder]:continue
   if f.name.endswith('_tests.blood')or f.name in ('tests.blood','fixtures.blood','protoc_vectors.blood'):continue
   shutil.copyfile(f,dst/f.name)
 def edit(f,old,new):p=w/f;s=p.read_text();assert old in s,(f,old);p.write_text(s.replace(old,new))
 edit('sequence-commit/package.blood','  toolchain: "0.0.22"\n','');edit('genesis-bootstrap/package.blood','kaspa_coinbase_reward','kaspa_coinbase_context_validation')
 hp=w/'peer-block-body-transport/deps/peer-header/deps/header-parser';pow=w/'pow-validation';bundle=w/'tn10-header-bundle-context';codec=w/'peer-block-body-transport/deps/transaction-codec'
 assert (pow/'header.blood').read_bytes()==(hp/'header.blood').read_bytes();(pow/'header.blood').unlink();edit('pow-validation/package.blood','caps: []','caps: []\n deps: [Dep {name:"kaspa_header_parser"}]')
 for stem,folder in [('header',hp),('hash',hp),('parse',hp),('pow',pow),('target',pow),('work',w/'block-work')]:
  f=bundle/(stem+'.blood');assert f.read_bytes()==(folder/f.name).read_bytes();f.unlink()
 p=bundle/'package.blood';t=p.read_text();p.write_text(t[:t.rfind('}')]+ ' deps:[Dep {name:"kaspa_header_parser"},Dep {name:"kaspa_public_pow_validation"},Dep {name:"kaspa_block_work"}]\n}\n')
 for stem in ('blake2','blake3','tx'):assert (bp/'core-workspace/txcodec'/(stem+'.blood')).read_bytes()==(codec/(stem+'.blood')).read_bytes()
 for d in ('core-workspace/body','block-body-validation','next-tn10-tx-context-integration'):edit(d+'/package.blood','kaspa_txcodec','blood_kaspa_tx_hash_lab')
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(names)+',toolchain:"0.0.22"}\n')
 dest=w/here.name;print('actual Rust timing comparisons',len(fc),'two full window computations; current actual fixed proof body 48 unresolved refs',flush=True)
 for engine,ts in [('vm',lines)]+([('native',native)]if a.native else[]):
  (dest/'tests.blood').write_text('\n'.join(ts)+'\n')
  if engine=='native':(dest/'archive_fixture.blood').write_text(archive_code)
  for cmd in [['blood','check'],['blood','lint'],['blood','test','--engine',engine,'--timeout','240']]:subprocess.run(cmd,cwd=w,check=True)

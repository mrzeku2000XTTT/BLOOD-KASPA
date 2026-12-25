from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,re,subprocess,tempfile
D=Path(__file__).resolve().parent;R=D.parent/'next-tn10-ibd-renegotiation-review';A=D.parent/'next-tn10-block-serving-progression';G='2607c4629fe3eddad4e957247c6955358fc96e04'
sha=lambda x:hashlib.sha256(x).hexdigest()
PIN={'consensus/src/consensus/mod.rs':'4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d',
'consensus/src/processes/pruning.rs':'672951c18621b507617b7a5e68bdae2ee0d29962357d092b879236b34886bcf4',
'consensus/core/src/config/bps.rs':'83d237e2160d7ccb6d4400bc0cf32e4409ae67aef751559344bc533e2b625957',
'consensus/core/src/config/constants.rs':'e7994573e3cd7fa8e558ef12dd7366beb1a1ef2579a7093fe6666c793a5ea5e1',
'consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233',
'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7',
'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3',
'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4'}
def meth(s,n):
 a=s.index(n);i=s.index('{',a)+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
def main(a):
 src={k:subprocess.check_output(['git','-C',str(a.reference),'show',G+':'+k])for k in PIN};assert {k:sha(v)for k,v in src.items()}==PIN
 con=src['consensus/src/consensus/mod.rs'].decode();pr=src['consensus/src/processes/pruning.rs'].decode();bps=src['consensus/core/src/config/bps.rs'].decode();constants=src['consensus/core/src/config/constants.rs'].decode();params=src['consensus/core/src/config/params.rs'].decode();flow=src['protocol/flows/src/ibd/flow.rs'].decode()
 assert 'blockrate: BlockrateParams::new::<10>()'in params[params.index('pub const TESTNET_PARAMS:'):]
 cc='\n'.join(re.search(r'pub const '+n+r': u64 = [0-9_]+;',constants).group(0)for n in ['FINALITY_DURATION','PRUNING_DURATION','MERGE_DEPTH_DURATION'])
 # Original upstream methods, with typed retained synthetic chain/claims
 # and no persistent writes. The expected-pov sample calculation is
 # composed in Blood by existing pruningchain; Rust fixture maps exact
 # expected points for linear score/profile, separately checks each
 # pointed header claim and exact queue handling.
 rs='''use std::{collections::VecDeque,future::Future,task::{Context,Poll,Waker},fmt};
type Hash=u64;type KType=u64;
'''+cc+'''
struct Bps<const BPS:u64>;
impl<const BPS:u64>Bps<BPS>{'''+''.join(meth(bps,k)for k in ['pub const fn ghostdag_k()','pub const fn mergeset_size_limit()','pub const fn merge_depth_bound()','pub const fn finality_depth()','pub const fn pruning_depth()'])+'''}
#[derive(Debug)]enum ConsensusError{General(&'static str),GeneralOwned(String)}
type ConsensusResult<T>=Result<T,ConsensusError>;
#[derive(Debug)]enum PruningImportError{WrongHeaderPruningPoint(Hash,Hash),MissingPointedPruningPoint,WrongPointedPruningPoint,UnpointedPruningPoint}
impl fmt::Display for PruningImportError{fn fmt(&self,f:&mut fmt::Formatter)->fmt::Result{write!(f,"{:?}",self)}}
type PruningImportResult<T>=Result<T,PruningImportError>;
#[derive(Clone,Copy)]struct Gd{id:Hash,blue_score:u64,selected_parent:Hash}
#[derive(Clone,Copy)]struct Header{hash:Hash,blue_score:u64,pruning_point:Hash,timestamp:u64}
#[derive(Clone)]struct Data{selected:Vec<Hash>,scores:Vec<u64>,claims:Vec<Hash>,expected:Vec<Hash>}
impl Data{fn get_header(&self,h:Hash)->Result<Header,()>{self.scores.get(h as usize).map(|s|Header{hash:h,blue_score:*s,pruning_point:self.claims[h as usize],timestamp:0}).ok_or(())}
 fn get_blue_score(&self,h:Hash)->Result<u64,()>{self.scores.get(h as usize).copied().ok_or(())}
 fn get_compact_data(&self,h:Hash)->Result<Gd,()>{self.scores.get(h as usize).map(|s|Gd{id:h,blue_score:*s,selected_parent:self.selected[h as usize]}).ok_or(())}}
#[derive(Clone)]struct Reach{selected:Vec<Hash>}
impl Reach{fn is_chain_ancestor_of(&self,low:Hash,mut high:Hash)->bool{loop{if high==low{return true}if high==0||high as usize>=self.selected.len(){return false}high=self.selected[high as usize]}}
 fn forward_chain_iterator(&self,low:Hash,mut high:Hash,_:bool)->std::vec::IntoIter<Hash>{let mut q=vec![];while high!=low&&high!=0{q.push(high);high=self.selected[high as usize]}if high==low{q.push(low)}else{return vec![].into_iter()}q.reverse();q.into_iter()}}
struct Samples;impl Samples{fn insert(&self,_:Hash,_:Hash)->Result<(),()>{Ok(())}}
trait Idempotent{fn idempotent(self)->Self;}impl Idempotent for Result<(),()>{fn idempotent(self)->Self{self}}
struct Reply{pruning_point:Hash,pruning_sample:Hash}
struct Past(Vec<Hash>);impl Past{fn get(&self,i:u64)->Option<Hash>{self.0.get(i as usize).copied()}}
struct PruningManager{reachability_service:Reach,headers_store:Data,ghostdag_store:Data,pruning_samples_store:Samples,past_pruning_points_store:Past,pruning_depth:u64,genesis_hash:Hash}
impl PruningManager{fn expected_header_pruning_point(&self,x:Gd)->Reply{Reply{pruning_point:self.headers_store.expected[x.id as usize],pruning_sample:0}}
'''+''.join(meth(pr,k)for k in ['pub fn is_pruning_sample(','fn finality_score(','fn is_pruning_point_in_pruning_depth(','pub fn is_valid_pruning_point(','pub fn pruning_points_on_path_to_syncer_sink(','pub fn are_pruning_points_in_valid_chain('])+'''}
#[derive(Clone,Copy)]struct Params{f:u64}impl Params{fn finality_depth(&self)->u64{self.f}}
struct Config{params:Params,p:u64}impl Config{fn pruning_depth(&self)->u64{self.p}}
struct Services{pruning_point_manager:PruningManager,reachability_service:Reach}
struct PP{point:Hash,index:u64}
impl PP{fn read(&self)->&Self{self}fn pruning_point(&self)->Option<Hash>{Some(self.point)}fn pruning_point_and_index(&self)->Option<(Hash,u64)>{Some((self.point,self.index))}}
struct Tip{hash:Hash}impl Tip{fn read(&self)->&Self{self}fn get(&self)->Option<&Self>{Some(self)}}
struct Storage{headers_selected_tip_store:Tip}
struct Consensus{data:Data,services:Services,config:Config,pruning_point_store:PP,storage:Storage}
impl Consensus{fn get_header(&self,h:Hash)->Result<Header,()>{self.data.get_header(h)}fn get_ghostdag_data(&self,h:Hash)->Result<Gd,()>{self.data.get_compact_data(h)}
'''+meth(con,'fn get_and_verify_path_to_new_pruning_point(')+meth(con,'fn validate_pruning_points(')+'''}
macro_rules! info{($($t:tt)*)=>{{}}}
#[derive(Debug)]enum ProtocolError{OtherOwned(String)}
struct ConsensusProxy{ts:u64}impl ConsensusProxy{async fn async_get_header(&self,_:Hash)->Option<Header>{Some(Header{hash:0,blue_score:0,pruning_point:0,timestamp:self.ts})}async fn async_get_headers_selected_tip(&self)->Hash{0}}
struct Flow;impl Flow{'''+meth(flow,'async fn validate_staging_timestamps(')+'''}
fn run<F:Future>(f:F)->F::Output{let mut p=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match p.as_mut().poll(&mut c){Poll::Ready(x)=>x,Poll::Pending=>panic!("fixture")}}
fn build(old:Hash,hst:Hash,past:Vec<Hash>,bad:Option<Hash>)->Consensus{
 let selected=(0..22).map(|i|if i==0{65535}else if i==21{5}else{i-1}).collect::<Vec<_>>();
 let scores=(0..22).collect::<Vec<_>>();
 let expected=(0u64..22).map(|i|i.saturating_sub(6)/2*2).collect::<Vec<_>>();
 let mut claims=expected.clone();if let Some(i)=bad{claims[i as usize]=0}
 let data=Data{selected:selected.clone(),scores,claims,expected};
 let reach=Reach{selected};
 let pm=PruningManager{reachability_service:reach.clone(),headers_store:data.clone(),ghostdag_store:data.clone(),pruning_samples_store:Samples,past_pruning_points_store:Past(past.clone()),pruning_depth:6,genesis_hash:0};
 Consensus{data,services:Services{pruning_point_manager:pm,reachability_service:reach},config:Config{params:Params{f:2},p:6},pruning_point_store:PP{point:old,index:past.len() as u64-1},storage:Storage{headers_selected_tip_store:Tip{hash:hst}}}
}
fn main(){
 println!("PARAMS:{},{}",Bps::<10>::finality_depth(),Bps::<10>::pruning_depth());
'''
 cases=[('good',2,6,20,None),('sample',2,5,20,None),('depth',2,16,20,None),('ancestry',2,6,21,None),('bad_claim',2,6,20,15),('old_missing',14,8,20,None),('new_missing',12,10,20,None),('missing_context',2,99,20,None)]
 for name,old,new,sink,bad in cases:
  b='None'if bad is None else f'Some({bad})'
  rs+=f'println!("PATH_{name}:{{:?}}", build({old},20,vec![0,{old}],{b}).get_and_verify_path_to_new_pruning_point({new},{sink}));\n'
 for name,hst,sink,hist in [('good',20,20,[0,2,4,6]),('hst',11,20,[0,2,4,6]),('sink',20,11,[0,2,4,6]),('history',20,20,[0,2,2,4,6])]:
  rs+=f'println!("POST_{name}:{{:?}}",build(6,{hst},vec!{hist},None).validate_pruning_points({sink}));\n'
 times=[(1,0),(0,0),(0,599999),(0,600000),(1000,601000),(1000,601001),(2**64-1,2**64-1),(2**64-1-600000,2**64-1)]
 for i,(c,s) in enumerate(times):rs+=f'println!("TIME{i}:{{}}",run(Flow.validate_staging_timestamps(&ConsensusProxy{{ts:{c}}},&ConsensusProxy{{ts:{s}}})).is_ok());\n'
 rs+='}\n'
 # Macro lexical order needed in standalone oracle. Exact functions
 # still compiled unchanged; move typed mock logging macro before uses.
 rs=rs.replace('macro_rules! info{($($t:tt)*)=>{{}}}','')
 rs='macro_rules! info{($($t:tt)*)=>{{}}}\n'+rs
 prev=(R/'VECTORS.json').read_bytes();assert sha(prev)=='89d1f78d9d94a9bdee9e97003c493dd6db564c96bf3c4a1d97a22bf017d8f1b7'
 meta=json.loads(prev);V={}
 for l in (R/'vectors.blood').read_text().splitlines():
  m=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',l)
  if m and (m[1].startswith(('id','header','block','locator_'))or m[1]in ['unknown','full_request']):
   raw=bytes(ast.literal_eval(m[2]));assert sha(raw)==meta['vectors'][m[1]]['sha256'];V[m[1]]=raw
 old=json.loads((A/'VECTORS.json').read_text());assert sha((A/'VECTORS.json').read_bytes())=='916c6c00b746334ff95b884c33502a37d3c9065db9181bb1a796aa13fa2213a1'
 rows=list(map(int,old['rows']));have={j for j in rows if old['rows'][str(j)]['body_in_projection']}
 q=D.parent/'next-tn10-postbody-regression/body_oracle.py';assert sha(q.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
 sp=importlib.util.spec_from_file_location('body_oracle',q);b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b);h=b.h;heads,_,_=b.sources()
 V['root170']=bytes.fromhex(heads[170]['header']['utxoCommitment']);V['root172']=bytes.fromhex(heads[172]['header']['utxoCommitment'])
 dates=[int(heads[j]['header']['timestamp']) for j in [85,172]]
 with tempfile.TemporaryDirectory(prefix='catchup-readiness-ref-')as tmp:
  t=Path(tmp);(t/'oracle.rs').write_text(rs)
  subprocess.run([str(a.rustc),'--edition=2021','-Awarnings',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
  oracle=subprocess.check_output([str(t/'oracle')],text=True).splitlines()
  results=dict(x.split(':',1)for x in oracle)
  assert results['PARAMS']=='432000,1080000'
  assert results['PATH_good']=='Ok([6, 4])'
  assert results['PATH_sample'].startswith('Err(General("the alleged pruning point is not')
  assert results['PATH_depth'].startswith('Err(General("declared pruning point is not of sufficient depth')
  assert results['PATH_ancestry'].startswith('Err(General("new pruning point is not in the past')
  assert results['PATH_bad_claim'].startswith('Err(GeneralOwned("pruning points en route')
  assert results['PATH_old_missing'].startswith('Err(General("old pruning points')
  assert results['PATH_new_missing'].startswith('Err(General("new pruning point is inconsistent')
  assert results['PATH_missing_context'].startswith('Err(General("Catchup cannot')
  assert results['POST_good']=='Ok(())'and results['POST_hst'].startswith('Err(General("pruning point does not coincide with the synced header selected tip')
  assert results['POST_sink'].startswith('Err(General("pruning point does not coincide with the syncer')
  assert results['POST_history'].startswith('Err(GeneralOwned("past pruning points')
  flags=[results[f'TIME{i}']=='true'for i in range(len(times))];assert flags==[False,False,False,True,True,True,False,True]
  for k,x in src.items():
   if k.endswith('.proto'):(t/Path(k).name).write_bytes(x)
  def env(n,body=''):return subprocess.check_output([str(a.protoc),'-I'+str(t),'--encode=protowire.KaspadMessage','messages.proto'],input=f'{n} {{ {body} }}'.encode())
  V['req_equal']=env('requestHeaders',h.htext('lowHash',V['id172'])+h.htext('highHash',V['id172']))
  V['req_wrong']=env('requestHeaders',h.htext('lowHash',V['id170'])+h.htext('highHash',V['id170']))
  V['done']=env('DoneHeaders')
 ledger={'scope':'Actual archived TN10 negative candidate sample/depth evidence, exact synthetic retained chain path and working-copy checks only; no current proof/adoption/commit.','upstream':G,'source_sha256':PIN,'source_renegotiation_sha256':sha(prev),'archive_projection_pin':meta['archive_projection_pin'],'tn10_depths':[432000,1080000],'historical_candidate_scores':[int(heads[j]['header']['blueScore'])for j in [170,169,172]],'historical_reported_tip_timestamp_pair':dates,'rust_oracle_sha256':sha(rs.encode()),'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'rust_events':oracle,'vectors':{k:{'bytes':len(v),'sha256':sha(v)}for k,v in V.items()}}
 text='namespace kaspa.catchupreadiness\n'+''.join(f'priv fn v_{k}()->Vec<u8>{{{list(v)}}}\n'for k,v in V.items())
 text+='priv fn v_inputs()->Vec<kaspa.blockserving.Input>{['+','.join('kaspa.blockserving.Input{header:v_header'+str(j)+'(),block_payload:'+('.Some(v_block'+str(j)+'())'if j in have else'.None')+'}'for j in rows)+']}\n'
 text+='priv fn v_timestamps()->Vec<u64>{'+str(dates)+'}\n'
 text+='priv fn v_time_pairs()->Vec<Vec<u64>>{'+str([list(p)for p in times])+'}\npriv fn v_time_expected()->Vec<bool>{'+str(flags).lower()+'}\n'
 for n,s in [('vectors.blood',text),('VECTORS.json',json.dumps(ledger,indent=2)+'\n')]:
  if a.write:(D/n).write_text(s)
  else:assert (D/n).read_text()==s,n
 print('Verified',len(oracle),'actual Rust profile/path/history/timestamp outputs,',len(V),'historical/protoc vectors.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('--rustc',required=True,type=Path);p.add_argument('--protoc',required=True,type=Path);p.add_argument('--write',action='store_true');main(p.parse_args())

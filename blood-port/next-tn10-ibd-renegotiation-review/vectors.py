from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,os,re,subprocess,tempfile
D=Path(__file__).resolve().parent;A=D.parent/'next-tn10-block-serving-progression'
G='2607c4629fe3eddad4e957247c6955358fc96e04';sha=lambda x:hashlib.sha256(x).hexdigest()
PIN={
'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7',
'protocol/flows/src/ibd/negotiate.rs':'ee10809db1a8af684fffae5eb8191f52b18a4ba24e5bac4207cb8a6bc0d61fc3',
'protocol/flows/src/ibd/streams.rs':'3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8',
'protocol/flows/src/v10/request_pruning_point_utxo_set.rs':'b43282050f4672d614f1d5f6d766b462dfdf1b5555d2c657819c4f86e9c88f07',
'protocol/flows/src/v10/request_pruning_point_smt_state.rs':'7f2cbd6e7c12dbfbaac7d80c69f7e0e0c71212fd2de635d7109decc793b2ce98',
'consensus/src/consensus/mod.rs':'4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d',
'consensus/src/model/stores/pruning_meta.rs':'709eb02ce1befdb1da7cb1ed86b9634a039373ebbce8a908f45b8c13ea467c06',
'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4',
'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3',
'consensus/core/src/blockstatus.rs':'2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73'}
def method(s,n):
 a=s.index(n);i=s.index('{',a)+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
def main(a):
 src={k:subprocess.check_output(['git','-C',str(a.reference),'show',G+':'+k])for k in PIN}
 assert {k:sha(v)for k,v in src.items()}==PIN
 flow=src['protocol/flows/src/ibd/flow.rs'].decode();streams=src['protocol/flows/src/ibd/streams.rs'].decode();neg=src['protocol/flows/src/ibd/negotiate.rs'].decode();con=src['consensus/src/consensus/mod.rs'].decode()
 known=method(method(flow,'async fn determine_ibd_type('),'if let Some(highest_known_syncer_chain_hash)')
 start=method(flow,'async fn start_impl(&mut self)')
 assert 'return Err(e)' in start and 'self.ctx.try_set_ibd_running' in start
 assert 'negotiation_restart_counter > 32' in neg
 assert 'self.sync_new_smt_state(&session, pruning_point).await?' in flow and 'self.sync_new_utxo_set(&session, pruning_point).await?' in flow
 # exact receiver field27 expression and original top-level error propagation
 assert streams.count('ConsensusError::UnexpectedPruningPoint')==3
 assert 'Err(ConsensusError::UnexpectedPruningPoint) => return self.send_unexpected_pruning_point_message().await' in src['protocol/flows/src/v10/request_pruning_point_utxo_set.rs'].decode()
 assert src['protocol/flows/src/v10/request_pruning_point_smt_state.rs'].decode().count('ConsensusError::UnexpectedPruningPoint')==3
 assert 'set_pruning_smt_stable_flag(&mut batch, false)' in con and 'set_pruning_utxoset_stable_flag(&mut batch, false)' in con
 rs='''use std::{collections::VecDeque,future::Future,task::{Context,Poll,Waker}};
type Hash=u64;
#[derive(Debug)]enum ConsensusError{UnexpectedPruningPoint}
#[derive(Debug)]enum ProtocolError{Other(&'static str),ConsensusError(ConsensusError),RelationMissing}
#[derive(Debug)]enum IbdType{Sync{highest_known_syncer_chain_hash:Hash,is_utxo_stable:bool,is_smt_stable:bool,is_pp_anticone_synced:bool},PruningCatchUp{highest_known_syncer_chain_hash:Hash}}
#[derive(Copy,Clone)]enum BlockStatus{StatusInvalid,StatusUTXOValid,StatusUTXOPendingVerification,StatusDisqualifiedFromChain,StatusHeaderOnly}
impl BlockStatus{'''+method(src['consensus/core/src/blockstatus.rs'].decode(),'pub fn has_block_body(self)')+'''}
struct ConsensusProxy{point:Hash,sink:Hash,ancestor:Result<bool,()>,peer_leading:bool,body:bool,recent:Vec<Hash>,utxo:bool,smt:bool,anticone:bool}
impl ConsensusProxy{
 async fn async_pruning_point(&self)->Hash{self.point}
 async fn async_get_sink(&self)->Hash{self.sink}
 async fn async_is_chain_ancestor_of(&self,_:Hash,b:Hash)->Result<bool,ProtocolError>{if b==999{self.ancestor.map_err(|_|ProtocolError::RelationMissing)}else{Ok(self.peer_leading)}}
 async fn async_get_n_last_pruning_points(&self,n:usize)->Vec<Hash>{self.recent.iter().copied().take(n).collect()}
 async fn async_is_pruning_utxoset_stable(&self)->bool{self.utxo} async fn async_is_pruning_smt_stable(&self)->bool{self.smt}
 async fn async_is_pruning_point_anticone_fully_synced(&self)->bool{self.anticone}
 async fn async_get_block_status(&self,_:Hash)->Option<BlockStatus>{Some(if self.body{BlockStatus::StatusUTXOValid}else{BlockStatus::StatusHeaderOnly})}
}
macro_rules! info{($($t:tt)*)=>{{}}}
async fn decide(consensus:&ConsensusProxy,highest_known_syncer_chain_hash:Option<Hash>,syncer_pruning_point:Hash)->Result<IbdType,ProtocolError>{
'''+known+'''Err(ProtocolError::Other("No shared: excluded from this comparison"))}
struct Header{daa_score:u64} struct Block{header:Header}
struct RelayReceiver{rows:VecDeque<Block>} impl RelayReceiver{async fn recv(&mut self)->Result<Block,()>{self.rows.pop_front().ok_or(())}}
struct Ctx;impl Ctx{fn try_set_ibd_running(&self,_:u64,_:u64)->Option<()>{Some(())}}
struct Router;impl Router{fn key(&self)->u64{1}}
struct IbdFlow{relay_receiver:RelayReceiver,ctx:Ctx,router:Router,count:u64,fail:bool}
impl IbdFlow{async fn ibd(&mut self,_:Block)->Result<(),ProtocolError>{self.count+=1;if self.fail{Err(ProtocolError::ConsensusError(ConsensusError::UnexpectedPruningPoint))}else{Ok(())}}
'''+start+'''}
fn run<F:Future>(f:F)->F::Output{let mut p=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match p.as_mut().poll(&mut c){Poll::Ready(x)=>x,Poll::Pending=>panic!("fixture")}}
fn show(a:Result<bool,()>,point:u64,leading:bool,body:bool,stable:[bool;3],name:&str){
 let c=ConsensusProxy{point:169,sink:172,ancestor:a,peer_leading:leading,body,recent:vec![169,167,165,163,162],anticone:stable[0],smt:stable[1],utxo:stable[2]};
 println!("{}:{:?}",name,run(decide(&c,Some(999),point)));
}
fn main(){
 show(Ok(true),169,false,false,[true,true,true],"aligned_stable");
 show(Ok(true),169,false,false,[true,false,false],"aligned_transitional");
 show(Ok(true),169,false,false,[true,true,false],"aligned_utxo_only");
 show(Ok(true),167,false,false,[true,true,true],"lag_stable");
 show(Ok(true),167,false,false,[true,false,false],"lag_transitional");
 show(Ok(true),162,false,true,[true,true,true],"lag_outside_four");
 show(Ok(true),170,true,false,[true,true,true],"leading_no_body");
 show(Ok(true),172,true,true,[true,true,true],"leading_body");
 show(Ok(true),172,true,true,[true,true,false],"leading_transitional");
 show(Ok(true),737,false,false,[true,true,true],"unknown_point");
 show(Ok(false),169,false,false,[true,true,true],"finality_conflict");
 show(Err(()),169,false,false,[true,true,true],"incomplete_relation");
 for failure in [true,false]{
  let mut f=IbdFlow{relay_receiver:RelayReceiver{rows:VecDeque::from(vec![Block{header:Header{daa_score:1}},Block{header:Header{daa_score:2}}])},ctx:Ctx,router:Router,count:0,fail:failure};
  let res=run(f.start_impl());println!("flow_failure={}:attempts={} result={:?}",failure,f.count,res);
 }
}
'''
 # Reuse exact sealed archive fixture rows, verify each prior source pin.
 prev=(A/'VECTORS.json').read_bytes();assert sha(prev)=='916c6c00b746334ff95b884c33502a37d3c9065db9181bb1a796aa13fa2213a1'
 meta=json.loads(prev);V={}
 for line in (A/'vectors.blood').read_text().splitlines():
  r=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',line)
  if r and (r[1].startswith(('id','header','block'))or r[1]=='unknown'):
   z=bytes(ast.literal_eval(r[2]));assert sha(z)==meta['vectors'][r[1]]['sha256'];V[r[1]]=z
 rows=list(map(int,meta['rows']));have={j for j in rows if meta['rows'][str(j)]['body_in_projection']}
 P=Path(os.environ['BLOOD_RESTORED_PORT_ROOT'])
 raw=(P/'peer-pruning-wire-sync/VERIFICATION.json').read_bytes();assert sha(raw)=='72cf047e92c947f99b6cb90404c68224e69c90fd1192c833541ce02a2e56ce90'
 actual=[]
 def find(x):
  if isinstance(x,dict):
   if x.get('field')==27:actual.append(x)
   for v in x.values():find(v)
  elif isinstance(x,list):
   for i in x:find(i)
 find(json.loads(raw));assert len(actual)==4
 V['unexpected']=bytes.fromhex(actual[0]['wire_hex'])
 assert all(bytes.fromhex(x['wire_hex'])==V['unexpected'] and sha(V['unexpected'])==x['wire_sha256'] for x in actual)
 actual_gen=(P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json').read_bytes();assert sha(actual_gen)=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
 chunk,=[x for x in json.loads(actual_gen)['frames']if x['field']==25];V['empty_utxo']=bytes.fromhex(chunk['wire_hex']);assert sha(V['empty_utxo'])==chunk['wire_sha256']
 q=D.parent/'next-tn10-postbody-regression/body_oracle.py';assert sha(q.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
 sp=importlib.util.spec_from_file_location('body_oracle',q);b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b);h=b.h
 with tempfile.TemporaryDirectory(prefix='ibd-renegotiation-ref-')as tmp:
  t=Path(tmp);(t/'oracle.rs').write_text(rs)
  subprocess.run([str(a.rustc),'--edition=2021','-Awarnings',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
  oracle=subprocess.check_output([str(t/'oracle')],text=True).splitlines()
  assert len(oracle)==14 and oracle[-2].startswith('flow_failure=true:attempts=1 result=Err(ConsensusError(UnexpectedPruningPoint))') and oracle[-1]=='flow_failure=false:attempts=2 result=Ok(())'
  assert [s.split(':',1)[1].split('{',1)[0]for s in oracle[:12]]==['Ok(Sync ','Ok(Sync ','Ok(Sync ','Ok(Sync ','Err(Other("Local node is in a transitional state requiring external data to stabilize, but the syncer lags behind and is unable to provide said data"))','Err(Other("The syncer purports to have data in the recent future but their pruning point could not be easily recognized"))','Ok(PruningCatchUp ','Ok(Sync ','Ok(PruningCatchUp ','Err(Other("The syncer purports to have data in the recent future but their pruning point could not be easily recognized"))','Err(Other("peer is in a finality conflict with the local pruning point"))','Err(RelationMissing)']
  for k,x in src.items():
   if k.endswith('.proto'):(t/Path(k).name).write_bytes(x)
  def env(n,body=''):
   return subprocess.check_output([str(a.protoc),'-I'+str(t),'--encode=protowire.KaspadMessage','messages.proto'],input=f'{n} {{ {body} }}'.encode())
  V['full_request']=env('requestIBDChainBlockLocator')
  for name,ids in {
   'aligned':[172,169],'lag':[172,167],'lag_outside':[172,162],'lead_header':[172,170],'lead_body':[172],
   'unknown':[172,'unknown'],'conflict':[176,169],'incomplete':[161], 'noshared':['unknown','unknown2'],
   'first_zoom':[172,169,167],'restart_full':[176,170,169],'restart_zoom':[176,170],'empty':[]
  }.items():
   if 'unknown2' in ids:V['unknown2']=bytes([0x38])*32
   V['locator_'+name]=env('ibdChainBlockLocator',' '.join(h.htext('blockLocatorHashes',V[k if isinstance(k,str)else f'id{k}'])for k in ids))
  V['zoom_a']=env('requestIBDChainBlockLocator',h.htext('lowHash',V['id169'])+h.htext('highHash',V['id172']))
  V['zoom_b']=env('requestIBDChainBlockLocator',h.htext('lowHash',V['id170'])+h.htext('highHash',V['id176']))
  V['req_smt']=env('requestPruningPointSmtState',h.htext('pruningPointHash',V['id169']))
  V['req_utxo']=env('requestPruningPointUTXOSet',h.htext('pruningPointHash',V['id169']))
  V['metadata_one']=env('smtMetadata',f'data:{h.quote(bytes(96))} activeLanesCount:1')
  V['metadata_zero']=env('smtMetadata',f'data:{h.quote(bytes(96))} activeLanesCount:0')
  assert env('unexpectedPruningPoint')==V['unexpected']
 text='namespace kaspa.ibdrenegotiation\n'+''.join(f'priv fn v_{k}()->Vec<u8>{{{list(v)}}}\n'for k,v in V.items())
 text+='priv fn v_inputs()->Vec<kaspa.blockserving.Input>{['+','.join('kaspa.blockserving.Input{header:v_header'+str(j)+'(),block_payload:'+('.Some(v_block'+str(j)+'())'if j in have else'.None')+'}'for j in rows)+']}\n'
 ledger={'scope':'Known-chain IBD decision and genuine prior wrong-point field27 capture; historical archive-projection and reconstructed new locator/metadata sequences only, peer point movement not observed; all local status/flags are reported. No state import, active node or live peers.','upstream':G,'source_sha256':PIN,'archive_projection_pin':meta['projection_pin'],'prior_archive_vectors_sha256':sha(prev),'actual_wrong_point_capture_sha256':sha(raw),'actual_genesis_proof_capture_sha256':sha(actual_gen),'actual_wrong_point_frames':len(actual),'rust_oracle_sha256':sha(rs.encode()),'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'rust_events':oracle,'vectors':{k:{'bytes':len(v),'sha256':sha(v)}for k,v in V.items()}}
 for n,s in [('vectors.blood',text),('VECTORS.json',json.dumps(ledger,indent=2)+'\n')]:
  if a.write:(D/n).write_text(s)
  else:assert (D/n).read_text()==s,n
 print('Verified',len(oracle),'actual Rust branch/stop cases,',len(V),'canonical/protoc vectors,',len(actual),'exact prior wrong-point wire observations.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('--rustc',required=True,type=Path);p.add_argument('--protoc',required=True,type=Path);p.add_argument('--write',action='store_true');main(p.parse_args())

from pathlib import Path
import argparse,hashlib,importlib.util,json,re,subprocess,tempfile
D=Path(__file__).resolve().parent;G='2607c4629fe3eddad4e957247c6955358fc96e04'
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN={
'protocol/flows/src/v10/blockrelay/handle_requests.rs':'9edf19db1b85f33d9ba7502db3852c9a0251630ca4094e179d8dec1ff7bc4b26',
'protocol/flows/src/v10/request_block_locator.rs':'e42bd2cd79b7b146731272c91cda9a1eb02f21a1ae945712d6b50832d017ba27',
'consensus/src/processes/sync/mod.rs':'6fd4c4e8ff27381ffcf31dc93523443f9ab25d57b4e397fe297fa7b9b79c31fc',
'consensus/src/processes/traversal_manager.rs':'f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae',
'consensus/src/consensus/mod.rs':'4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d',
'protocol/p2p/src/common.rs':'d3624c8823f3d08bc2e584e9473154ebda327b9ff401a470bde92e106043c9a6',
'protocol/p2p/src/convert/block.rs':'e9fa6068fa8921ec2b2312c9aab59a0389c6d5cc7a5835898ae04c4f4e27bbd3',
'protocol/p2p/src/convert/tx.rs':'5be9aad0fae8df0702cc72425834ee189c5fadb15a3e460d033bb4e459f4423a',
'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4',
'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3',
'consensus/core/src/blockstatus.rs':'2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73'}
def meth(s,key):
 a=s.index(key);i=s.index('{',a)+1;n=1
 while n:n+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
def main(a):
 src={k:subprocess.check_output(['git','-C',str(a.reference),'show',G+':'+k])for k in PIN}
 assert {k:sha(v)for k,v in src.items()}==PIN
 relay=src['protocol/flows/src/v10/blockrelay/handle_requests.rs'].decode();loc=src['protocol/flows/src/v10/request_block_locator.rs'].decode()
 sync=src['consensus/src/processes/sync/mod.rs'].decode();traversal=src['consensus/src/processes/traversal_manager.rs'].decode();con=src['consensus/src/consensus/mod.rs'].decode();status=src['consensus/core/src/blockstatus.rs'].decode();common=src['protocol/p2p/src/common.rs'].decode()
 assert 'self.send_sink().await?' in relay and 'let hashes: Vec<_> = msg.try_into()?' in relay
 assert 'async_create_block_locator_from_pruning_point(high, limit as usize).await?' in loc
 assert 'response_id: $response_id, request_id: 0' in common
 assert 'self.validate_block_exists(high, false)?' in con
 # Original serving loop, status body predicate, get_block, locator and
 # traversal methods are compiled as-is with lightweight typed fixture
 # stores, no real node state/network.
 rs='''use std::{collections::HashMap,cell::RefCell,future::Future,task::{Context,Poll,Waker}};
#[derive(Clone,Copy,Hash,PartialEq,Eq,Debug)]struct Hash(u64);
impl Hash{fn is_origin(self)->bool{self.0==u64::MAX}}
#[derive(Clone,Copy)]enum BlockStatus{StatusInvalid,StatusUTXOValid,StatusUTXOPendingVerification,StatusDisqualifiedFromChain,StatusHeaderOnly}
impl BlockStatus{'''+meth(status,'pub fn has_block_body(self)')+'''}
trait Optional<T>{fn optional(self)->Result<Option<T>,()>;}
impl<T> Optional<T> for Option<T>{fn optional(self)->Result<Option<T>,()>{Ok(self)}}
struct Store<T>(HashMap<Hash,T>);
impl<T:Clone> Store<T>{fn get(&self,h:Hash)->Option<T>{self.0.get(&h).cloned()} fn read(&self)->&Self{self} fn get_header(&self,h:Hash)->Option<T>{self.get(h)}}
#[derive(Clone)]struct Block{header:Hash,transactions:Vec<u64>}
#[derive(Debug)]enum ConsensusError{BlockNotFound(Hash)}
type ConsensusResult<T>=Result<T,ConsensusError>;
struct Consensus{statuses_store:Store<BlockStatus>,headers_store:Store<Hash>,block_transactions_store:Store<Vec<u64>>}
impl Consensus{'''+meth(con,'fn get_block(&self, hash: Hash)')+'''async fn async_get_block(&self,h:Hash)->ConsensusResult<Block>{self.get_block(h)}}
enum Payload{Block(Hash)}
impl From<&Block> for Hash{fn from(b:&Block)->Hash{b.header}}
macro_rules! debug{($($t:tt)*)=>{{}}}
macro_rules! make_response{($kind:path,$msg:expr,$response_id:expr)=>{($kind($msg),$response_id)};}
struct Router{events:RefCell<Vec<(Hash,u32)>>}
impl Router{async fn enqueue(&self,(p,id):(Payload,u32))->ConsensusResult<()>{let Payload::Block(h)=p;self.events.borrow_mut().push((h,id));Ok(())}}
struct Service{router:Router}
impl Service{async fn serve(&self,session:&Consensus,hashes:Vec<Hash>,request_id:u32)->ConsensusResult<()>{
'''+meth(relay,'for hash in hashes')+'''Ok(())
}}
fn run<F:Future>(f:F)->F::Output{let mut p=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match p.as_mut().poll(&mut c){Poll::Ready(x)=>x,Poll::Pending=>panic!("fixture")}}
#[derive(Clone,Copy)]struct Gd{blue_score:u64,selected_parent:Hash}
#[derive(Clone)]struct Ghost(HashMap<Hash,Gd>);
impl Ghost{fn get_compact_data(&self,h:Hash)->Option<Gd>{self.0.get(&h).copied()}fn get_blue_score(&self,h:Hash)->Option<u64>{self.get_compact_data(h).map(|x|x.blue_score)}}
#[derive(Clone)]struct Reach{ghost:Ghost}
impl Reach{fn is_chain_ancestor_of(&self,low:Hash,mut high:Hash)->bool{while high!=Hash(0){if high==low{return true}let Some(v)=self.ghost.get_compact_data(high)else{return false};high=v.selected_parent}false}}
#[derive(Clone)]struct Traversal{ghostdag_store:Ghost,genesis_hash:Hash}
impl Traversal{'''+meth(traversal,'pub fn lowest_chain_block_above_or_equal_to_blue_score(')+'''}
#[derive(Debug)]enum SyncManagerError{LocatorLowHashNotInHighHashChain(Hash,Hash)}
type SyncManagerResult<T>=Result<T,SyncManagerError>;
struct Sync{reachability_service:Reach,ghostdag_store:Ghost,traversal_manager:Traversal}
impl Sync{'''+meth(sync,'pub fn create_block_locator_from_pruning_point(')+'''}
fn main(){
'''
 q=D.parent/'next-tn10-postbody-regression/body_oracle.py';assert sha(q.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
 sp=importlib.util.spec_from_file_location('body_oracle',q);b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b);h=b.h
 heads,bodies,meta=b.sources();chosen=list(range(161,173))+[176,85];have={162,164,172,176,85};info={};V={};ht={};bt={}
 for j in chosen:
  row=heads[j];x=row['header'];canonical=h.canonical(x)[0];assert b.b2(canonical,b'BlockHash').hex()==row['id'];V[f'id{j}']=bytes.fromhex(row['id']);ht[j]=h.headertext(x)
  if j in have:
   entry=bodies[j];assert entry['id']==row['id']
   txs=[b.parse_tx(bytes.fromhex(i))for i in entry['preimages']];full=[b.b2(bytes.fromhex(x),b'TransactionHash')for x in entry['preimages']]
   assert [x.hex()for x in full]==entry['full_hashes'] and [b.txid(t).hex()for t in txs]==entry['transaction_ids'] and b.merkle(full).hex()==x['hashMerkleRoot']
   bt[j]=' '.join('transactions { '+b.txtext(t)+' }'for t in txs)
  info[j]={'id':row['id'],'blue_score':int(x['blueScore']),'direct_parents':x['parents'][0]['parentHashes'],'canonical_sha256':sha(canonical),'body_in_projection':j in have}
 for j in list(range(162,173))+[176]:assert info[j]['direct_parents']==[info[171 if j==176 else j-1]['id']]
 assert info[85]['id']!=info[161]['id']
 V['unknown']=bytes([0x37])*32;assert V['unknown'].hex()not in [x['id']for x in heads]
 rs+='let ghost=Ghost(HashMap::from([(Hash(0),Gd{blue_score:0,selected_parent:Hash(0)}),'
 for j in chosen:
  parent=0 if j in [161,85]else 171 if j==176 else j-1
  rs+=f'(Hash({j}),Gd{{blue_score:{info[j]["blue_score"]},selected_parent:Hash({parent})}}),'
 rs+=']));let sy=Sync{reachability_service:Reach{ghost:ghost.clone()},ghostdag_store:ghost.clone(),traversal_manager:Traversal{ghostdag_store:ghost,genesis_hash:Hash(0)}};\n'
 lcases=[(172,0),(172,1),(172,2),(172,4),(172,100),(176,0),(161,0),(170,0),(85,0)]
 for j,l in lcases:
  rs+=f'println!("L{j}_{l}:{{:?}}",sy.create_block_locator_from_pruning_point(Hash({j}),Hash(161),Some({l})).map(|x|x.into_iter().map(|h|h.0).collect::<Vec<_>>()));\n'
 rs+='let c=Consensus{statuses_store:Store(HashMap::from(['
 for j in chosen:rs+=f'(Hash({j}),BlockStatus::{"StatusUTXOValid"if j in have else "StatusHeaderOnly"}),'
 # Additional synthetic status variants, not archive status claims.
 rs+='(Hash(777),BlockStatus::StatusInvalid),(Hash(778),BlockStatus::StatusUTXOPendingVerification),(Hash(779),BlockStatus::StatusDisqualifiedFromChain),])),headers_store:Store(HashMap::from(['
 for j in chosen+[777,778,779]:rs+=f'(Hash({j}),Hash({j})),'
 rs+='])),block_transactions_store:Store(HashMap::from(['
 for j in sorted(have|{777,778}):rs+=f'(Hash({j}),vec![{j}]),'
 rs+=']))};\n'
 rcases=[('dup',[162,164,162],400),('missing',[162,170,164],401),('unknown',[999,162],402),('empty',[],403),('zero',[176],0),('mixed',[85,172,176],404),('invalid_status',[777,162],405),('pending',[778],406),('no_transactions',[779],407)]
 for name,ids,r in rcases:
  rs+='let s=Service{router:Router{events:RefCell::new(vec![])}};'
  rs+=f'let result=run(s.serve(&c,vec!['+','.join('Hash('+str(x)+')'for x in ids)+f'],{r}));println!("R{name}:{{:?}}:{{:?}}",s.router.events.borrow().iter().map(|(h,r)|(h.0,*r)).collect::<Vec<_>>(),result);\n'
 rs+='}\n'
 with tempfile.TemporaryDirectory(prefix='block-serving-reference-')as tmp:
  t=Path(tmp);(t/'oracle.rs').write_text(rs)
  subprocess.run([str(a.rustc),'--edition=2021','-Awarnings',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
  result=subprocess.check_output([str(t/'oracle')],text=True).splitlines()
  # Validate exact original expected sequence/termination, not an invented
  # claim that historical header body omissions are current statuses.
  expected={
   'L172_0':'Ok([172, 171, 169, 165, 161])','L172_1':'Ok([172])','L172_2':'Ok([172, 171])','L172_4':'Ok([172, 171, 169, 165])','L172_100':'Ok([172, 171, 169, 165, 161])',
   'L176_0':'Ok([176, 171, 169, 165, 161])','L161_0':'Ok([161])','L170_0':'Ok([170, 169, 167, 163, 161])','L85_0':'Err(LocatorLowHashNotInHighHashChain(Hash(161), Hash(85)))',
   'Rdup':'[(162, 400), (164, 400), (162, 400)]:Ok(())','Rmissing':'[(162, 401)]:Err(BlockNotFound(Hash(170)))','Runknown':'[]:Err(BlockNotFound(Hash(999)))','Rempty':'[]:Ok(())','Rzero':'[(176, 0)]:Ok(())','Rmixed':'[(85, 404), (172, 404), (176, 404)]:Ok(())',
   'Rinvalid_status':'[]:Err(BlockNotFound(Hash(777)))','Rpending':'[(778, 406)]:Ok(())','Rno_transactions':'[]:Err(BlockNotFound(Hash(779)))'}
  assert dict(s.split(':',1)for s in result)==expected,(result,expected)
  for k,x in src.items():
   if k.endswith('.proto'):(t/Path(k).name).write_bytes(x)
  def enc(kind,body,proto='p2p.proto'):
   return subprocess.check_output([str(a.protoc),'-I'+str(t),'--encode=protowire.'+kind,proto],input=body.encode())
  def env(n,body='',req=0,resp=0):return enc('KaspadMessage',f'{n} {{ {body} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else ''),'messages.proto')
  for j in chosen:
   V[f'header{j}']=enc('BlockHeader',ht[j])
   if j in have:V[f'block{j}']=enc('BlockMessage','header { '+ht[j]+' } '+bt[j])
  for name,ids,r in rcases[:6]:
   V['req_'+name]=env('requestRelayBlocks',' '.join(h.htext('hashes',V[f'id{k}']if k!=999 else V['unknown'])for k in ids),req=r)
   for j in ids:
    if j not in have:break
    V[f'relay{j}_{r}']=env('block','header { '+ht[j]+' } '+bt[j],resp=r)
  import ast
  for j,l in lcases:
   V[f'locreq{j}_{l}']=env('requestBlockLocator',h.htext('highHash',V[f'id{j}'])+f' limit:{l}',req=600+j)
   e=expected[f'L{j}_{l}']
   if e.startswith('Ok('):
    ids=ast.literal_eval(e[3:-1]);V[f'locres{j}_{l}']=env('blockLocator',' '.join(h.htext('hashes',V[f'id{k}'])for k in ids),resp=600+j)
  V['loc_unknown']=env('requestBlockLocator',h.htext('highHash',V['unknown']),req=800)
  V['wrongroute']=env('requestRelayBlocks',h.htext('hashes',V['id162']),resp=400)
  V['malformed']=bytes([82,3,10,1,0])
 hp=bytes.fromhex(h.ARCHIVE);bp=bytes.fromhex(meta['sha256'])
 frame=lambda z:len(z).to_bytes(8,'little')+z
 serial=b'KBLBSP01'+hp+bp+len(chosen).to_bytes(8,'little')+b''.join(frame(V[f'header{j}'])+(b'\x01'+frame(V[f'block{j}'])if j in have else b'\x00')for j in chosen)
 pin=sha(serial);low=V['id161'].hex()
 A=D/'serving.blood';s=A.read_text()
 if a.write and 'ARCHIVE_PIN_PLACEHOLDER' in s:A.write_text(s.replace('ARCHIVE_PIN_PLACEHOLDER',pin).replace('LOW_PLACEHOLDER',low))
 else:assert f'hx(b"{pin}")' in s and f'hx(b"{low}")' in s
 # Fixture input body omissions are explicit; only five complete bodies.
 text='namespace kaspa.blockserving\n'+''.join(f'priv fn v_{k}()->Vec<u8>{{{list(v)}}}\n'for k,v in V.items())
 text+='priv fn v_inputs()->Vec<Input>{['+','.join('Input{header:v_header'+str(j)+'(),block_payload:'+('.Some(v_block'+str(j)+'())'if j in have else'.None')+'}'for j in chosen)+']}\n'
 ledger={'scope':'Immutable genuine archived canonical headers and five exact historical full blocks. Body omission is deliberately projected archive-only status and low161 is not actual pruning point. Original exact Rust methods compiled with typed local fixtures; no real status/consensus/network.','upstream':G,'source_sha256':PIN,'header_archive_sha256':h.ARCHIVE,'body_archive_sha256':meta['sha256'],'projection_pin':pin,'archive_low':low,'rows':info,'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'rust_oracle_sha256':sha(rs.encode()),'rust_events':result,'vectors':{k:{'bytes':len(v),'sha256':sha(v)}for k,v in V.items()}}
 for n,s in [('vectors.blood',text),('VECTORS.json',json.dumps(ledger,indent=2)+'\n')]:
  if a.write:(D/n).write_text(s)
  else:assert (D/n).read_text()==s,n
 print('Verified',len(chosen),'genuine canonical archive headers,',len(have),'full bodies,',len(result),'actual Rust events,',len(V),'protoc vectors. Projection pin',pin)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('--rustc',required=True,type=Path);p.add_argument('--protoc',required=True,type=Path);p.add_argument('--write',action='store_true');main(p.parse_args())

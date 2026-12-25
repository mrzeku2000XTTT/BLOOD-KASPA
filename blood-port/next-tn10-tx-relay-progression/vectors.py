"""Exact official Rust filters/ordered response loop and public archived tx bytes."""
import argparse,ast,hashlib,importlib.util,json,os,pathlib,re,shutil,subprocess,tempfile
D=pathlib.Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--port-root',type=pathlib.Path,required=True);p.add_argument('--upstream',type=pathlib.Path,required=True);p.add_argument('--rustc',type=pathlib.Path,required=True);p.add_argument('--verify',action='store_true');a=p.parse_args()
os.environ['BLOOD_RESTORED_PORT_ROOT']=str(a.port_root);os.environ['PYTHONDONTWRITEBYTECODE']='1'
import sys;sys.dont_write_bytecode=True
O=D.parent/'next-tn10-postbody-regression/body_oracle.py';assert sha(O.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
s=importlib.util.spec_from_file_location('txrelay_oracle',O);b=importlib.util.module_from_spec(s);s.loader.exec_module(b);h=b.h
P=a.port_root;G='2607c4629fe3eddad4e957247c6955358fc96e04'
head,body,meta=b.sources()
v={};txs={};info={}
for name,row,j in [('a',0,1),('b',1,1),('c',0,0)]:
 x=body[row];raw=bytes.fromhex(x['preimages'][j]);tx=b.parse_tx(raw)
 id=b.txid(tx);full=b.b2(raw,b'TransactionHash')
 assert id.hex()==x['transaction_ids'][j] and full.hex()==x['full_hashes'][j]
 v[name]=id;v['full_'+name]=full;v['canonical_'+name]=raw;txs[name]=tx
 info[name]={'row':row,'ordinal':j,'id':id.hex(),'full_hash':full.hex(),'version':tx[0],'coinbase':tx[4]==bytes([1])+bytes(19),'inputs':len(tx[1])}
assert info['a']['version']==info['b']['version']==0 and info['a']['inputs']>0 and info['b']['inputs']>0
assert info['c']['version']==1 and info['c']['coinbase']
v['m']=hashlib.sha256(b'BLOOD-TN10-diagnostic-notfound-id').digest()
assert len({v[k] for k in 'abcm'})==4
R=D.parent/'next-tn10-relay-orphan-progression';assert sha((R/'VECTORS.json').read_bytes())=='dbf148a89d6901b75dbcfa2c3785bcac2933f8b30e6ccec93514b5443e47741c'
rm=json.loads((R/'VECTORS.json').read_text())
for l in (R/'vectors.blood').read_text().splitlines():
 z=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',l)
 if z and z.group(1) in ['cap_pin','cap_locator','cap_done','cap_block','cap_body']:
  raw=bytes(ast.literal_eval(z.group(2)));assert sha(raw)==rm['vectors'][z.group(1)]['sha256'];v[z.group(1)]=raw
assert all(k in v for k in ['cap_pin','cap_locator','cap_done','cap_block','cap_body'])
pins={}
def src(n):
 raw=subprocess.check_output(['git','-C',str(a.upstream),'show',G+':'+n]);pins[n]=sha(raw);return raw
flow=src('protocol/flows/src/v10/txrelay/flow.rs').decode();ctx=src('protocol/flows/src/flow_context.rs').decode()
mp=src('mining/src/mempool/mod.rs').decode();acc=src('mining/src/mempool/model/accepted_transactions.rs').decode()
spread=src('protocol/flows/src/flowcontext/transactions.rs').decode();src('protocol/p2p/src/common.rs');src('protocol/p2p/src/convert/tx.rs')
assert 'MAX_INV_PER_TX_INV_MSG: usize = 131_072;' in spread
assert 'if !self.ctx.is_nearly_synced(&session).await' in flow and 'make_message!(' in flow
assert 'MAX_TPS_THRESHOLD: u64 = 3000;' in flow
def method(text,sig):
 lo=text.index(sig);start=text.index('{',lo);i=start+1;depth=1
 while depth:
  depth+=(text[i]=='{')-(text[i]=='}');i+=1
 return text[lo:i]
unknown=method(mp,'pub(crate) fn unknown_transactions(')
unaccepted=method(acc,'pub(crate) fn unaccepted(')
response_id=method(flow,'fn transaction_id(&self)')
loop=method(flow,'for transaction_id in transaction_ids')
recv=method(flow,'for request in requests')
over=re.search(r'let overage = if should_throttle[^;]+;',flow).group(0)
limit=re.search(r'let limit = MAX_TPS_THRESHOLD[^;]+;',flow).group(0)
# Read-only stateless typed oracle: ID numbers represent the same 4
# source identities. No mempool/consensus service or network adapter.
rust='''use std::{collections::{HashSet,VecDeque},future::Future,task::{Context,Poll,Waker}};
type TransactionId=u64;
struct Pool(HashSet<u64>);impl Pool{fn has(&self,id:&u64)->bool{self.0.contains(id)}
'''+unaccepted+'''}
struct Mempool{transaction_pool:Pool,orphan_pool:Pool,accepted_transactions:Pool}
impl Mempool{'''+unknown+'''}
struct RequestScope{req:TransactionId}
struct Ctx{busy:HashSet<TransactionId>}
impl Ctx{fn try_adding_transaction_request(&mut self,id:TransactionId)->Option<RequestScope>{if self.busy.insert(id){Some(RequestScope{req:id})}else{None}}}
struct Requester{ctx:Ctx}
impl Requester {
 fn plan(&mut self,transaction_ids:Vec<TransactionId>,should_throttle:bool,curr_p2p_tps:u64)->Vec<TransactionId>{
 const MAX_TPS_THRESHOLD:u64=3000;
 let mut requests=Vec::new();
'''+over+limit+loop+'''
 requests.into_iter().map(|r| r.req).collect()
 }}
#[derive(Clone)] struct Transaction(TransactionId);impl Transaction{fn id(&self)->TransactionId{self.0}}
enum Response{Transaction(Transaction),NotFound(TransactionId)}
impl Response{'''+response_id+'''}
#[derive(Debug)] enum ProtocolError{OtherOwned(String),ConnectionClosed}
struct Receiver{responses:VecDeque<Response>}
impl Receiver{
 async fn read_response(&mut self)->Result<Response,ProtocolError>{self.responses.pop_front().ok_or(ProtocolError::ConnectionClosed)}
 async fn run(&mut self,requests:Vec<RequestScope>)->Result<Vec<TransactionId>,ProtocolError>{
 let mut transactions: Vec<Transaction>= Vec::with_capacity(requests.len());
'''+recv+'''
 Ok(transactions.iter().map(|x|x.id()).collect())
 }}
fn run<F:Future>(f:F)->F::Output{let mut p=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match p.as_mut().poll(&mut c){Poll::Ready(v)=>v,Poll::Pending=>panic!("pure")}}
fn printvec(xs:Vec<u64>){println!("{}",xs.iter().map(|x|x.to_string()).collect::<Vec<_>>().join(","));}
fn main(){
'''
cases=[
 ([0,1,2,3,0],[],[],[],[],False,0),
 ([0,1,2,3,0],[0],[],[],[1],False,0),
 ([0,1,2,3,0],[],[1],[2],[3],False,0),
 ([0,1,2,3,0],[0],[1],[2],[3],False,0),
 ([0,1,2,3,0],[],[],[],[],True,5998),
 ([0,1,2,3,0],[],[],[],[],True,6000),
 ([0,1,2,3,0],[],[],[],[0],True,6000),
 ([0,1,2,3,0],[],[],[],[],True,3000),
 ([0,1,2,3,0],[],[],[],[],True,2**64-1),
]
def vec(l):return 'vec!['+','.join(map(str,l))+']'
for inv,r,o,accepted,busy,throttle,tps in cases:
 rust+=f'let mp=Mempool{{transaction_pool:Pool({vec(r)}.into_iter().collect()),orphan_pool:Pool({vec(o)}.into_iter().collect()),accepted_transactions:Pool({vec(accepted)}.into_iter().collect())}};\n'
 rust+=f'let mut rq=Requester{{ctx:Ctx{{busy:{vec(busy)}.into_iter().collect()}}}};printvec(rq.plan(mp.unknown_transactions({vec(inv)}),{str(throttle).lower()},{tps}u64));\n'
rust+='''let mk=||vec![RequestScope{req:0},RequestScope{req:1},RequestScope{req:2},RequestScope{req:3}];
let mut r=Receiver{responses:VecDeque::from(vec![Response::Transaction(Transaction(0)),Response::NotFound(1),Response::Transaction(Transaction(2)),Response::NotFound(3)])};printvec(run(r.run(mk())).unwrap());
let mut r=Receiver{responses:VecDeque::from(vec![Response::NotFound(1),Response::Transaction(Transaction(0))])};println!("{}",run(r.run(mk())).is_err());
let mut r=Receiver{responses:VecDeque::from(vec![Response::Transaction(Transaction(0))])};println!("{}",run(r.run(mk())).is_err());
}
'''
protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
with tempfile.TemporaryDirectory(prefix='tx-relay-oracle-') as temp:
 t=pathlib.Path(temp);(t/'oracle.rs').write_text(rust)
 subprocess.run([str(a.rustc),'--edition=2021',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
 result=subprocess.check_output([str(t/'oracle')],text=True).splitlines();assert len(result)==len(cases)+3 and result[-3:]==['0,2','true','true']
 for i,line in enumerate(result[:len(cases)]):v[f'expected_{i}']=b''.join(v['abcm'[int(x)]]for x in line.split(',') if x)
 for name in ['p2p.proto','messages.proto']:(t/name).write_bytes(src('protocol/p2p/proto/'+name))
 def env(n,txt='',req=0,resp=0):
  text=f'{n} {{ {txt} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')
  return subprocess.check_output([protoc,'-I'+str(t),'--encode=protowire.KaspadMessage','messages.proto'],input=text.encode())
 def list_body(keys):return ' '.join(h.htext('ids',v[k])for k in keys)
 v['inv_main']=env('invTransactions',list_body('abcma'))
 v['inv_empty']=env('invTransactions')
 v['inv_wrongroute']=env('invTransactions',list_body('abcma'),req=71)
 v['req_main']=env('requestTransactions',list_body('abcm'))
 v['req_wrongorder']=env('requestTransactions',list_body('bacm'))
 v['req_duplicate']=env('requestTransactions',list_body('abcma'))
 v['req_route']=env('requestTransactions',list_body('abcm'),req=71)
 v['req_empty']=env('requestTransactions')
 v['req_a']=env('requestTransactions',list_body('a'))
 for k in 'abc':
  v['tx_'+k]=env('transaction',b.txtext(txs[k]))
 v['tx_wrongroute']=env('transaction',b.txtext(txs['a']),resp=71)
 for k in 'abcm':
  v['nf_'+k]=env('transactionNotFound',h.htext('id',v[k]))
 v['nf_empty']=env('transactionNotFound')
 v['nf_wrongroute']=env('transactionNotFound',h.htext('id',v['b']),resp=71)
 v['reject']=env('reject')
 v['wrong_kind']=env('ping','nonce:1')
 v['malformed']=bytes([26,128])
out='namespace kaspa.txrelaycapture\n'+'\n'.join(f'priv fn v_{k}()->Vec<u8>{{{list(x)}}}'for k,x in v.items())+'\n'
doc={'scope':'Two genuine signed historical v0 ordinary txs and one genuine v1 coinbase structural witness (not relay admission); fabricated not-found ID; reconstructed original-protobuf messages only. Exact compiled Rust filter/request loop and response-order method with typed local diagnostic stubs. No external network, signing, current mempool or authority.','upstream':G,'source_sha256':pins,'archive_body_sha256':meta['sha256'],'transactions':info,'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'rust_oracle_source_sha256':sha(rust.encode()),'filter_cases':cases,'response_reference':result[-3:],'vectors':{k:{'sha256':sha(x),'bytes':len(x)}for k,x in v.items()}}
if a.verify:
 assert (D/'vectors.blood').read_text()==out and json.loads((D/'VECTORS.json').read_text())==json.loads(json.dumps(doc))
else:
 (D/'vectors.blood').write_text(out);(D/'VECTORS.json').write_text(json.dumps(doc,indent=2)+'\n')
print(len(cases),'compiled Rust filter/ownership cases, 3 exact ordered response cases,',len(v),'vectors')

"""Exact pinned transaction-serving loop and prior canonical relay evidence."""
import argparse,ast,hashlib,json,pathlib,re,subprocess,tempfile
D=pathlib.Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--upstream',type=pathlib.Path,required=True);p.add_argument('--rustc',type=pathlib.Path,required=True);p.add_argument('--verify',action='store_true');a=p.parse_args()
T=D.parent/'next-tn10-tx-relay-progression';L=D.parent/'next-tn10-tx-relay-request-lifecycle'
assert sha((T/'txrelay.blood').read_bytes())=='1bb6d744bfcec3b456e5c237bec6d978d3165d72c3faf57ebc0e754302ada7b5'
assert sha((L/'lifecycle.blood').read_bytes())=='6a31788ae92372d89c79f7d4322289c099c2cd6f52a88936610fe6bb6e3a7c02'
v={}
def parse(d,keys):
 m=json.loads((d/'VECTORS.json').read_text())
 for l in (d/'vectors.blood').read_text().splitlines():
  z=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',l)
  if z and z.group(1) in keys:
   b=bytes(ast.literal_eval(z.group(2)));assert sha(b)==m['vectors'][z.group(1)]['sha256'];v[z.group(1)]=b
 assert all(k in v for k in keys)
parse(T,['cap_pin','cap_locator','cap_done','cap_block','cap_body','a','b','c','m','full_a','full_b','canonical_a','canonical_b','tx_a','tx_b','nf_a','nf_b','nf_c','nf_m','inv_main','req_main'])
parse(L,['inv_a','inv_b','inv_ab','req_a','req_b','req_ab'])
G='2607c4629fe3eddad4e957247c6955358fc96e04';pins={}
def src(n):
 b=subprocess.check_output(['git','-C',str(a.upstream),'show',G+':'+n]);pins[n]=sha(b);return b.decode()
flow=src('protocol/flows/src/v10/txrelay/flow.rs');mp=src('mining/src/mempool/mod.rs');query=src('mining/src/model/tx_query.rs');src('protocol/flows/src/flow_context.rs');src('protocol/flows/src/flowcontext/transactions.rs')
def extract(s,needle):
 lo=s.index(needle);start=s.index('{',lo);i=start+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[lo:i]
loop=extract(flow,'for transaction_id in tx_ids')
get=extract(mp,'pub(crate) fn get_transaction(&self, transaction_id:')
assert 'TransactionQuery::TransactionsOnly' in loop and 'TransactionNotFoundMessage' in loop
assert 'if !self.ctx.is_nearly_synced(&session).await' in flow
rs='''use std::{collections::HashMap,cell::RefCell,sync::Arc,future::Future,task::{Context,Poll,Waker}};
type TransactionId=u64;
'''+query+'''
#[derive(Clone)] struct Tx(u64);
#[derive(Clone)] struct MutableTransaction{tx:Arc<Tx>}
#[derive(Clone)] struct Entry{mtx:MutableTransaction}
#[derive(Clone)] struct Mempool{transaction_pool:HashMap<u64,Entry>,orphan_pool:HashMap<u64,Entry>}
impl Mempool{'''+get+'''}
#[derive(Clone)] struct Manager{inner:Mempool}
impl Manager{async fn get_transaction(self,id:TransactionId,q:TransactionQuery)->Option<MutableTransaction>{self.inner.get_transaction(&id,q)}}
struct Ctx{manager:Manager}
impl Ctx{fn mining_manager(&self)->&Manager{&self.manager}}
struct TxMessage(u64);impl From<&Tx> for TxMessage{fn from(t:&Tx)->Self{Self(t.0)}}
struct TransactionNotFoundMessage{id:Option<u64>}
enum Payload{Transaction(TxMessage),TransactionNotFound(TransactionNotFoundMessage)}
macro_rules! make_message {($kind:path,$body:expr)=>{$kind($body)};}
struct Router{events:RefCell<Vec<(u64,bool)>>}
impl Router{async fn enqueue(&self,p:Payload)->Result<(),()>{match p{Payload::Transaction(t)=>self.events.borrow_mut().push((t.0,true)),Payload::TransactionNotFound(t)=>self.events.borrow_mut().push((t.id.unwrap(),false))};Ok(())}}
struct Service{ctx:Ctx,router:Router}
impl Service{async fn serve(&self,tx_ids:Vec<u64>)->Result<(),()>{
'''+loop+'''
 Ok(())
}}
fn run<F:Future>(f:F)->F::Output{let mut p=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match p.as_mut().poll(&mut c){Poll::Ready(x)=>x,Poll::Pending=>panic!("pure")}}
fn pool(ids:Vec<u64>)->HashMap<u64,Entry>{ids.into_iter().map(|i|(i,Entry{mtx:MutableTransaction{tx:Arc::new(Tx(i))}})).collect()}
fn case(r:Vec<u64>,o:Vec<u64>,req:Vec<u64>){let s=Service{ctx:Ctx{manager:Manager{inner:Mempool{transaction_pool:pool(r),orphan_pool:pool(o)}}},router:Router{events:RefCell::new(vec![])}};
 run(s.serve(req)).unwrap();println!("{}",s.router.events.borrow().iter().map(|(id,yes)|format!("{}:{}",id,if *yes{"T"}else{"N"})).collect::<Vec<_>>().join(","));
}
fn main(){
 case(vec![0],vec![1],vec![0,1,2,3,0]);
 case(vec![1],vec![0],vec![0,1]);
 case(vec![],vec![0,1],vec![0,1,2,3]);
 case(vec![0],vec![0,1],vec![0,1]);
 let m=Mempool{transaction_pool:pool(vec![0]),orphan_pool:pool(vec![1])};
 println!("{}",m.get_transaction(&1,TransactionQuery::TransactionsOnly).is_none());
 println!("{}",m.get_transaction(&1,TransactionQuery::OrphansOnly).is_some());
 println!("{}",m.get_transaction(&1,TransactionQuery::All).is_some());
}
'''
with tempfile.TemporaryDirectory(prefix='tx-peer-serving-reference-') as w:
 t=pathlib.Path(w);(t/'oracle.rs').write_text(rs)
 subprocess.run([str(a.rustc),'--edition=2021',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
 result=subprocess.check_output([str(t/'oracle')],text=True).splitlines()
 assert result==['0:T,1:N,2:N,3:N,0:T','0:N,1:T','0:N,1:N,2:N,3:N','0:T,1:N','true','true','true']
out='namespace kaspa.txpeerselection\n'+'\n'.join(f'priv fn v_{k}()->Vec<u8>{{{list(x)}}}'for k,x in v.items())+'\n'
doc={'scope':'Exact original Rust RequestTransactionsFlow serving loop + Mempool get_transaction + TransactionQuery and typed ready/orphan fixtures. Reuses actual canonical prior archived transaction observations (protobuf reconstructed); no live peer or current status.','upstream':G,'source_sha256':pins,'prior_tx_source_sha256':sha((T/'txrelay.blood').read_bytes()),'prior_request_lifecycle_sha256':sha((L/'lifecycle.blood').read_bytes()),'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'rust_oracle_sha256':sha(rs.encode()),'reference_events':result,'vectors':{k:{'sha256':sha(x),'bytes':len(x)}for k,x in v.items()}}
if a.verify:
 assert (D/'vectors.blood').read_text()==out and json.loads((D/'VECTORS.json').read_text())==doc
else:
 (D/'vectors.blood').write_text(out);(D/'VECTORS.json').write_text(json.dumps(doc,indent=2)+'\n')
print(len(result),'exact compiled Rust service/query events;',len(v),'prior canonical vectors')

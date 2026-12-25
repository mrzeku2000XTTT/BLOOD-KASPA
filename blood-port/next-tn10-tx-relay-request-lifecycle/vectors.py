"""Compile exact pinned request-scope retry/drop under deterministic clock."""
import argparse,ast,hashlib,json,pathlib,re,shutil,subprocess,tempfile
D=pathlib.Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--upstream',type=pathlib.Path,required=True);p.add_argument('--rustc',type=pathlib.Path,required=True);p.add_argument('--verify',action='store_true');a=p.parse_args()
T=D.parent/'next-tn10-tx-relay-progression';assert sha((T/'txrelay.blood').read_bytes())=='1bb6d744bfcec3b456e5c237bec6d978d3165d72c3faf57ebc0e754302ada7b5';assert sha((T/'VECTORS.json').read_bytes())=='4ed976cea234270c146c344f0e2eab72382b313028e16a731fa4332b6184dce3'
m=json.loads((T/'VECTORS.json').read_text());v={}
wanted=['cap_pin','cap_locator','cap_done','cap_block','cap_body','a','b','c','m','tx_a','tx_b','nf_a','nf_b','req_a','req_main','inv_main','full_a','full_b','canonical_a','canonical_b','req_empty']
for l in (T/'vectors.blood').read_text().splitlines():
 z=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',l)
 if z and z.group(1) in wanted:
  b=bytes(ast.literal_eval(z.group(2)));assert sha(b)==m['vectors'][z.group(1)]['sha256'];v[z.group(1)]=b
assert set(v)==set(wanted)
G='2607c4629fe3eddad4e957247c6955358fc96e04';pins={}
def source(n):
 raw=subprocess.check_output(['git','-C',str(a.upstream),'show',G+':'+n]);pins[n]=sha(raw);return raw
ctx=source('protocol/flows/src/flow_context.rs').decode();flow=source('protocol/flows/src/v10/txrelay/flow.rs').decode();source('protocol/flows/src/flowcontext/transactions.rs')
def item(s,needle):
 lo=s.index(needle);start=s.index('{',lo);i=start+1;depth=1
 while depth:
  depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[lo:i]
metadata=item(ctx,'pub struct RequestScopeMetadata')
scope=item(ctx,'pub struct RequestScope<T:')
impl=item(ctx,'impl<T: PartialEq + Eq + std::hash::Hash> RequestScope<T>')
drop=item(ctx,'impl<T: PartialEq + Eq + std::hash::Hash> Drop for RequestScope<T>')
add=item(ctx,'fn try_adding_request_impl(')
limit=re.search(r'const REQUEST_SCOPE_WAIT_TIME: Duration = Duration::from_secs\(1\);',ctx).group(0)
recv=item(flow,'for request in requests')
assert 'request.req' in recv and 'report_obtained' not in recv and 'Response::Transaction(transaction)' in recv
rs='''use std::{collections::{HashMap,hash_map::Entry},sync::{Arc,MutexGuard,atomic::{AtomicU64,Ordering}},time::Duration,ops::Add};
type Hash=[u8;32];
struct Mutex<T>(std::sync::Mutex<T>);impl<T> Mutex<T>{fn new(v:T)->Self{Self(std::sync::Mutex::new(v))} fn lock(&self)->MutexGuard<'_,T>{self.0.lock().unwrap()}}
static CLOCK:AtomicU64=AtomicU64::new(0);
#[derive(Copy,Clone,Eq,PartialEq,Ord,PartialOrd)] struct Instant(u64);impl Instant{fn now()->Self{Self(CLOCK.load(Ordering::SeqCst))}}
impl Add<Duration> for Instant{type Output=Self;fn add(self,d:Duration)->Self{Self(self.0+d.as_millis() as u64)}}
fn at(t:u64){CLOCK.store(t,Ordering::SeqCst);}
'''+limit+metadata+scope+impl+drop+'''
struct FlowContext;impl FlowContext{'''+add+'''}
fn main(){
'''
def lit(b):return '['+','.join(map(str,b))+']'
rs+=f'let a:Hash={lit(v["a"])};let b:Hash={lit(v["b"])};\n'
rs+='''let map=Arc::new(Mutex::new(HashMap::new()));
at(0);let x=FlowContext::try_adding_request_impl(a,&map).unwrap();println!("fresh {}",map.lock().len());
at(1000);println!("boundary {}",FlowContext::try_adding_request_impl(a,&map).is_none());
at(1001);let y=FlowContext::try_adding_request_impl(a,&map).unwrap();println!("retry {}",map.lock().len());
drop(x);println!("old_drop {}",map.lock().len());
at(1002);let z=FlowContext::try_adding_request_impl(a,&map).unwrap();println!("third {}",map.lock().len());
y.report_obtained();println!("old_reported {}",map.lock().get(&a).unwrap().obtained);
at(3000);println!("obtained_refuse {}",FlowContext::try_adding_request_impl(a,&map).is_none());
drop(y);println!("second_drop {}",map.lock().len());drop(z);
at(4000);let x=FlowContext::try_adding_request_impl(a,&map).unwrap();
let y=FlowContext::try_adding_request_impl(b,&map).unwrap();println!("multi {}",map.lock().len());
drop(x);println!("one_response {}",map.lock().len());drop(y);println!("remaining_drop {}",map.lock().len());
}
'''
protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
with tempfile.TemporaryDirectory(prefix='tx-scope-oracle-') as td:
 t=pathlib.Path(td);(t/'oracle.rs').write_text(rs)
 subprocess.run([str(a.rustc),'--edition=2021',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
 result=subprocess.check_output([str(t/'oracle')],text=True).splitlines()
 assert result==['fresh 1','boundary true','retry 1','old_drop 0','third 1','old_reported true','obtained_refuse true','second_drop 0','multi 2','one_response 1','remaining_drop 0'],result
 for k in ['p2p.proto','messages.proto']:(t/k).write_bytes(source('protocol/p2p/proto/'+k))
 def q(x):return '"'+''.join(f'\\{b:03o}'for b in x)+'"'
 def env(kind,keys):
  txt=' '.join(f'ids {{ bytes:{q(v[k])} }}'for k in keys)
  return subprocess.check_output([protoc,'-I'+str(t),'--encode=protowire.KaspadMessage','messages.proto'],input=f'{kind} {{ {txt} }}'.encode())
 for n,keys in [('inv_a','a'),('inv_b','b'),('inv_ab','ab'),('inv_a_duplicate','aa')]:v[n]=env('invTransactions',keys)
 for n,keys in [('req_b','b'),('req_ab','ab')]:v[n]=env('requestTransactions',keys)
 assert env('requestTransactions','a')==v['req_a']
out='namespace kaspa.txrequestlife\n'+'\n'.join(f'priv fn v_{k}()->Vec<u8>{{{list(x)}}}'for k,x in v.items())+'\n'
doc={'scope':'Exact pinned Rust RequestScope methods compiled with deterministic local clock and mutex wrapper; canonical archived IDs from prior exact transaction relay fixtures, original protobuf reconstruction. Reference stale Drop removes newer map entry; local diagnostic registry ownership token intentionally stronger, not live behavior.','upstream':G,'source_sha256':pins,'previous_tx_vectors_sha256':sha((T/'VECTORS.json').read_bytes()),'rust_oracle_sha256':sha(rs.encode()),'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'reference_events':result,'vectors':{k:{'sha256':sha(x),'bytes':len(x)}for k,x in v.items()}}
if a.verify:
 assert (D/'vectors.blood').read_text()==out and json.loads((D/'VECTORS.json').read_text())==doc
else:
 (D/'vectors.blood').write_text(out);(D/'VECTORS.json').write_text(json.dumps(doc,indent=2)+'\n')
print(len(result),'exact compiled deterministic Rust scope events;',len(v),'vectors')

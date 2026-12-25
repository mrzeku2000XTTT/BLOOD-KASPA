#!/usr/bin/env python3
"""Exact version-aware relay receiver and opaque request-lifecycle parity."""
import argparse,hashlib,json,os,re,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--lifecycle-stage',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
D=Path(__file__).resolve().parent;B=D.parent;H=lambda b:hashlib.sha256(b).hexdigest();arr=lambda b:'['+','.join(map(str,b))+']';hx=bytes.fromhex
def pin(p,h):b=p.read_bytes();assert H(b)==h,(p,H(b));return b
def src(rel,h):
 b=pin(a.upstream/rel,h);assert subprocess.check_output(['git','-C',str(a.upstream),'show','2607c4629fe3eddad4e957247c6955358fc96e04:'+rel])==b;return b.decode()
def block(s,start):
 i=s.index(start);j=s.index('{',i)+1;d=1
 while d:d+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
# Reuse only source construction (not old results) of the independently
# pinned Rust canonical hashing + actual protobuf conversion harness.
wireprev=B/'next-tn10-v1-covenant-wire-context'
s=pin(wireprev/'verify.py','2194c4d1a8ab0d735c2ef886cdf2a485eeb4cb27243e3eca31524a75160456a3').decode()
z={'__file__':str(wireprev/'verify.py'),'__name__':'reference_wire_harness'}
argv=sys.argv
try:
 sys.argv=[argv[0],'--upstream',str(a.upstream)]+(['--native']if a.native else [])
 exec(compile(s[:s.index('# Independently pinned header serializer')],str(wireprev/'verify.py'),'exec'),z)
finally:sys.argv=argv
rust=z['rust'];i=rust.index('fn main(){');head=rust[:i];main=rust[i:]
flow=src('protocol/flows/src/v10/txrelay/flow.rs','60a586d1d8ea964b61c0a04b98f70b71a02ab74fd2a9cfbd939232895224d3ce')
msgconv=src('protocol/p2p/src/convert/messages.rs','30415f7c2d6fec2a4b50e0edeb9169cd20df80507ed8bae4deaf43467439dec5')
messages=src('protocol/p2p/proto/messages.proto','d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3')
for field in ['TransactionMessage transaction = 3;','RequestTransactionsMessage requestTransactions = 12;','InvTransactionsMessage invTransactions = 15;','TransactionNotFoundMessage transactionNotFound = 21;']:assert field in messages
# Actual upstream transaction-id helper and exact receive-loop body above
# the mempool insertion. This harness is deterministic/offline and performs
# no real requests, no mempool hook, no broadcast.
head=head.replace('#[derive(Clone,Default)]pub struct BlockBodyMessage','#[derive(Clone,Default)]pub struct TransactionNotFoundMessage{pub id:Option<TransactionId>}\n #[derive(Clone,Default)]pub struct BlockBodyMessage',1)
head+='\n'+block(msgconv,'impl TryFrom<protowire::TransactionNotFoundMessage> for TransactionId')+'\n'
head+='\n'+block(flow,'enum Response')+'\n'+block(flow,'impl Response')+'\n'
recv=block(flow,'for request in requests')
head+='''
use std::{collections::VecDeque,future::Future,task::{Waker,Context,Poll}};
impl std::fmt::Display for Hash{fn fmt(&self,f:&mut std::fmt::Formatter<'_>)->std::fmt::Result{write!(f,"{}",hex(&self.0))}}
struct RequestScope{req:TransactionId}
#[derive(Debug)]enum ProtocolError{OtherOwned(String),ConnectionClosed}
struct Receiver{responses:VecDeque<Response>}
impl Receiver{
 async fn read_response(&mut self)->Result<Response,ProtocolError>{self.responses.pop_front().ok_or(ProtocolError::ConnectionClosed)}
 async fn run(&mut self,requests:Vec<RequestScope>)->Result<Vec<Transaction>,ProtocolError>{
 let mut transactions:Vec<Transaction>=Vec::with_capacity(requests.len());
'''+recv+'''
 Ok(transactions)
 }}
fn run<F:Future>(f:F)->F::Output{let mut p=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match p.as_mut().poll(&mut c){Poll::Ready(v)=>v,Poll::Pending=>panic!("pure")}}
fn nf(id:Hash)->Response{Response::NotFound(TransactionId::try_from(protowire::TransactionNotFoundMessage{id:Some(id.into())}).unwrap())}
fn summarize(r:Result<Vec<Transaction>,ProtocolError>)->String{match r{Ok(v)=>format!("OK:{}",v.iter().map(|t|format!("{}:{}",hex(&t.id().0),hex(&hash(t).0))).collect::<Vec<_>>().join(",")),Err(_)=>"ERR".into()}}
'''
cases=z['cases'];pr=z['pr'];ttext=z['text'];quote=z['quote'];wire=z['wire']
# Add actual source-derived v1, legacy-ignored, and genuine captured v0
# conversion identities to the exact receive ordering reference.
head+='fn get(i:usize)->Transaction{match i{'+''.join(f'{j}=>Transaction::try_from({pr(cases[j][1])}).unwrap(),'for j in [0,1,2,3,4,17])+'_=>panic!()}}\n'
miss=hashlib.sha256(b'BLOOD-TN10-v1-relay-diagnostic-notfound-only').digest()
main=main.rstrip();assert main.endswith('}')
main=main[:-1]+f'''
let a=get(0).id();let b=get(1).id();let legacy=get(4).id();let old=get(17).id();let miss=Hash({arr(miss)});
let req=|v:Vec<Hash>| v.into_iter().map(|req|RequestScope{{req}}).collect::<Vec<_>>();
let mut r=Receiver{{responses:VecDeque::from(vec![Response::Transaction(get(0)),nf(miss),Response::Transaction(get(4)),Response::Transaction(get(17)),Response::Transaction(get(1))])}};
println!("R 0 {{}}",summarize(run(r.run(req(vec![a,miss,legacy,old,b])))));
let mut r=Receiver{{responses:VecDeque::from(vec![Response::Transaction(get(2))])}};
println!("R 1 {{}}",summarize(run(r.run(req(vec![a])))));
let mut r=Receiver{{responses:VecDeque::from(vec![nf(miss),Response::Transaction(get(0))])}};
println!("R 2 {{}}",summarize(run(r.run(req(vec![a,miss])))));
let mut r=Receiver{{responses:VecDeque::from(vec![Response::Transaction(get(0))])}};
println!("R 3 {{}}",summarize(run(r.run(req(vec![a,miss])))));
let mut r=Receiver{{responses:VecDeque::from(vec![nf(a)])}};
println!("R 4 {{}}",summarize(run(r.run(req(vec![a])))));
let mut r=Receiver{{responses:VecDeque::from(vec![Response::Transaction(get(1))])}};
println!("R 5 {{}}",summarize(run(r.run(req(vec![a])))));
println!("R 6 {{}}",TransactionId::try_from(protowire::TransactionNotFoundMessage{{id:None}}).is_err());
}}
'''
schema=a.upstream/'protocol/p2p/proto';protoc=os.environ.get('PROTOC','protoc')
def env(kind,text='',req=0,resp=0):
 s=f'{kind}{{{text}}}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')
 b=subprocess.check_output([protoc,f'-I{schema}','--encode=protowire.KaspadMessage','messages.proto'],input=s.encode('ascii'))
 d=subprocess.check_output([protoc,f'-I{schema}','--decode=protowire.KaspadMessage','messages.proto'],input=b)
 assert subprocess.check_output([protoc,f'-I{schema}','--encode=protowire.KaspadMessage','messages.proto'],input=d)==b
 return b
stage=a.lifecycle_stage
manifest=pin(stage/'REQUEST-LIFE-STAGE.json','be83c753f3b039a164adb9036cb1b97896b56c88300d5085a852a75e9495cd5e')
members=pin(stage/'workspace.blood','adc86b63bdb670595ae5dd1a76febd051d39c739e06ef4792db380cb89c3a2a4').decode()
files=json.loads(manifest)
for f,h in files.items():pin(stage/f,h)
overlay=runpy.run_path(str(D/'overlay.py'),run_name='relay_overlay')
cap,life,bridge=overlay['make'](pin(stage/'txrelay/txrelay.blood','1bb6d744bfcec3b456e5c237bec6d978d3165d72c3faf57ebc0e754302ada7b5'),pin(stage/'lifecycle/lifecycle.blood','6a31788ae92372d89c79f7d4322289c099c2cd6f52a88936610fe6bb6e3a7c02'),pin(wireprev/'bridge.blood','bcf60b5bbb79b9a9fd34175cd532a7e9ff0403ee662e82720873e7cdaa94ffee'))
assert H(cap.encode())=='24f02d47657eba2d11a1af2685acb071db445240f424b747efb81acff828644e'
assert H(life.encode())=='c9c6678196e90b73fcada751be3fa35228173b991b35a4f2fd03ec33e7e65ee8'
assert H(bridge.encode())=='121395f2fa45de77dd13cdc020dca2f31a15848e9e3cb452ce2f158f8da3f209'
regress,vec=overlay['regress'](pin(stage/'lifecycle/tests.blood','7caaaa3062166d0bf8e6c474620b31d0f66f267ba8684a06a1e1014e8b78eedb'),pin(stage/'lifecycle/vectors.blood','b4fac91c4dd0177b70f9e95ff7440b6a653ce0fe5393df4b403ab6bba853fbfa'))
wsrc=runpy.run_path(str(wireprev/'overlay.py'))['apply'](pin(B/'peer-block-body-transport/body/wire.blood','0a56827073f80b5202e08a9b1717df4c1fb4f9d277d3071c23ae6c57004b7ed5'))
assert H(wsrc.encode())=='75180309a9a8e5cf0a81ae6dfc6dd4254ce6a1d46c472e74de41ec5e1bcbd40b'
codec=pin(B/'next-tn10-user-lane-admission-review/codec.blood','c3b321453b5d995fc51233b6417b27ccbf6dcf2654d8158aa1b354c3da5d9f7c')
with tempfile.TemporaryDirectory(prefix='tn10-v1-relay-parity-')as td:
 w=Path(td);(w/'crypt.py').write_text(z['z']['primitive']+'\nimport hashlib,sys\nb=sys.stdin.buffer.read();kind,domain=sys.argv[1:];k=domain.encode();sys.stdout.buffer.write(hashlib.blake2b(b,key=k,digest_size=32).digest() if kind=="b2" else keyed(b,k))\n')
 (w/'oracle.rs').write_text(head+main);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024','-Awarnings',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 output=subprocess.check_output([str(w/'oracle')],cwd=w,text=True).splitlines();txs={};orders=[]
 for l in output:
  p=l.split()
  if p[0]=='T' and p[2]=='OK':txs[int(p[1])]=[hx(x)for x in p[3:]]
  if p[0]=='R':assert int(p[1])==len(orders);orders.append(p[2])
 assert orders[2:] == ['ERR','ERR','OK:','ERR','true'],orders
 assert orders[0]=='OK:'+','.join(txs[i][2].hex()+':'+txs[i][3].hex()for i in [0,4,17,1])
 assert orders[1]=='OK:'+txs[2][2].hex()+':'+txs[2][3].hex() and txs[0][2]==txs[2][2] and txs[0][3]!=txs[2][3]
 ids={i:v[2]for i,v in txs.items()}
 aid,bid,lid,oid=[ids[i]for i in [0,1,4,17]];assert len({aid,bid,lid,oid,miss})==5
 assert txs[3][1:]==txs[4][1:] # actual stable ignored-v0 normalization
 def ids_text(xs):return ' '.join('ids{bytes:'+quote(x)+'}'for x in xs)
 def nf(x):return env('transactionNotFound','id{bytes:'+quote(x)+'}')
 def packet(i):return env('transaction',ttext(cases[i][1]))
 v={'a_id':aid,'b_id':bid,'old_id':oid,'legacy_id':lid,'missing_id':miss,
    'inv_mixed':env('invTransactions',ids_text([aid,miss,lid,oid,bid])),
    'req_mixed':env('requestTransactions',ids_text([aid,miss,lid,oid,bid])),
    'inv_a':env('invTransactions',ids_text([aid])),
    'req_a':env('requestTransactions',ids_text([aid])),
    'inv_pair':env('invTransactions',ids_text([aid,miss])),
    'req_pair':env('requestTransactions',ids_text([aid,miss])),
    'tx_a':packet(0),'tx_b':packet(1),'tx_changed':packet(2),'tx_legacy':packet(4),'tx_old':packet(17),
    'nf_missing':nf(miss),'nf_a':nf(aid),'nf_empty':env('transactionNotFound'),
    'malformed':packet(8),'wrongroute':env('transaction',ttext(cases[0][1]),resp=8)}
 # Test late field ordering on exact nested transaction hash preimage. This
 # is wire data reordering, not a forged order receipt. Preserve raw bytes.
 assert wire[0][:2]==b'\x08\x01'
 def vi(n):
  b=bytearray()
  while n>=128:b.append((n&127)|128);n>>=7
  b.append(n);return bytes(b)
 late=wire[0][2:]+wire[0][:2];v['tx_late']=bytes([26])+vi(len(late))+late
 for name,i in [('a',0),('b',1),('old',17),('legacy',4),('changed',2)]:
  v[name+'_canonical']=txs[i][1];v[name+'_full']=txs[i][3]
 lines=['namespace kaspa.tn10_v1_txrequestlife']
 lines+=['priv fn q_'+k+'()->Vec<u8>{'+arr(b)+'}'for k,b in v.items()]
 lines+=['''
test "v1 mixed relay follows exact reference order with NotFound and original captured transaction"{
 let .Some(a)=auth() else{assert false;return};let .Some(r)=init(a) else{assert false;return};let s=test_scope(1)
 let .Ok(j)=claim(mut r,a,s,q_inv_mixed(),policy(),filters(),q_req_mixed(),10,11,12) else{assert false;return}
 assert job_ids(j)==[q_a_id(),q_missing_id(),q_legacy_id(),q_old_id(),q_b_id()]
 assert receive(mut r,mut j,a,s,q_tx_a(),13) is .Ok(())
 assert registry_rows(r).len()==4&&registry_rows(r)[0].id==q_missing_id()
 assert receive(mut r,mut j,a,s,q_nf_missing(),14) is .Ok(())
 assert receive(mut r,mut j,a,s,q_tx_legacy(),15) is .Ok(())
 assert receive(mut r,mut j,a,s,q_tx_old(),16) is .Ok(())
 assert receive(mut r,mut j,a,s,q_tx_b(),17) is .Ok(())
 let .Ok(done)=finish(mut r,mut j,a,s,18) else{assert false;return}
 let sm=completed_summary(done);let review=completed_review(done)
 assert sm.transaction_releases==4&&sm.notfound_releases==1&&sm.released==5&&sm.active_ids==0&&sm.active_jobs==0&&noauth(sm)
 let rs=kaspa.tn10_v1_txrelaycapture.reviewed_responses(review);let rec=kaspa.tn10_v1_txrelaycapture.reviewed_records(review)
 assert rs.len()==5&&rs[1].id==q_missing_id()&&rs[1].kind==.NotFound&&rs[1].transaction.is_none()
 assert rec.len()==7&&rec[0].bytes==q_inv_mixed()&&rec[1].bytes==q_req_mixed()&&!rec[1].incoming&&rec[2].bytes==q_tx_a()&&rec[3].bytes==q_nf_missing()&&rec[4].bytes==q_tx_legacy()&&rec[5].bytes==q_tx_old()&&rec[6].bytes==q_tx_b()
 let .Some(wa)=rs[0].transaction else{assert false;return};let ta=kaspa.tn10_covenant_wire.report(wa)
 let .Some(wb)=rs[4].transaction else{assert false;return};let tb=kaspa.tn10_covenant_wire.report(wb)
 let .Some(wl)=rs[2].transaction else{assert false;return};let tl=kaspa.tn10_covenant_wire.report(wl)
 let .Some(wo)=rs[3].transaction else{assert false;return};let to=kaspa.tn10_covenant_wire.report(wo)
 assert ta.id==q_a_id()&&ta.canonical==q_a_canonical()&&ta.full_hash==q_a_full()&&ta.transaction.version==1&&ta.transaction.outputs[0].covenant.is_some()
 assert tb.id==q_b_id()&&tb.full_hash==q_b_full()&&tb.canonical==q_b_canonical()
 assert tl.id==q_legacy_id()&&tl.canonical==q_legacy_canonical()&&tl.full_hash==q_legacy_full()&&tl.transaction.version==0&&tl.ignored_v0_covenants==1&&tl.transaction.outputs[0].covenant.is_none()
 assert to.id==q_old_id()&&to.canonical==q_old_canonical()&&to.full_hash==q_old_full()&&to.transaction.version==0
 assert !ta.live_admission&&!tb.live_admission&&!tl.live_admission&&!to.live_admission
 let sum=kaspa.tn10_v1_txrelaycapture.summary(review)
 assert sum.transcript_structurally_complete&&!sum.local_tx_status_authenticated&&!sum.mempool_admission_allowed&&!sum.broadcast_allowed&&!sum.requests_allowed&&!sum.synced
}
test "v1 same ID differing budget is matched exactly by reference request ID but distinct full hash retained"{
 let .Some(a)=auth() else{assert false;return};let .Some(r)=init(a) else{assert false;return};let s=test_scope(1)
 let .Ok(j)=claim(mut r,a,s,q_inv_a(),policy(),filters(),q_req_a(),10,11,12) else{assert false;return}
 assert receive(mut r,mut j,a,s,q_tx_changed(),13) is .Ok(())
 let .Ok(done)=finish(mut r,mut j,a,s,14) else{assert false;return}
 let rs=kaspa.tn10_v1_txrelaycapture.reviewed_responses(completed_review(done))
 let .Some(w)=rs[0].transaction else{assert false;return};let t=kaspa.tn10_covenant_wire.report(w)
 assert t.id==q_a_id()&&t.full_hash==q_changed_full()&&t.full_hash!=q_a_full()&&t.canonical==q_changed_canonical()&&t.transaction.inputs[1].commit==.Budget(4)&&!t.live_admission&&noauth(completed_summary(done))
}
test "accepted late version keeps exact raw envelope and v1 cov binding"{
 let .Some(a)=auth() else{assert false;return};let .Some(r)=init(a) else{assert false;return};let s=test_scope(1)
 let .Ok(j)=claim(mut r,a,s,q_inv_a(),policy(),filters(),q_req_a(),10,11,12) else{assert false;return}
 assert receive(mut r,mut j,a,s,q_tx_late(),13) is .Ok(())
 let .Ok(o)=finish(mut r,mut j,a,s,14) else{assert false;return}
 let review=completed_review(o);let rs=kaspa.tn10_v1_txrelaycapture.reviewed_responses(review)
 let .Some(w)=rs[0].transaction else{assert false;return};let t=kaspa.tn10_covenant_wire.report(w)
 assert t.id==q_a_id()&&t.canonical==q_a_canonical()&&t.full_hash==q_a_full()&&t.ignored_v0_covenants==0&&t.transaction.outputs[0].covenant.is_some()
 assert kaspa.tn10_v1_txrelaycapture.reviewed_records(review)[2].bytes==q_tx_late()&&noauth(completed_summary(o))
}
test "reference wrong-order NotFound poisons and releases all owned leases"{
 let .Some(a)=auth() else{assert false;return};let .Some(r)=init(a) else{assert false;return};let s=test_scope(1)
 let .Ok(j)=claim(mut r,a,s,q_inv_pair(),policy(),filters(),q_req_pair(),10,11,12) else{assert false;return}
 assert receive(mut r,mut j,a,s,q_nf_missing(),13) is .Err(.Capture(.Identity))
 assert job_phase(j)==.Failed&&registry_rows(r).len()==0&&registry_job_count(r)==0&&job_summary(r,j).released==2&&noauth(job_summary(r,j))
}
test "reference wrong v1 transaction ID fails and does not bind alternate full hash"{
 let .Some(a)=auth() else{assert false;return};let .Some(r)=init(a) else{assert false;return};let s=test_scope(1)
 let .Ok(j)=claim(mut r,a,s,q_inv_a(),policy(),filters(),q_req_a(),10,11,12) else{assert false;return}
 assert receive(mut r,mut j,a,s,q_tx_b(),13) is .Err(.Capture(.Identity))
 assert job_phase(j)==.Failed&&registry_rows(r).len()==0&&noauth(job_summary(r,j))
}
test "incomplete response cannot seal partial covenant receipt"{
 let .Some(a)=auth() else{assert false;return};let .Some(r)=init(a) else{assert false;return};let s=test_scope(1)
 let .Ok(j)=claim(mut r,a,s,q_inv_pair(),policy(),filters(),q_req_pair(),10,11,12) else{assert false;return}
 assert receive(mut r,mut j,a,s,q_tx_a(),13) is .Ok(())
 assert finish(mut r,mut j,a,s,14) is .Err(.Order)
 assert job_phase(j)==.Failed&&registry_rows(r).len()==0&&noauth(job_summary(r,j))
}
test "ordered NotFound for covenant ID is only a report and no transaction"{
 let .Some(a)=auth() else{assert false;return};let .Some(r)=init(a) else{assert false;return};let s=test_scope(1)
 let .Ok(j)=claim(mut r,a,s,q_inv_a(),policy(),filters(),q_req_a(),10,11,12) else{assert false;return}
 assert receive(mut r,mut j,a,s,q_nf_a(),13) is .Ok(())
 let .Ok(o)=finish(mut r,mut j,a,s,14) else{assert false;return}
 let rs=kaspa.tn10_v1_txrelaycapture.reviewed_responses(completed_review(o))
 assert rs.len()==1&&rs[0].id==q_a_id()&&rs[0].kind==.NotFound&&rs[0].transaction.is_none()&&noauth(completed_summary(o))
}
test "missing covenant id in v1 rejects before identity or lifecycle release success"{
 let .Some(a)=auth() else{assert false;return};let .Some(r)=init(a) else{assert false;return};let s=test_scope(1)
 let .Ok(j)=claim(mut r,a,s,q_inv_a(),policy(),filters(),q_req_a(),10,11,12) else{assert false;return}
 assert receive(mut r,mut j,a,s,q_malformed(),13) is .Err(.Capture(.Malformed))
 assert job_phase(j)==.Failed&&registry_rows(r).len()==0&&job_summary(r,j).transaction_releases==0&&noauth(job_summary(r,j))
}
test "NotFound missing required nested ID and wrong response route fail closed"{
 let .Some(a)=auth() else{assert false;return};let .Some(r)=init(a) else{assert false;return};let s=test_scope(1)
 let .Ok(j)=claim(mut r,a,s,q_inv_a(),policy(),filters(),q_req_a(),10,11,12) else{assert false;return}
 assert receive(mut r,mut j,a,s,q_nf_empty(),13) is .Err(.Capture(.Malformed))
 let .Ok(j2)=claim(mut r,a,s,q_inv_a(),policy(),filters(),q_req_a(),14,15,16) else{assert false;return}
 assert receive(mut r,mut j2,a,s,q_wrongroute(),17) is .Err(.Capture(.Route))
 assert registry_rows(r).len()==0&&registry_job_count(r)==0&&noauth(job_summary(r,j2))
}
''']
 # Recreate the verified source-only acquisition stage, preserving earlier
 # package sources unchanged and not copying cached binaries or runtime.
 # The oracle script and its binaries are separate from the stage tree.
 ws=w/'ws';ws.mkdir()
 for f in files:
  x=ws/f;x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(stage/f,x)
 names=['v1codec','v1wire','v1relay']
 for n in names:(ws/n).mkdir()
 (ws/'v1codec'/'codec.blood').write_bytes(codec);shutil.copyfile(D/'codec.package.blood.source',ws/'v1codec'/'package.blood')
 (ws/'v1wire'/'wire.blood').write_text(wsrc);(ws/'v1wire'/'bridge.blood').write_text(bridge);shutil.copyfile(D/'wire.package.blood.source',ws/'v1wire'/'package.blood')
 (ws/'v1relay'/'capture.blood').write_text(cap);(ws/'v1relay'/'lifecycle.blood').write_text(life)
 (ws/'v1relay'/'regression_tests.blood').write_text(regress);(ws/'v1relay'/'regression_vectors.blood').write_text(vec)
 (ws/'v1relay'/'tests.blood').write_text('\n'.join(lines)+'\n');shutil.copyfile(D/'package.blood',ws/'v1relay'/'package.blood')
 assert members.count('"lifecycle"],')==1;(ws/'workspace.blood').write_text(members.replace('"lifecycle"],','"lifecycle","v1codec","v1wire","v1relay"],'))
 print(f'{len(orders)} actual compiled Rust response-order/NotFound conversion outcomes; exact canonical IDs/full hashes from actual Rust protobuf conversions; {len(v)} independent protobuf and canonical fixtures; preserved {regress.count("test ")} acquisition lifecycle regression cases; no public requests or admission',flush=True)
 envp={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for engine in ['vm']+(['native']if a.native else []):
  for cmd in [['blood','check','v1relay'],['blood','test','v1relay','--engine',engine,'--timeout','180']+(['--release']if engine=='native'else []),['blood','lint','v1relay']]:subprocess.run(cmd,cwd=ws,env=envp,check=True)

 # Negative source check after the successful suites: neither new private
 # wire witness nor prior opaque lifecycle/relay objects may be forged.
 shutil.copyfile(D/'forge-denial.blood.txt',ws/'v1relay'/'forge-denial.blood')
 denial=subprocess.run(['blood','check','v1relay'],cwd=ws,env=envp,text=True,capture_output=True)
 d=denial.stdout+denial.stderr
 assert denial.returncode!=0 and d.count('privacy_violation')==4 and all(('forge_'+name)in d for name in ('registry','job','review','wire_witness')),d
 print('4 exact external private-constructor refusals (registry, job, review, wire witness)',flush=True)

#!/usr/bin/env python3
"""Original public Custom450 point602 own spend, pinned context methods, no new signatures."""
import argparse,gzip,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
here=Path(__file__).resolve().parent;bp=here.parent
def check(path,want):b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==want,path;return b
le=lambda x,w=8:int(x).to_bytes(w,'little')
hx=bytes.fromhex
def var(b):return le(len(b))+b
def arr(b):return '['+','.join(map(str,b))+']'
archive=a.upstream/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
check(archive,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
with gzip.open(archive,'rt') as f:
 cfg=json.loads(next(f))
 for _ in range(603):block=json.loads(next(f))
assert cfg['skip_proof_of_work'] and cfg['storage_mass_parameter']==10000 and cfg['blockrate']['coinbase_maturity']==200 and cfg['blockrate']['ghostdag_k']==20
h=block['header'];header=le(h['version'],2)+le(len(h['parentsByLevel']))
for level in h['parentsByLevel']:header+=le(len(level))+b''.join(hx(x) for x in level)
header+=b''.join(hx(h[k]) for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+var(hx(h['blueWork']).lstrip(b'\0'))+hx(h['pruningPoint'])
check(bp/'cli-replay/replay_go_bodies.py','4aa516070cebf0e8695c71dc25ab6d3b0a3e6ebe723cea04af3922b738d660c3')
oracle=runpy.run_path(str(bp/'cli-replay/replay_go_bodies.py'),run_name='original_body_encoder')
body=[oracle['tx'](t) for t in block['transactions']];assert len(body)==2
hashd=oracle['hashd'];assert hashd(header,b'BlockHash').hex()==h['hash']=='7ddaaf364afb5815425ecf163fd60d25bc6f78570e386b66110c725607d5808c'
assert oracle['merkle']([hashd(x,b'TransactionHash') for x in body]).hex()==h['hashMerkleRoot']
t=block['transactions'][1];i=t['inputs'][0];target=hx(i['previousOutpoint']['transactionId']);index=i['previousOutpoint']['index']
assert t['version']==0 and len(t['inputs'])==1 and t['lockTime']==0 and i['sequence']==0 and i['sigOpCount']==1
prior=bp/'archive-pruning-wire-utxo-state'
f=check(prior/'utxo-fixture.blood.source','0de1b92c9638255c8d14f6991268b85b09b3af6c15bef65284a7ecac83c18df0').decode()
frames=[hx(re.search(fr'fn {n}_frame\(\).*?unhex\(b"([a-f0-9]+)"\)',f)[1]) for n in ('data','done')]
def vint(b,p):
 x=0
 for j in range(10):
  v=b[p];p+=1;x|=(v&127)<<(7*j)
  if v<128:return x,p
 raise ValueError
def fields(b):
 p=0
 while p<len(b):
  k,p=vint(b,p)
  if k%8==2:
   n,p=vint(b,p);assert p+n<=len(b);yield k//8,b[p:p+n];p+=n
  elif k%8==0:v,p=vint(b,p);yield k//8,v
  else:raise ValueError
entries=[]
for _,raw in fields(dict(fields(frames[0]))[25]):
 r=dict(fields(raw));out=dict(fields(r[1]))
 if dict(fields(out[1]))[1]==target and out.get(2,0)==index:entries.append(dict(fields(r[2])))
assert len(entries)==1
e=entries[0];script=dict(fields(e[2]));spk=script[1];version=script.get(2,0);val=e.get(1,0);edaa=e.get(3,0);cb=e.get(4,0);outs=[o['value'] for o in t['outputs']]
assert val==21484374 and sum(outs)==21484373 and edaa==597 and h['daaScore']==601 and cb==0 and version==0 and 5 not in e
# Independent exact ALL digest and public verification, no key material.
dh=lambda b:hashd(b,b'TransactionSigningHash')
op=target+le(index,4);seq=le(i['sequence']);outpre=b''.join(le(o['value'])+hx(o['scriptPublicKey'])[:2]+var(hx(o['scriptPublicKey'])[2:]) for o in t['outputs'])
witness=hx(i['signatureScript']);assert witness[0]==65 and witness[-1]==1
pre=le(0,2)+dh(op)+dh(seq)+dh(bytes([1]))+op+le(version,2)+var(spk)+le(val)+seq+b'\1'+dh(outpre)+le(0)+bytes(20)+le(0)+bytes(32)+bytes([1])
digest=dh(pre)
check(bp/'signature-verification/generate_vectors.py','4883c5231e5766d7fdb6493cd918e704ad48a5ead76179144345586d3cc1a40d')
v=runpy.run_path(str(bp/'signature-verification/generate_vectors.py'),run_name='independent_public_sig')
assert v['verify']('schnorr',spk[1:-1],digest,witness[1:-1])=='Valid'
txid=hashd(le(0,2)+le(1)+op+le(0)+seq+le(len(t['outputs']))+outpre+le(0)+bytes(20)+le(0)+le(0),b'TransactionID')
full=hashd(body[1],b'TransactionHash')
pl=lambda script:(63+len(script)+99)//100
storage=max(0,sum(10000*pl(hx(o['scriptPublicKey'])[2:])**2//o['value'] for o in t['outputs'])-10000//val)
assert storage==t['storageMass']==0
size=94+52+len(witness)+sum(18+len(hx(o['scriptPublicKey'])[2:]) for o in t['outputs'])
compute=size+sum(10*len(hx(o['scriptPublicKey'])) for o in t['outputs'])+1000
transient=size*4
# Actual unchanged rule methods, typed one-input harness. These cases
# use real archived values and boundary extensions; no signature on variants.
rs=check(a.upstream/'consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs','8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786').decode()
constants=check(a.upstream/'consensus/core/src/constants.rs','e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e').decode()
def method(src,n):
 at=src.index('fn '+n+'(');i=src.index('{',at)+1;depth=1
 while depth:depth+=(src[i]=='{')-(src[i]=='}');i+=1
 return src[at:i]
methods=['check_transaction_coinbase_maturity','check_transaction_input_amounts','check_transaction_output_values','check_sequence_lock']
consts=['SOMPI_PER_KASPA','MAX_SOMPI','SEQUENCE_LOCK_TIME_MASK','SEQUENCE_LOCK_TIME_DISABLED']
rust="""
use std::io::{self,BufRead};
struct Input{previous_outpoint:usize,sequence:u64}
struct Entry{block_daa_score:u64,is_coinbase:bool,amount:u64}
struct Output{value:u64}
trait VerifiableTransaction{fn populated_inputs(&self)->impl Iterator<Item=(&Input,&Entry)>;fn outputs(&self)->&[Output];}
struct One(Input,Entry,Vec<Output>);
impl VerifiableTransaction for One{fn populated_inputs(&self)->impl Iterator<Item=(&Input,&Entry)>{std::iter::once((&self.0,&self.1))}fn outputs(&self)->&[Output]{&self.2}}
#[allow(dead_code)]enum TxRuleError{ImmatureCoinbaseSpend(usize,usize,u64,u64,u64),InputAmountOverflow,InputAmountTooHigh,SpendTooHigh(u64,u64),SequenceLockConditionsAreNotMet}
type TxResult<T>=Result<T,TxRuleError>;
struct TransactionValidator{coinbase_maturity:u64}
CONSTANTS
impl TransactionValidator{METHODS}
fn main(){let v=TransactionValidator{coinbase_maturity:200};
 for l in io::stdin().lock().lines(){
 let b=l.unwrap();let x:Vec<u64>=b.split_whitespace().map(|s|s.parse().unwrap()).collect();
 let tx=One(Input{previous_outpoint:0,sequence:x[2]},Entry{is_coinbase:x[0]==1,block_daa_score:x[1],amount:x[4]},x[5..].iter().map(|v|Output{value:*v}).collect());
 let m=v.check_transaction_coinbase_maturity(&tx,x[3]).is_ok();let r=TransactionValidator::check_sequence_lock(&tx,x[3]).is_ok();
 let amount=v.check_transaction_input_amounts(&tx).and_then(|s|TransactionValidator::check_transaction_output_values(&tx,s));
 println!("{m} {r} {}",amount.map_or("error".to_string(),|n|n.to_string()));
 }}
""".replace('METHODS','\n'.join(method(rs,n) for n in methods)).replace('CONSTANTS','\n'.join(re.search(fr'pub const {n}: [^;]+;',constants)[0] for n in consts))
# Keep output amount isolation assumptions. Scope excludes zero input.
cases=[(cb,edaa,i['sequence'],h['daaScore'],val,*outs)]
for coin in (0,1):
 for pov in (597,600,601,602,796,797,798):
  for s in (0,4,5,200,1<<63,(1<<48)|4):
   for ti,vo in [(val,outs),(val,[val+1]),(2900000000000000001,[1])]:
    cases.append((coin,edaa,s,pov,ti,*vo))
def fixture_fn(name,b):return f'fn {name}()->Vec<u8>{{unhex(b"{b.hex()}")}}'
lines=['namespace kaspa.tn10_context_bridge',
 'fn unhex(v:[u8])->Vec<u8>{let o:Vec<u8>=[];for j in 0..v.len()/2{let a=v[2*j];let b=v[2*j+1];let x=if a<=57{a-48}else{a-87};let y=if b<=57{b-48}else{b-87};o.push((x<<4)|y)};move o}',
 fixture_fn('archive_header',header),
 'fn archive_body()->Vec<Vec<u8>>{['+','.join(arr(x) for x in body)+']}',
 'test "archive fixture mismatch and truncated proof refuse independent context" {',
 'assert verify_point602([1],archive_body(),[]) is .Err(.Identity)',
 'assert verify_point602(archive_header(),[],[]) is .Err(.Body)',
 'assert verify_point602(archive_header(),archive_body(),[]) is .Err(.Proof)','}']
# Genuine public current TN10 ordinary body still cannot borrow archive.
current=json.loads(check(bp/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
current_src=json.loads(check(bp/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))['blocks'][0]
nrefs=sum(len(x['inputs']) for x in current_src['transactions'])
lines+=['test "actual TN10 body has unresolved roster; archive cannot validate it" {',
 f'let h:Vec<u8>={arr(hx(current["header_hex"]))}',
 'let b:Vec<Vec<u8>>=['+','.join(arr(hx(x))for x in current['tx_preimages'])+']',
 f'let .Ok(r)=wait_current(h,{arr(hx(current["hash"]))},b) else{{assert false;return}}',
 f'assert r.unresolved_inputs=={nrefs}&&!r.current_history_authenticated&&!r.current_accepted_past_authenticated&&!r.live_admission_allowed',
 'assert verify_point602(h,b,[]) is .Err(.Identity)','}']
with tempfile.TemporaryDirectory(prefix='tn10-context-evidence-') as tmp:
 w=Path(tmp);(w/'oracle.rs').write_text(rust)
 c=os.environ.get('RUSTC','rustc');subprocess.run([c,'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 ro=subprocess.run([str(w/'oracle')],input=''.join(' '.join(map(str,row))+'\n' for row in cases),text=True,capture_output=True,check=True).stdout.splitlines()
 assert len(ro)==len(cases)
 for k,((cb,edaa,sequence,pov,val,*outs),out) in enumerate(zip(cases,ro)):
  if k%20==0:lines.append(f'test "compiled Rust context math group {k}" {{')
  m,r,n=out.split()
  lines.append(f'assert archive_mature({str(bool(cb)).lower()},{edaa},{pov})==.Ok({m})')
  lines.append(f'assert archive_sequence({sequence},{edaa},{pov})==.Ok({r})')
  verdict='.Err(.Amount)' if n=='error' else f'.Ok({n})'
  lines.append(f'assert values({val},{outs})=={verdict}')
  if k%20==19 or k==len(ro)-1:lines.append('}')
 native=lines+[fixture_fn('archive_data',frames[0]),fixture_fn('archive_done',frames[1]),
 'test "original archive point602 real own spend uses exact selected full MuHash context" {',
 'let .Ok(r)=verify_point602(archive_header(),archive_body(),[archive_data(),archive_done()]) else{assert false;return}',
 f'assert r.transaction_id=={arr(txid)} && r.full_hash=={arr(full)} && r.digest=={arr(digest)}',
 f'assert r.previous_id=={arr(target)} && r.previous_index=={index} && r.accepted_daa==597 && r.containing_daa==601',
 f'assert r.input_value==21484374&&r.output_value==21484373&&r.fee==1&&r.storage_mass==0&&r.compute_mass=={compute}&&r.transient_mass=={transient}',
 'assert r.verified_signatures==1&&r.archive_fixture_context_checked&&!r.current_history_authenticated&&!r.current_accepted_past_authenticated&&!r.live_admission_allowed','}']
 # Exact core UTXO observer stage matching previous lightweight verifier.
 wire=check(bp/'peer-pruning-wire-sync/core/wire.blood','59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc').decode()
 obs=wire[:wire.index('@derive(Copy)\npriv struct Var')]+wire[wire.index('priv fn cp('):wire.index('// Exact PruningPointProofChunk protobuf.')]+wire[wire.index('// Snapshot stream of actual protobuf UTXO rows.'):wire.index('// Current KIP21 SMT wire stream.')]
 mods={'key':('storage-codec','key'),'state':('utxo-state','state'),'muhash':('utxo-commitment','commitment'),'chunk':('pruning-utxo-import','chunk'),'outer':('peer-message-stream/stream','envelope'),'record':('peer-message-stream/deps/grpc-record','record'),
 'proof':('next-tn10-utxo-proof-input','proof_input'),'roster':('next-tn10-tx-context-integration','roster'),'header':('core-workspace/header','header hash parse'),'body':('core-workspace/body','parse'),'codec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),
 'txval':('transaction-validation','validation'),'bodyval':('block-body-validation','body_isolation'),'mass':('storage-mass','mass'),'crypto':('script-crypto','hash_ops sighash'),'verify':('signature-verification','verify'),'sigcontext':('script-signature-context','context'),'ctx':('transaction-context-validation','contextual'),'bridge':(here.name,'bridge')}
 for alias,(folder,names) in mods.items():
  dst=w/alias;dst.mkdir()
  for f in names.split():shutil.copyfile(bp/folder/(f+'.blood'),dst/(f+'.blood'))
  if alias=='chunk':mf='Package {name:"kaspa_pruning_utxo_chunk",src:".",caps:[],deps:[Dep{name:"kaspa_utxo_state"}]}\n'
  elif alias=='outer':mf='Package {name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n'
  else:mf=(bp/folder/'package.blood').read_text()
  (dst/'package.blood').write_text(mf)
 (w/'observer').mkdir()
 (w/'observer/wire.blood').write_text(obs)
 (w/'observer/package.blood').write_text('Package {name:"kaspa_peer_pruning_wire_sync",src:".",caps:[],deps:[Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_pruning_utxo_chunk"},Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_utxo_commitment"}]}\n')
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods)+['observer'])+',toolchain:"0.0.22"}\n')
 print(len(cases),'actual compiled Rust timing/value cases; real archive txid',txid.hex(),'full hash',full.hex(),'sighash',digest.hex(), 'fee 1 compute/transient',compute,transient,'; current genuine body unresolved',nrefs,flush=True)
 env={**os.environ,'BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_OFFLINE':'1','BLOOD_NO_VERDICT_CACHE':'1'}
 for backend,tests in [('vm',lines)]+([('native',native)] if a.native else []):
  (w/'bridge/fixtures.blood').write_text('\n'.join(tests)+'\n')
  for cmd in [['blood','check'],['blood','test','--engine',backend,'--timeout','240'],['blood','lint']]:
   subprocess.run(cmd,cwd=w,env=env,check=True)

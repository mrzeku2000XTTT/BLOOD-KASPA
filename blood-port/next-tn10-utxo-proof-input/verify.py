#!/usr/bin/env python3
"""Original point602 reconstructed public archive rows; actual empty genesis wire."""
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
here=Path(__file__).resolve().parent;bp=here.parent
def check(p,want):b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==want,p;return b
src={
 'protocol/flows/src/ibd/streams.rs':'3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8',
 'protocol/flows/src/v10/request_pruning_point_utxo_set.rs':'b43282050f4672d614f1d5f6d766b462dfdf1b5555d2c657819c4f86e9c88f07',
 'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3',
 'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4',
 'protocol/p2p/src/convert/messages.rs':'30415f7c2d6fec2a4b50e0edeb9169cd20df80507ed8bae4deaf43467439dec5',
 'protocol/p2p/src/convert/tx.rs':'5be9aad0fae8df0702cc72425834ee189c5fadb15a3e460d033bb4e459f4423a',
 'protocol/p2p/src/convert/utxo.rs':'7304f402e2d5e585a4fd35b68b2e9e88ef3c66898e5300434619ca5c4933243a',
 'consensus/src/model/stores/utxo_set.rs':'28c859a95045f1d87654ee8daa819295a045f3e080524899575256b6eac0b80f'}
sources={n:check(a.upstream/n,d).decode() for n,d in src.items()}
assert 'const CHUNK_SIZE: usize = 1000;' in sources['protocol/flows/src/v10/request_pruning_point_utxo_set.rs']
assert 'self.i.is_multiple_of(IBD_BATCH_SIZE)' in sources['protocol/flows/src/ibd/streams.rs']
old=bp/'archive-pruning-wire-utxo-state'
fixture=check(old/'utxo-fixture.blood.source','0de1b92c9638255c8d14f6991268b85b09b3af6c15bef65284a7ecac83c18df0').decode()
receipt=json.loads(check(old/'source-receipt.json','c0db48ca0a32c4785ac514110caa9768b149831b083fdd0e4f0a918fb4d3889a'))
frames=[bytes.fromhex(re.search(fr'fn {n}_frame\(\).*?unhex\(b"([a-f0-9]+)"\)',fixture)[1]) for n in ('data','done')]
point=bytes.fromhex(receipt['point']);root=bytes.fromhex(receipt['root'])
le=lambda x,n=8:x.to_bytes(n,'little')
sha=lambda b:hashlib.sha256(b).digest()
assert sha(b'KBAUTW01'+point+root+le(2)+b''.join(le(len(f))+f for f in frames)).hex()==receipt['wire_pin']
def var(b,p):
 x=0
 for i in range(10):
  c=b[p];p+=1;x|=(c&127)<<(7*i)
  if c<128:return x,p
 raise ValueError('varint')
def enc(x):
 o=bytearray()
 while x>=128:o.append((x&127)|128);x>>=7
 return bytes(o)+bytes([x])
def field(n,b):return enc(n*8+2)+enc(len(b))+b
def fields(b):
 p=0
 while p<len(b):
  k,p=var(b,p)
  if k%8==2:
   n,p=var(b,p);assert p+n<=len(b);yield k//8,b[p:p+n];p+=n
  elif k%8==0:
   v,p=var(b,p);yield k//8,v
  else:raise ValueError('wire type')
payload=dict(fields(frames[0]))[25]
pairs=list(fields(payload));assert len(pairs)==receipt['count']==987 and all(n==1 for n,_ in pairs)
def parse(p):
 p=dict(fields(p));o=dict(fields(p[1]));e=dict(fields(p[2]));spk=dict(fields(e[2]))
 tid=dict(fields(o[1]))[1];idx=o.get(2,0);amount=e.get(1,0);daa=e.get(3,0);cb=e.get(4,0)
 version=spk.get(2,0);script=spk.get(1,b'');cov=dict(fields(e[5]))[1] if 5 in e else b''
 row=tid+le(idx,4)+le(daa)+le(amount)+le(cb,1)+le(version,2)+le(len(script))+script+cov
 key=tid+le(idx,max(1,(idx.bit_length()+7)//8))
 return (tid,idx,row,key)
rows=[parse(v) for _,v in pairs]
assert [r[3] for r in rows]==sorted({r[3] for r in rows})
sorted_rows=sorted(rows,key=lambda r:r[2][:36])
assert sha(le(len(rows))+b''.join(le(len(r[2]))+r[2] for r in sorted_rows)).hex()==receipt['state_digest']
# Actual production storage DB key slicing / encoding functions, independently compiled.
ks=sources['consensus/src/model/stores/utxo_set.rs']
def section(start,end):return ks[ks.index(start):ks.index(end)]
rust="""
use std::io::{self,BufRead};
mod kaspa_hashes{pub const HASH_SIZE:usize=32;}
struct Txid([u8;32]);impl Txid{fn as_bytes(&self)->[u8;32]{self.0}}
struct TransactionOutpoint{transaction_id:Txid,index:u32}
const UTXO_KEY_SIZE:usize=36;
struct UtxoKey([u8;UTXO_KEY_SIZE]);
AS_REF
FROM
fn main(){for line in io::stdin().lock().lines(){
 let s=line.unwrap();let (id,i)=s.split_once(' ').unwrap();
 let tid=core::array::from_fn(|x|u8::from_str_radix(&id[2*x..2*x+2],16).unwrap());
 let k=UtxoKey::from(TransactionOutpoint{transaction_id:Txid(tid),index:i.parse().unwrap()});
 for b in k.as_ref(){print!("{b:02x}")};println!();
}}
""".replace('AS_REF',section('impl AsRef<[u8]> for UtxoKey','impl TryFrom<&[u8]> for UtxoKey')).replace('FROM',section('impl From<TransactionOutpoint> for UtxoKey','impl From<UtxoKey> for TransactionOutpoint'))
def arr(b):return '['+','.join(map(str,b))+']'
def fixture_fn(n,b):return f'fn {n}()->Vec<u8>{{unhex(b"{b.hex()}")}}'
select=[rows[-1],rows[0],rows[493]]
unknown=(bytes(32),2**32-1)
assert all(r[:2]!=unknown for r in rows)
target_strings=[f'Target{{id:{arr(r[0])},index:{r[1]}}}' for r in select]+[f'Target{{id:{arr(unknown[0])},index:{unknown[1]}}}']
small=field(25,field(1,pairs[0][1]))
dup=field(25,field(1,pairs[0][1])*2)
back=field(25,field(1,pairs[1][1])+field(1,pairs[0][1]))
gproof=json.loads(check(bp/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json','f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'))
gfix=json.loads((bp/'peer-pruning-wire-sync/FIXTURES.json').read_text())
def search(obj):
 if isinstance(obj,list):
  return [v for e in obj for v in search(e)]
 if isinstance(obj,dict):
  return ([obj] if 'wire_hex'in obj and obj.get('field') in (25,34) else [v for e in obj.values() for v in search(e)])
 return []
gf=search(gproof);assert len(gf)==2 and [x['field'] for x in gf]==[25,34]
gframes=[bytes.fromhex(x['wire_hex']) for x in gf]
assert all(sha(b).hex()==v['wire_sha256'] for b,v in zip(gframes,gf))
gpoint=bytes.fromhex(gfix['genesis']);groot=bytes.fromhex(gfix['commitment'])
assert hashlib.blake2b(bytes.fromhex(gfix['canonical_header']),digest_size=32,key=b'BlockHash').digest()==gpoint
assert bytes.fromhex(gfix['canonical_header'])[74:106]==groot
common=['namespace kaspa.tn10_utxo_inputs',
 'fn unhex(v:[u8])->Vec<u8>{let o:Vec<u8>=[];for j in 0..v.len()/2{let a=v[2*j];let b=v[2*j+1];let x=if a<=57{a-48}else{a-87};let y=if b<=57{b-48}else{b-87};o.push((x<<4)|y)};move o}',
 'fn requested()->Vec<Target>{['+','.join(target_strings)+']}',
 fixture_fn('payload602',payload),fixture_fn('small',small),fixture_fn('duplicate',dup),fixture_fn('backwards',back),
 fixture_fn('done',frames[1]),fixture_fn('genesis_chunk',gframes[0]),fixture_fn('genesis_done',gframes[1])]
common+=['test "actual 987-row archive chunk selects requested keys in wire order without authority" {',
 'let .Ok(r)=inspect_chunk(payload602(),requested()) else{assert false;return}',
 'assert r.count==987 && r.selected.len()==3']
for i,r in enumerate(sorted(select,key=lambda r:r[3])):
 common.append(f'assert r.selected[{i}].key.id=={arr(r[0])} && r.selected[{i}].key.index=={r[1]} && r.selected[{i}].canonical_entry==.Some({arr(r[2])})')
common+=['}', 'test "original row prefix cannot claim complete root or expose selected output" {',
 'let .Ok(b)=start(point602(),root602(),requested(),0) else{assert false;return}',
 'let s=b.state;assert b.request.payload_field==44 && b.request.request_id==0&&b.request.response_id==0',
 f'assert b.request.payload=={arr(bytes([10,34,10,32])+point)}',
 'assert receive_wire(mut s,small(),1) is .Ok(.Data) && complete(s).is_none()',
 'assert receive_wire(mut s,done(),2) is .Err(.Observer(.Commitment)) && complete(s).is_none()','}',
 'test "actual repeated and reversed original keys refuse" {',
 'let .Ok(b)=start(point602(),root602(),requested(),0) else{assert false;return}',
 'let s=b.state;assert receive_wire(mut s,duplicate(),1) is .Err(.Order)&&complete(s).is_none()',
 'let .Ok(c)=start(point602(),root602(),requested(),0) else{assert false;return}',
 'let t=c.state;assert receive_wire(mut t,backwards(),1) is .Err(.Order)&&complete(t).is_none()','}',
 'test "actual isolated reference empty genesis stream content; never current authority" {',
 f'let .Ok(b)=start({arr(gpoint)},{arr(groot)},requested(),0) else{{assert false;return}}',
 'let s=b.state;assert receive_wire(mut s,genesis_chunk(),1) is .Ok(.Data) && complete(s).is_none()',
 'assert receive_wire(mut s,genesis_done(),2) is .Ok(.Done)',
 'let .Some(r)=complete(s) else{assert false;return}',
 'assert r.rows==0&&r.chunks==1&&r.acks==0&&r.results.len()==4&&!r.fixed_archive_fixture_content&&!r.current_utxo_authenticated&&!r.import_allowed&&!r.spend_allowed',
 'for x in r.results{assert x.record.is_none() && x.canonical_entry.is_none()}',
 '}',
 'test "duplicate targets and missing or altered archive frame refuse" {',
 'let t=requested();assert start(point602(),root602(),[t[0].clone(),t[0].clone()],0) is .Err(.Target)',
 'assert fixed_point602([small(),done()],t) is .Err(.Fixture)','}']
native=common+[fixture_fn('data602',frames[0]),'test "full original point602 MuHash selected content in requested order" {',
 'let .Ok(r)=fixed_point602([data602(),done()],requested()) else{assert false;return}',
 'assert r.point==point602()&&r.root==root602()&&r.rows==987&&r.results.len()==4&&r.fixed_archive_fixture_content&&!r.current_utxo_authenticated&&!r.import_allowed&&!r.spend_allowed']
for i,r in enumerate(select):
 native.append(f'assert r.results[{i}].key.id=={arr(r[0])}&&r.results[{i}].key.index=={r[1]}&&r.results[{i}].canonical_entry==.Some({arr(r[2])})')
native+=['assert r.results[3].record.is_none()&&r.results[3].canonical_entry.is_none()','}']
# Exact prior observer source-only UTXO suffix, with original shared helpers.
wire=check(bp/'peer-pruning-wire-sync/core/wire.blood','59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc').decode()
obs=wire[:wire.index('@derive(Copy)\npriv struct Var')]+wire[wire.index('priv fn cp('):wire.index('// Exact PruningPointProofChunk protobuf.')]+wire[wire.index('// Snapshot stream of actual protobuf UTXO rows.'):wire.index('// Current KIP21 SMT wire stream.')]
with tempfile.TemporaryDirectory(prefix='tn10-utxo-proof-input-') as t:
 w=Path(t);(w/'oracle.rs').write_text(rust);c=os.environ.get('RUSTC','rustc')
 subprocess.run([c,'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 rq=''.join(f'{r[0].hex()} {r[1]}\n' for r in rows)
 out=subprocess.run([str(w/'oracle')],input=rq,text=True,capture_output=True,check=True).stdout.splitlines()
 assert out==[r[3].hex() for r in rows]
 print('987 original archived rows: compiled exact Rust UtxoKey versus independent Python ordered keys and original typed-state digest',flush=True)
 modules={
 'key':('storage-codec/key.blood','kaspa_utxo_key_codec',[],'e320d80021c58be4fc2eed5ec27b8951e84747f5de4885d929453216cbad3114'),
 'state':('utxo-state/state.blood','kaspa_utxo_state',[],None),
 'muhash':('utxo-commitment/commitment.blood','kaspa_utxo_commitment',['kaspa_utxo_state'],'03d0d55bdcdd2b746ff1ac81f9b2318c395434d9f229a3b415fb16a63525573b'),
 'chunk':('pruning-utxo-import/chunk.blood','kaspa_pruning_utxo_chunk',['kaspa_utxo_state'],'dcd77de5c8523bda2d0945d40362af1bd82971eb20a771643adba62dbe66d64c'),
 'outer':('peer-message-stream/stream/envelope.blood','kaspa_peer_message_stream',['kaspa_grpc_record'],'dcaf7c0e90fcf3a394c07b6272ee5c2fcf97d2930124b47ee176413db139dbc9'),
 'record':('peer-message-stream/deps/grpc-record/record.blood','kaspa_grpc_record',[],'862f803c86f71048a75839c0d65976e5e484e8768bcee1c658fdcbfdc66dc32b')
 }
 def package(path,name,deps):
  path.mkdir();(path/'package.blood').write_text(f'Package {{name:"{name}",src:".",caps:[],deps:['+','.join(f'Dep{{name:"{d}"}}' for d in deps)+']}\n')
 for alias,(file,name,deps,pin) in modules.items():
  dst=w/alias;package(dst,name,deps)
  b=check(bp/file,pin) if pin else (bp/file).read_bytes();(dst/Path(file).name).write_bytes(b)
 package(w/'observer','kaspa_peer_pruning_wire_sync',['kaspa_peer_message_stream','kaspa_pruning_utxo_chunk','kaspa_utxo_key_codec','kaspa_utxo_state','kaspa_utxo_commitment'])
 (w/'observer/wire.blood').write_text(obs)
 (w/'proof').mkdir();shutil.copyfile(here/'package.blood',w/'proof/package.blood');shutil.copyfile(here/'proof_input.blood',w/'proof/proof_input.blood')
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(modules)+['observer','proof'])+',toolchain:"0.0.22"}\n')
 env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for backend,lines in [('vm',common)]+([('native',native)] if a.native else []):
  (w/'proof/fixture_tests.blood').write_text('\n'.join(lines)+'\n')
  for cmd in [['blood','check'],['blood','test','--engine',backend,'--timeout','240'],['blood','lint']]:
   subprocess.run(cmd,cwd=w,env=env,check=True)

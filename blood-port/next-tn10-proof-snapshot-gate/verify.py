#!/usr/bin/env python3
"""Replay genuine isolated Rust TN10 genesis proof and snapshot frames.
Only the proof receiver prefix of the pinned source is staged, unchanged.
Validate proof-content binding and exact received UTXO payload -> local WAL.
"""
import argparse,hashlib,json,os,shutil,subprocess,tempfile,zlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def sha(x):return hashlib.sha256(x).digest()
def pin(path,digest):
 b=path.read_bytes();assert sha(b).hex()==digest,path;return b
def le(n,w=8):return int(n).to_bytes(w,'little')
def crc(b):return le(zlib.crc32(b),4)
def var(n):
 b=bytearray()
 while n>127:b.append((n&127)|128);n>>=7
 b.append(n);return bytes(b)
def field(n,b):return var(n*8+2)+var(len(b))+b
def fields(b):
 p=0
 def read():
  nonlocal p
  v=0
  for i in range(10):
   c=b[p];p+=1;v|=(c&127)<<(7*i)
   if not c&128:return v
  raise ValueError('varint')
 while p<len(b):
  k=read()
  if k%8==2:
   n=read();assert p+n<=len(b);yield k//8,b[p:p+n];p+=n
  else:
   assert k%8==0;yield k//8,read()
def image(rows,revision):
 b=b'KBP10DB!'+b'\1'+le(revision)+le(len(rows),4)
 for k,v in sorted(rows):b+=le(len(k),2)+le(len(v),4)+k+v
 return b+crc(b)
def fixture(source):
 for n,digest in [
 ('protocol/flows/src/ibd/flow.rs','c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7'),
 ('protocol/flows/src/ibd/streams.rs','3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8'),
 ('protocol/flows/src/v10/request_pruning_point_utxo_set.rs','b43282050f4672d614f1d5f6d766b462dfdf1b5555d2c657819c4f86e9c88f07'),
 ('consensus/src/pipeline/virtual_processor/processor.rs','dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb')]:
  pin(source/n,digest)
 cap=json.loads(pin(P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json','f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'))
 g=json.loads(pin(P/'peer-pruning-wire-sync/FIXTURES.json','5d62db0885abf01349dac7cb5d601f7963bf07b2fe126c9d1d743774a7d53740'))
 prior=json.loads(pin(P/'next-tn10-proof-cli-integration/verified-run.json','94b8f33e1c8df6fbdb3c2657a9a64dd1a5957d4ae88b31602806160afe2b11dd'))
 assert cap['reference_commit']=='2607c4629fe3eddad4e957247c6955358fc96e04' and cap['proof_route']==71
 frames=[bytes.fromhex(x['wire_hex'])for x in cap['frames']]
 assert len(frames)==254 and all(sha(b).hex()==x['wire_sha256'] for b,x in zip(frames,cap['frames']))
 gh,root,pre=[bytes.fromhex(g[n])for n in ['genesis','commitment','canonical_header']]
 assert hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).digest()==gh and pre[74:106]==root
 route=var(101*8)+var(71)
 header=dict(fields(dict(fields(frames[0]))[64]))[1]
 for k,raw in enumerate(frames[:251]):
  level=250-k;payload=field(1,header)+(var(16)+var(level)if level else b'')
  assert raw==field(64,payload)+route
 assert frames[251:]==[field(65,b'')+route,field(25,b''),field(34,b'')]
 # Canonical proof fingerprint, independent Python field framing.
 proof=sha(b'KBPPSPF1'+gh+root+le(251)*2+le(1)+gh+sha(pre)+le(251)+(le(1)+le(0))*251)
 r=prior['after']
 assert r['proofPoint']==gh.hex() and r['localPruningPoint']==gh.hex() and r['blocker']=='LocalGenesisCannotAdvance'
 scope_fields=['generation','sourcePin','lifecycleDigest','target','declaredPruningPoint','localPruningPoint','candidateReviewPin']
 scope=[bytes.fromhex(r[k])for k in scope_fields]
 scope_pin=sha(b'KBPPSCP1'+b''.join(scope)+proof)
 m=sha(b'KBPSMNF1'+scope_pin+sha(header)+gh+root+le(0)+le(1)+sha(b'')+le(0))
 empty=image([],0)
 art=b'KBPPRN01'+b'\1'+le(len(header),4)+le(0,4)+le(len(empty),4)+header+empty
 art+=crc(art);artifact=sha(art)
 final=image([(b'\x1c\x01',b'KBPSFIN1'+m+root+artifact+le(0))],2)
 receipt={'source_proof':proof.hex(),'source_scope':scope_pin.hex(),'manifest':m.hex(),'final_image':sha(final).hex(),'artifact':artifact.hex()}
 print(json.dumps(receipt,sort_keys=True),flush=True)
 fx=['namespace kaspa.tn10_proof_snapshot',
 'fn unhex(v:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..v.len()/2{let a=v[i*2];let b=v[i*2+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move o}']
 def literal(b):return f'unhex(b"{b.hex()}")'
 def fn(n,b):fx.append(f'fn {n}()->Vec<u8>{{{literal(b)}}}')
 for n,b in [('genesis',gh),('commitment',root),('canonical',pre),('header_wire',header),('proof_pin',proof),('scoped_pin',scope_pin),
   ('manifest_pin_expected',m),('image_pin',sha(final)),('artifact_pin',artifact),('done_proof',frames[251]),('chunk_utxo',frames[252]),('done_utxo',frames[253])]:fn(n,b)
 keys=['generation','source','lifecycle','target','declared','local','candidate']
 fx.append('fn captured_scope()->ScopeInput{ScopeInput{'+','.join(k+':'+literal(v)for k,v in zip(keys,scope))+'}}')
 fx.extend([f'''fn captured_wire(level:u64)->Vec<u8>{{
  let payload={literal(field(1,header))}
  if level!=0{{payload.push(16);if level<128{{payload.push(level.to_u8())}}else{{payload.push(((level&127)|128).to_u8());payload.push((level>>7).to_u8())}}}}
  let out:Vec<u8>=[130,4,((payload.len()&127)|128).to_u8(),(payload.len()>>7).to_u8()]
  out.push_bytes(payload);out.push_bytes({literal(route)});move out
}}''',
'''fn proof_for(point:[u8],route:u32)->Option<kaspa.pruningwire.ProofReview>{
 let .Ok(b)=kaspa.pruningwire.start_proof(11,route,point,0) else{return .None}
 let s=b.state
 for i in 0..251{
   let e=kaspa.peerstream.decode_envelope(captured_wire(250-i),1024)?
   if kaspa.pruningwire.receive_proof(mut s,e,i+1) is .Err{return .None}
 }
 if kaspa.pruningwire.proof_review(s).is_some(){return .None}
 let e=kaspa.peerstream.decode_envelope(done_proof(),1024)?
 if kaspa.pruningwire.receive_proof(mut s,e,252) is .Err{return .None}
 kaspa.pruningwire.proof_review(s)
}''',
'''fn make_manifest(b:BoundContent)->kaspa.tn10_pruning_stage.Manifest{
 kaspa.tn10_pruning_stage.Manifest{source_generation:scope_pin(b),header_wire:header_wire(),point:genesis(),root:commitment(),chunk_pins:[sha([])],chunk_counts:[0],rows:0}
}''',
'''test "real original 251-level genesis proof binds exact root and current candidate scope; no request allowed" {
 let .Some(q)=proof_for(genesis(),71) else{assert false;return}
 let .Ok(c)=observe(q) else{assert false;return}
 assert point(c)==genesis()&&root(c)==commitment()&&canonical_matches(c,genesis(),canonical())
 let .Ok(b)=bind(c,captured_scope()) else{assert false;return}
 let r=report(b,.Some(canonical()))
 assert r.barrier==.LocalPointAlreadyKnown&&r.proof_digest==proof_pin()&&r.scope_pin==scoped_pin()
 assert r.source_header_content_matched&&!r.proof_point_matches_current&&r.content_only
 assert !r.current_proof_authorized&&!r.next_smt_request_allowed&&!r.next_utxo_request_allowed&&!r.state_import_allowed&&!current_request_allowed(b)
 assert report(b,.Some([0])).source_header_content_matched==false
 assert proof_for(captured_scope().declared,71).is_none()&&proof_for(genesis(),72).is_none()
 assert kaspa.pruningwire.start_proof(10,71,genesis(),0) is .Err(.Protocol)
 let m=make_manifest(b)
 assert check_manifest(b,m,manifest_pin_expected())==.Ok(manifest_pin_expected())
 let stale=captured_scope();stale.generation[0]=stale.generation[0]^1
 let .Ok(s)=bind(c,stale) else{assert false;return}
 assert check_manifest(s,m,manifest_pin_expected()) is .Err(.Generation)
 let altered=captured_scope();altered.lifecycle[0]=altered.lifecycle[0]^1
 let .Ok(l)=bind(c,altered) else{assert false;return}
 assert check_manifest(l,m,manifest_pin_expected()) is .Err(.Generation)
 let g=m.clone();g.source_generation=captured_scope().generation
 assert check_manifest(b,g,manifest_pin_expected()) is .Err(.Generation)
 let bad=m.clone();bad.root[0]=bad.root[0]^1
 assert check_manifest(b,bad,manifest_pin_expected()) is .Err(.Identity)
 let h=m.clone();h.header_wire[h.header_wire.len()-1]=h.header_wire[h.header_wire.len()-1]^1
 assert check_manifest(b,h,manifest_pin_expected()) is .Err(.Header)
 assert check_manifest(b,m,[1]) is .Err(.Manifest)
}''',
'''test "real original empty snapshot payload stages and replays exactly but cannot indicate current adoption"{
 let .Some(q)=proof_for(genesis(),71) else{assert false;return}
 let .Ok(c)=observe(q) else{assert false;return}
 let .Ok(b)=bind(c,captured_scope()) else{assert false;return}
 let m=make_manifest(b)
 let .Ok(s)=kaspa.tn10_pruning_stage.begin(m,manifest_pin_expected()) else{assert false;return}
 let .Some(chunk)=kaspa.peerstream.decode_envelope(chunk_utxo(),1024) else{assert false;return}
 let .Some(done)=kaspa.peerstream.decode_envelope(done_utxo(),1024) else{assert false;return}
 assert chunk.payload_field==25&&done.payload_field==34&&chunk.request_id==0&&chunk.response_id==0
 let g=kaspa.tn10_pruning_stage.generation(s)
 let .Ok(f)=kaspa.tn10_pruning_stage.append(s,g,genesis(),0,chunk.payload) else{assert false;return}
 let .Ok(plan)=kaspa.tn10_pruning_stage.finish(f,kaspa.tn10_pruning_stage.generation(f),genesis(),1,done.payload) else{assert false;return}
 let .Ok(v)=verify_plan(b,m,manifest_pin_expected(),plan) else{assert false;return}
 let r=plan_stage_report(v)
 assert r.image_sha==image_pin()&&r.artifact_sha==artifact_pin()&&r.rows==0&&r.revision==2
 assert plan_scope_pin(v)==scoped_pin()&&!current_adoption_allowed(v)
 let alternate=captured_scope();alternate.target[0]=alternate.target[0]^1
 let .Ok(o)=bind(c,alternate) else{assert false;return}
 let foreign=make_manifest(o)
 let .Some(fpin)=kaspa.tn10_pruning_stage.manifest_pin(foreign) else{assert false;return}
 assert verify_plan(o,foreign,fpin,plan) is .Err(.Plan)
}'''])
 return '\n'.join(fx)+'\n'

def run(a):
 for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  h,name=line.split('  ');pin(P/name,h)
 f=fixture(a.source)
 with tempfile.TemporaryDirectory(prefix='tn10-proof-snapshot-gate-') as tmp:
  d=Path(tmp);paths=[]
  names=['storage-codec','storage-value','utxo-state','utxo-persistence','utxo-commitment','storage-journal','pruning-utxo-import',
   'peer-block-body-transport/deps/peer-header/transport','peer-block-body-transport/deps/peer-header/deps/header-parser']
  for name in names:
   src=P/name;dst=d/name;dst.mkdir(parents=True);paths.append(name)
   for p in src.glob('*.blood'):
    if p.name.endswith('_tests.blood')or p.name in ('fixtures.blood','tests.blood','host_tests.blood'):continue
    shutil.copyfile(p,dst/p.name)
  def member(n):paths.append(n);p=d/n;p.mkdir();return p
  w=member('proof-wire');(w/'package.blood').write_text('Package{name:"kaspa_peer_pruning_wire_sync",src:".",caps:[],deps:[Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_peer_header_transport"}]}\n')
  raw=pin(P/'peer-pruning-wire-sync/core/wire.blood','59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc').decode()
  (w/'wire.blood').write_text(raw.split('// Snapshot stream of actual protobuf UTXO rows.',1)[0])
  r=member('record')
  shutil.copyfile(P/'peer-message-stream/deps/grpc-record/record.blood',r/'record.blood')
  shutil.copyfile(P/'peer-message-stream/deps/grpc-record/package.blood',r/'package.blood')
  e=member('envelope');(e/'package.blood').write_text('Package{name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
  shutil.copyfile(P/'peer-message-stream/stream/envelope.blood',e/'envelope.blood')
  stage=member('stage')
  for n in ('staging.blood','package.blood'):shutil.copyfile(P/'next-tn10-pruning-snapshot-staging'/n,stage/n)
  bind=member('binding')
  for n in ('binding.blood','package.blood'):shutil.copyfile(H/n,bind/n)
  t=bind/'tests.blood';t.write_text(f)
  def workspace():(d/'workspace.blood').write_text('Workspace{members:'+json.dumps(paths)+',toolchain:"0.0.22"}\n')
  workspace()
  env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  def exe(*cmd):subprocess.run([a.blood,*cmd],cwd=d,env=env,check=True)
  exe('check');exe('lint','binding')
  # VM resource cap: full 251 exact receipt and empty staging (two tests).
  for engine in (('vm','native')if a.engine=='both'else(a.engine,)):exe('test','binding','--engine',engine,'--timeout','240')
  rogue=member('rogue')
  (rogue/'package.blood').write_text('Package{name:"rogue_proof_snapshot",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_proof_snapshot_gate",caps:[.Fs]}]}')
  (rogue/'forge.blood').write_text('namespace rogue.consumer\npub fn forge(x:kaspa.tn10_proof_snapshot.BoundContent)->kaspa.tn10_proof_snapshot.BoundContent{kaspa.tn10_proof_snapshot.BoundContent{proof:x.proof,scope:x.scope,pin:[]}}')
  workspace()
  result=subprocess.run([a.blood,'check'],cwd=d,env=env,text=True,capture_output=True)
  assert result.returncode!=0 and 'privacy_violation:' in result.stdout+result.stderr,result.stdout+result.stderr
  print('Unverified external construction of bound proof-content refused by compiler')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--blood',default='blood')
 p.add_argument('--engine',choices=['vm','native','both'],default='both');run(p.parse_args())

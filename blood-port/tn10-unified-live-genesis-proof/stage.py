#!/usr/bin/env python3
"""Exact previous native node plus actual official-reference raw wire collector.
No captured response bytes, no local or current consensus writer."""
import argparse,hashlib,importlib.util,shutil,sys,json,tempfile,re
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-state-readiness';W=P/'peer-pruning-wire-sync';G=P/'genesis-wire-pruning-authority'
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def members(root):
 return json.loads((root/'workspace.blood').read_text().split('members: ',1)[1].split(', toolchain:',1)[0])
def ledger(root):
 files=sorted(x for x in root.rglob('*')if x.is_file() and '.blood' not in x.relative_to(root).parts and (x.suffix=='.blood' or x.name=='LICENSE'))
 return ''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in files)
def transform(s):
 # Preserve earlier verified transport/handshake, normal IBD/header gate,
 # proof and UTXO state-machine/denial code. Only retain the exact actual
 # raw bytes received and return them to the sealed authority consumer.
 def one(a,b):
  nonlocal s
  assert s.count(a)==1,a
  s=s.replace(a,b)
 marker='priv fn cli_pruning()->u8'
 assert s.count(marker)==1;s=s.split(marker)[0]
 one('rx:grpc.CallReceiver)->kaspa.peerstream.Envelope','rx:grpc.CallReceiver,mut frames:Vec<Vec<u8>>)->kaspa.peerstream.Envelope')
 one('mark("FRAME ${m.payload_field} ${hex(raw)}\\n")?','frames.push(raw.clone())\n    mark("FRAME ${m.payload_field} ${hex(raw)}\\n")?')
 one('priv fn normal(mut ch:grpc.Channel,tx:grpc.CallSender,rx:grpc.CallReceiver,p:u32)','priv fn normal(mut ch:grpc.Channel,tx:grpc.CallSender,rx:grpc.CallReceiver,p:u32,mut frames:Vec<Vec<u8>>)')
 one('priv fn denial(mut ch:grpc.Channel,tx:grpc.CallSender,rx:grpc.CallReceiver,p:u32,mode:str)','priv fn denial(mut ch:grpc.Channel,tx:grpc.CallSender,rx:grpc.CallReceiver,p:u32,mode:str,mut frames:Vec<Vec<u8>>)')
 assert s.count('received(mut ch,tx,rx)?')==6
 s=s.replace('received(mut ch,tx,rx)?','received(mut ch,tx,rx,mut frames)?')
 one('mark("FRAME ${m.payload_field} ${hex(b)}\\n")?','frames.push(b.clone())\n        mark("FRAME ${m.payload_field} ${hex(b)}\\n")?')
 one('priv fn exchange_pruning(mut ch:grpc.Channel,p:u32,mode:str)','priv fn exchange_pruning(mut ch:grpc.Channel,p:u32,mode:str,mut frames:Vec<Vec<u8>>)')
 one('normal(mut ch,tx,rx,p)?','normal(mut ch,tx,rx,p,mut frames)?')
 one('denial(mut ch,tx,rx,p,mode)?','denial(mut ch,tx,rx,p,mode,mut frames)?')
 one('priv fn run_pruning(port:u16,p:u32,mode:str)->bool','priv fn run_pruning(port:u16,p:u32,mode:str)->Option<Vec<Vec<u8>>>')
 one('return false}}\n    let ok:bool=try{exchange_pruning(mut ch,p,mode)?;true}','return .None}}\n    let frames:Vec<Vec<u8>>=[]\n    let ok:bool=try{exchange_pruning(mut ch,p,mode,mut frames)?;true}')
 one('grpc.Channel.close(move ch);ok','grpc.Channel.close(move ch)\n    if ok{.Some(move frames)}else{.None}')
 return s
def stage(root):
 for row in (U/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=row.split('  ');assert sha(U/n)==d
 for f,d in {'SOURCE-SHA256.txt':'19f144c8af7e246bdf100326777181d09e3fc9d76118fe354d9e63b156a2124f','STAGED-SHA256.txt':'0407195cec6fab37ce81b0e780174944fe2796761da7665b092e28e51c74a3bb','PACKAGE-SHA256.txt':'da8804df4d4063da2a4dbb0015d7494a89b2033efc266420a40dfe260bde77e5','VERIFICATION.json':'72cf047e92c947f99b6cb90404c68224e69c90fd1192c833541ce02a2e56ce90'}.items():assert sha(W/f)==d
 assert sha(G/'authority.blood')=='4928d005b7107beb97f9653cc05727f99a5cdfd6db6f000b76ae8ce0b2a31487'
 assert sha(G/'source-receipt.json')=='37df6650af9f9442f5de1f8ca1c59280cf0d3f2b0efe411b8a6deb87b7003035'
 old=load('state_ready',U/'stage.py');old.stage(root)
 wire=load('proof_wire',W/'verify_pruning.py');wire.pinned(False)
 # Fully independently pinned transport library stage, then take only
 # previous packages absent from exact native workspace.
 with tempfile.TemporaryDirectory(prefix='reference-wire-') as td:
  q=Path(td);wire.stage(q)
  for src,dest,files in [('wire','pruning-wire',['package.blood','wire.blood']),('pruning-trusted-data-transport','trusted-wire',None)]:
   dr=root/dest;dr.mkdir()
   source=q/src
   for f in sorted(source.iterdir()):
    if f.is_file() and f.suffix=='.blood' and (files is None or f.name in files):shutil.copyfile(f,dr/f.name)
  app=root/'proof-reference';app.mkdir()
  for f in ('reference_baseline.blood','genesis_vectors.blood'):shutil.copyfile(q/'app'/f,app/f)
  shutil.copyfile(H/'app/capture_live.blood',app/'capture_live.blood')
  (app/'client.blood').write_text(transform((q/'app/client.blood').read_text()))
  s=(q/'app/package.blood').read_text();s=s.replace(' entry:"kaspa.reference.main"\n','')
  s=s.replace('deps:[','deps:[Dep{name:"kaspa_genesis_wire_pruning_authority",caps:[.Fs]},',1)
  (app/'package.blood').write_text(s)
  # Compare actual shared wire/codec source with the independently staged
  # prior transport; only manifest paths differ. No private methods cloned.
  for src,dest in [('msg/stream','envelope'),('msg/deps/grpc-record','grpc'),('msg/deps/peer-handshake','peer-handshake'),('msg/deps/p2p-codec','keepalive'),('ibd/session','ibd'),('ibd/deps/block-transport/body','wire-body'),('ibd/deps/block-transport/deps/transaction-codec','txcodec'),('ibd/deps/block-transport/deps/merkle','merkle'),('ibd/deps/block-transport/deps/peer-header/transport','wire-header'),('ibd/deps/block-transport/deps/peer-header/deps/header-parser','header'),('pruning-utxo-import','pruning-import'),('utxo-state','utxo'),('utxo-commitment','commitment'),('storage-codec','key'),('storage-value','value'),('utxo-persistence','persist')]:
   for f in (q/src).glob('*.blood'):
    if f.name=='package.blood' or 'test' in f.name or 'fixture' in f.name or 'vector' in f.name:continue
    if not (root/dest/f.name).exists():
     # Prior native stage explicitly subsets non-production stream tests.
     assert src=='msg/stream' and f.name=='stream.blood',(src,dest,f.name)
     continue
    assert f.read_bytes()==(root/dest/f.name).read_bytes(),(src,dest,f.name)
 ga=root/'genesis-wire-authority';ga.mkdir()
 for f in ('authority.blood','package.blood'):shutil.copyfile(G/f,ga/f)
 na=root/'native-node'
 shutil.copyfile(H/'app/proof_readiness.blood',na/'proof_readiness.blood')
 shutil.copyfile(H/'app/tests.blood',na/'proof_readiness_tests.blood')
 f=na/'package.blood';s=f.read_text()
 s=s.replace('deps:[','deps:[Dep{name:"kaspa_peer_pruning_wire_reference",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]},Dep{name:"kaspa_genesis_wire_pruning_authority",caps:[.Fs]},Dep{name:"kaspa_genesis_bootstrap"},Dep{name:"kaspa_pruning_trusted_history_gate"},',1)
 f.write_text(s)
 f=na/'unified_entry.blood';s=f.read_text();n='if cmd==.Some("state-readiness"){return kaspa.tn10_native_acquisition.state_readiness_command()}';assert s.count(n)==1
 f.write_text(s.replace(n,n+'\n   if cmd==.Some("proof-readiness"){return isolated_proof_command(false)}\n   if cmd==.Some("serve-proof"){return isolated_proof_command(true)}'))
 w=root/'workspace.blood';m=members(root)+['pruning-wire','trusted-wire','proof-reference','genesis-wire-authority']
 w.write_text('Workspace { members: '+json.dumps(sorted(set(m)))+', toolchain: "0.0.22" }\n')
 if (H/'STAGED-SHA256.txt').exists():assert ledger(root)==(H/'STAGED-SHA256.txt').read_text()
 print('Exact previous unified node + actual official wire capture + sealed genesis-only authority staged.',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);stage(a.stage)

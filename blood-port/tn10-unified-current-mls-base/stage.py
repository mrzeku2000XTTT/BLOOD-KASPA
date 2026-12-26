#!/usr/bin/env python3
"""Actual prior native reference-genesis observation + scaled MLS base.
No raw fixture inputs or fabricated ordinary proof."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-genesis-ibd-completion';M=P/'current-mls-state-gate';G=P/'scalable-pruning-proof-context'
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def stage(root):
 for line in (U/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=line.split('  ');assert sha(U/n)==d
 old=load('genesis_ibd',U/'stage.py');old.stage(root)
 m=root/'scaled-mls';m.mkdir();k=root/'kip21-smt';k.mkdir()
 for f,d in {'context.blood':'6cf53a389bfcdc191abd29260bd95497347b11d78da8689fa4b4a6063764158e','apply.blood':'73bcbf772d6981992e781701ee3002b29a70363d44100b987dc523f736919913','coloring.blood':'935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8'}.items():
  assert sha(G/f)==d;shutil.copyfile(G/f,m/f)
 for f,d in {'mls_gate.blood':'357cdf0230866d55455cf658cbfb818ff359d6b2f763c24072676b12845b2fc3','state_gate.blood':'3a01b9adc2ae3821b47f7d69c225fa7f38a581ff762d2d14b235604380c84371'}.items():
  assert sha(M/f)==d;shutil.copyfile(M/f,m/f)
 assert sha(M/'source-receipt.json')=='ae1190eb0cd591c95f798080854560654012b5c08a66bec1e0d91472a310cad6'
 p=P/'kip21-smt-proof-stream/core';assert sha(p/'smt.blood')=='76c32a81df0bb7ebe019f372b4c47c6b1345462515b65cef3e741e6ad082a5c0'
 for f in ('smt.blood','package.blood'):shutil.copyfile(p/f,k/f)
 # The exact existing PoW namespace already lives in staged kaspa_pow,
 # previous scaled proof manifest names it kaspa_public_pow_validation.
 for f in ('pow.blood','target.blood'):
  assert (root/'pow'/f).read_bytes()==(P/'pow-validation'/f).read_bytes()
 s=(M/'package.blood').read_text();assert s.count('kaspa_public_pow_validation')==1
 (m/'package.blood').write_text(s.replace('kaspa_public_pow_validation','kaspa_pow'))
 front=root/'native-node';shutil.copyfile(H/'app/mls_base.blood',front/'mls_base.blood')
 shutil.copyfile(H/'app/tests.blood',front/'mls_base_tests.blood')
 f=front/'package.blood';s=f.read_text()
 f.write_text(s.replace('deps:[','deps:[Dep{name:"kaspa_scalable_pruning_proof_context",caps:[.Fs]},Dep{name:"kaspa_peer_pruning_wire_sync",caps:[.Fs]},',1))
 f=front/'proof_readiness.blood';s=f.read_text()
 needle='let .Ok(complete)=kaspa.reference.complete_known_genesis(observed,root,kaspa.tn10_node_startup.local_authority(v),std.sys.Clock.now()/1000000) else{return err("Actual ordinary genesis session completion refused")}'
 assert s.count(needle)==1;s=s.replace(needle,needle+'\n let .Some(mls)=verified_scaled_base(observed,root,after) else{return err("Actual scaled local genesis MLS base refused")}')
 needle='emit(wire_json(after,root,g))';assert s.count(needle)==1;s=s.replace(needle,'emit(wire_json(after,root,g,mls))')
 needle='g:kaspa.reference.CompletionReport)->str';assert s.count(needle)==1;s=s.replace(needle,'g:kaspa.reference.CompletionReport,mls:MlsBaseReport)->str')
 needle='\\"ordinaryHeaderRangeEndedAtExternalGate\\":true,';assert s.count(needle)==1;s=s.replace(needle,'\\"scaledCurrentMlsBase\\":${mls_base_json(mls)},'+needle)
 f.write_text(s)
 w=root/'workspace.blood';s=w.read_text();ms=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0])+['scaled-mls','kip21-smt'];w.write_text('Workspace { members: '+json.dumps(sorted(set(ms)))+', toolchain: "0.0.22" }\n')
 if (H/'STAGED-SHA256.txt').exists():
  files=sorted(x for x in root.rglob('*')if x.is_file() and '.blood' not in x.relative_to(root).parts and (x.suffix=='.blood' or x.name=='LICENSE'))
  assert ''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in files)==(H/'STAGED-SHA256.txt').read_text()
 print('Prior exact native live genesis ordinary proof + scaled local MLS base; no current proof supplied or accepted.',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);stage(a.stage)

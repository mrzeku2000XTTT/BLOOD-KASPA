#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,base64,gzip,argparse,tempfile,os,subprocess,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--rust-stage',required=True,type=Path);a.add_argument('--engine',required=True,choices=['vm','native','privacy']);x=a.parse_args()
subprocess.run([sys.executable,str(H/'generate_blood.py'),'--rust-stage',str(x.rust_stage.resolve()),'--check'],check=True)
B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
# Exact prior source files; manifests only adapted for this isolated
# archive-only test stage, without current cover/transport session modules.
spec={
 'header':('kaspa_header_parser','core-workspace/header',['header.blood','hash.blood','parse.blood'],[]),
 'pow':('kaspa_public_pow_validation','pow-validation',['pow.blood','target.blood'],['kaspa_header_parser']),
 'work':('kaspa_block_work','block-work',['work.blood'],[]),
 'dag':('kaspa_ghostdag_bounded_archive','ghostdag-bounded-archive',['coloring.blood'],[]),
 'tx':('blood_kaspa_tx_hash_lab','peer-block-body-transport/deps/transaction-codec',['blake2.blood','blake3.blood','tx.blood'],[]),
 'merkle':('kaspa_merkle','peer-block-body-transport/deps/merkle',['branch.blood','tree.blood'],[]),
 'peerheader':('kaspa_peer_header_transport','peer-block-body-transport/deps/peer-header/transport',['wire.blood'],['kaspa_header_parser']),
 'peerbody':('kaspa_peer_block_body_transport','peer-block-body-transport/body',['wire.blood'],['blood_kaspa_tx_hash_lab','kaspa_merkle','kaspa_peer_header_transport']),
 'trustedwire':('kaspa_pruning_trusted_data_transport','pruning-trusted-data-transport',['wire.blood'],['kaspa_peer_header_transport','kaspa_peer_block_body_transport']),
 'adapter':('kaspa_scalable_pruning_proof_context',None,[],['kaspa_header_parser','kaspa_public_pow_validation','kaspa_block_work','kaspa_ghostdag_bounded_archive','kaspa_pruning_trusted_data_transport'])}
pins=json.loads((H/'BLOOD-SOURCE-PINS.json').read_text())
with tempfile.TemporaryDirectory(prefix='blood-original-trusted-cover-',dir=os.environ.get('TMPDIR'))as tmp:
 root=Path(tmp)
 for path,(name,source,files,deps) in spec.items():
  d=root/path;d.mkdir()
  for f in files:
   rel=f'{source}/{f}';b=(P/rel).read_bytes();assert sha(b)==pins[rel],rel;(d/f).write_bytes(b)
  (d/'package.blood').write_text('Package {name:"'+name+'", src:".", caps:[], test_caps:['+('.Fs' if path=='adapter' else '')+'], deps:['+','.join('Dep{name:"'+q+'"}'for q in deps)+']}\n')
 for rel in ('archive-context-windows/windows.blood','scalable-pruning-proof-context/context.blood','scalable-pruning-proof-context/apply.blood','scalable-pruning-proof-context/coloring.blood','trusted-pruning-window-cover/cover.blood'):
  b=(P/rel).read_bytes();assert sha(b)==pins[rel];(root/'adapter'/Path(rel).name).write_bytes(b)
 shutil.copyfile(H/'controls.blood',root/'adapter/controls.blood')
 if x.engine=='native':
  shutil.copyfile(H/'native_tests.blood',root/'adapter/native_tests.blood')
  c=P/'scalable-pruning-proof-context'/'checkpoints';b=(c/'manifest.json').read_bytes();assert sha(b)=='3c9f27180f065e9f11b58188a94eeedb22a5409285883e89c018a931caca90a5';m=json.loads(b);parts=[]
  for v in m['chunks']:
   b=(c/v['file']).read_bytes();assert len(b)==v['bytes'] and sha(b)==v['sha256'];parts.append(b''.join(b.split()))
  b=gzip.decompress(base64.b64decode(b''.join(parts),validate=True));assert len(b)==m['raw_bytes'] and sha(b)==m['raw_sha256']=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2';(root/'archive-source.bin').write_bytes(b)
 (root/'workspace.blood').write_text('Workspace {members:['+','.join('"'+q+'"'for q in spec)+'], toolchain:"0.0.22"}\n')
 for cmd in [('check','adapter'),('lint','adapter')]:
  subprocess.run([B,*cmd],cwd=root,check=True)
 if x.engine=='privacy':
  rogue=root/'rogue';rogue.mkdir()
  (rogue/'package.blood').write_text('Package {name:"rogue",src:".",caps:[],deps:[Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n')
  (root/'workspace.blood').write_text('Workspace {members:['+','.join('"'+q+'"'for q in spec)+',"rogue"],toolchain:"0.0.22"}\n')
  (rogue/'forgery.blood').write_text('namespace external.forgery\npub fn fake(r:kaspa.scalable_proof.CoverReport)->kaspa.scalable_proof.TrustedCover{kaspa.scalable_proof.TrustedCover{report:r,metadata:[]}}\n')
  z=subprocess.run([B,'check'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and 'privacy_violation' in z.stdout+z.stderr;print('external forged trusted cover refused')
 else:subprocess.run([B,'test','adapter','--engine',x.engine,'--timeout','600'],cwd=root,check=True)

#!/usr/bin/env python3
"""Isolated source-only stage of exact prior archive pool and native transport."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;G=P/'peer-grpc-transport';OLD=P/'archive-mempool-checkpoint'
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 pins={
 OLD/'stage.py':'69d6c09f87c5a83923a12b8b1de30070d8c50ee193023cd407fdce411b5714dc',
 OLD/'SOURCE-SHA256.txt':'7b6cf120f6785eb565744d8907160444c07007ce35f3cad361dddd2208bfca8f',
 OLD/'STAGED-SHA256.txt':'49931deee1970dae304d61b9a5069853872fc3e167f0f4fb905cd0c22a446700',
 G/'verify_grpc.py':'f4d02d3f6e10ce0b2e9822de917044a6e87201315c8f1304d6353730727b7058',
 G/'GIT-BLOBS.txt':'ccc51c7465ca755bbcf25deb6608774eaafd5939f6ee9a6ae1175fcab453d863',
 G/'SNAPSHOTS.sha256':'902938ecc0bc0cc8a7b536f9e6b215650d84bb97f0a8a3a2d758ec39dd630fb8',
 P/'peer-block-body-transport/body/wire.blood':'0a56827073f80b5202e08a9b1717df4c1fb4f9d277d3071c23ae6c57004b7ed5',
 P/'peer-header-transport/transport/wire.blood':'5cdfdff84c0e4b2c7a7e863ce6206f905cbfcc5a233be2a0520549b13e0aaf2c',
 P/'peer-message-stream/stream/envelope.blood':'dcaf7c0e90fcf3a394c07b6272ee5c2fcf97d2930124b47ee176413db139dbc9',
 P/'peer-message-stream/deps/grpc-record/record.blood':'862f803c86f71048a75839c0d65976e5e484e8768bcee1c658fdcbfdc66dc32b',
 P/'peer-message-stream/deps/grpc-record/package.blood':'9d9f160662f97dc3c025d6b5d87e28f345a8ede612326aa33d42a94b154b3c93'}
 for p,h in pins.items():assert sha(p)==h,p
 for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(OLD/n)==h,n
 runpy.run_path(str(OLD/'stage.py'),run_name='relay_prior')['stage'](root)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 def pkg(name,package,files,deps=[]):
  d=root/name;d.mkdir();members.append(name)
  for f in files:shutil.copyfile(f,d/f.name)
  (d/'package.blood').write_text('Package{name:"'+package+'",src:".",caps:[],deps:['+','.join('Dep{name:"'+x+'"}'for x in deps)+']}\n')
 pkg('peerheader','kaspa_peer_header_transport',[P/'peer-header-transport/transport/wire.blood'],['kaspa_header_parser'])
 pkg('peerbody','kaspa_peer_block_body_transport',[P/'peer-block-body-transport/body/wire.blood'],['kaspa_txcodec','kaspa_merkle','kaspa_peer_header_transport'])
 pkg('grpc-record','kaspa_grpc_record',[P/'peer-message-stream/deps/grpc-record/record.blood'])
 pkg('peerstream','kaspa_peer_message_stream',[P/'peer-message-stream/stream/envelope.blood'],['kaspa_grpc_record'])
 for n in ('relay.blood','relay_fixture.blood','relay_tests.blood'):shutil.copyfile(H/n,root/'mempool'/n)
 m=root/'mempool/package.blood';s=m.read_text();assert s.count('deps:[')==1
 s=s.replace('deps:[','deps:[Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_peer_block_body_transport"},',1)
 runpy.run_path(str(G/'verify_grpc.py'),run_name='relay_grpc')['file_manifest']()
 for n in ('pkg','local-deps'):shutil.copytree(G/n,root/n,ignore=shutil.ignore_patterns('.blood','__pycache__'))
 shutil.copyfile(G/'LICENSE',root/'LICENSE')
 access=P/'node-genesis-dual-service/grpc-handler-accessors.blood';assert sha(access)=='cab36807423656e2ec8a7b0cf79c4c274ccb1ba965fa5b72cff363980894148e'
 with (root/'pkg/grpc/server.blood').open('ab') as f:f.write(access.read_bytes())
 members+=['pkg/grpc','pkg/http','pkg/proto','pkg/schedule','pkg/tls','pkg/tls/io','pkg/verify','local-deps/peer-handshake','local-deps/p2p-codec']
 if (H/'entry.blood.entry').exists():
  shutil.copyfile(H/'entry.blood.entry',root/'mempool/main.blood')
  s=s.replace('caps:[.Fs]','entry:"kaspa.mempool_validation.main",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]',1)
  s=s.replace('deps:[','deps:[Dep{name:"grpc",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"kaspa_peer_handshake"},Dep{name:"kaspa_p2p_keepalive"},',1)
 m.write_text(s)
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 return ''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*')) if f.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text(),'stage mismatch'
 print('exact staged files',len(v.splitlines()),flush=True)

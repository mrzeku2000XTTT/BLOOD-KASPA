#!/usr/bin/env python3
"""Exact existing archival body-state authority stage without fixture
bodies, add original ordinary wire state/codec and this source-only gate."""
from pathlib import Path
import hashlib,sys,subprocess,shutil,os,json,argparse
H=Path(__file__).resolve().parent;P=H.parent;A=P/'archive-pruning-body-authority'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 script=A/'run_tests.sh';assert sha(script)=='c6d73b69a09d720d009436f767183dc306a2292d37e2116f230cf5661a00da5c'
 s=script.read_text();i=s.index('mkdir -p "$scratch/"');j=s.index('if [[ "${ENGINE:-vm}" == native ]]',i)
 cmd='#!/usr/bin/env bash\nset -euo pipefail\nhere="$1"\nscratch="$2"\n'+s[i:j]
 subprocess.run(['bash','-c',cmd,'stage-only',str(A),str(root)],check=True,timeout=180)
 (root/'review/oracle_tests.blood').unlink()
 # No fixture source or test material compiled into the consumer.
 g=root/'ibd';g.mkdir()
 p=P/'peer-ibd-session/session/session.blood'
 assert sha(p)=='2644220e96497a42639d895051bbe432cb6f268d105154fae12a2265b83bdce9'
 shutil.copyfile(p,g/'session.blood')
 (g/'package.blood').write_text('Package{name:"kaspa_peer_ibd_session",src:".",caps:[],deps:[Dep{name:"kaspa_peer_block_body_transport"},Dep{name:"kaspa_peer_header_transport"}]}\n')
 # Byte-identical previous canonical wire snapshots, no duplicate symbols.
 for line in (P/'peer-ibd-session/SNAPSHOTS.sha256').read_text().splitlines():
  d,dst,src=line.split('  ');assert sha(P/'peer-ibd-session'/dst)==d and sha(P/'peer-ibd-session'/src)==d
 g=root/'grpc-record';g.mkdir()
 for n in ('package.blood','record.blood'):shutil.copyfile(P/'peer-message-stream/deps/grpc-record'/n,g/n)
 g=root/'envelope';g.mkdir();shutil.copyfile(P/'peer-message-stream/stream/envelope.blood',g/'envelope.blood')
 (g/'package.blood').write_text('Package{name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
 for line in (P/'peer-message-stream/SNAPSHOTS.sha256').read_text().splitlines():
  d,dst,src=line.split('  ');assert sha(P/'peer-message-stream'/dst)==d and sha(P/'peer-message-stream'/src)==d
 g=root/'gate';g.mkdir()
 for p in (H/'app').glob('*.blood'):shutil.copyfile(p,g/p.name)
 ms=sorted(x.name for x in root.iterdir()if x.is_dir() and (x/'package.blood').exists())
 (root/'workspace.blood').write_text('Workspace {members: '+json.dumps(ms)+',toolchain:"0.0.22"}\n')
 if (H/'STAGED-SHA256.txt').exists():
  files=sorted(x for x in root.rglob('*.blood') if '.blood' not in x.relative_to(root).parts)
  assert ''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in files)==(H/'STAGED-SHA256.txt').read_text()
 print('Original archival body-state source stage + exact ordinary IBD session, no body response fixtures.',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);stage(a.stage)

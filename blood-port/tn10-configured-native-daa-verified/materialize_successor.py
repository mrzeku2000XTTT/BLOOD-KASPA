"""UNRUN fresh exact configured successor source materializer.
No compiler/fixtures/executables/network. Only inside specifically authorized
private capped namespace. Old source and prior verification never changed.
"""
from pathlib import Path as P
import argparse,hashlib,os
from source_review import static_review,ledger,pin,NEW,H
SHA=lambda b:hashlib.sha256(b).hexdigest()
def readonly(p):return bool(os.statvfs(p).f_flag&os.ST_RDONLY)
def main():
 a=argparse.ArgumentParser();a.add_argument('workspace',type=P);a.add_argument('cap',type=P);a.add_argument('outer_net_namespace');v=a.parse_args()
 W=v.workspace.resolve();R=v.cap.resolve()
 assert os.getpid()==1 and R.parent==P('/tmp') and R.name.startswith('configured-daa35-')
 assert os.readlink('/proc/self/ns/net')!=v.outer_net_namespace
 assert [s.split(':',1)[0].strip()for s in P('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
 assert readonly(W) and readonly('/workspace/shared') and readonly('/tmp') and not readonly(R)
 f=os.statvfs(R);assert f.f_blocks*f.f_frsize==700*1024**2
 ws=R/'ws';assert not ws.exists()
 audit,source=static_review(W)
 assert audit['successor_ledger_sha256']==NEW and not audit['actual_compiler_or_runtime']
 ws.mkdir()
 for n,b in source.items():
  p=ws/n;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb')as f:f.write(b)
 final={str(p.relative_to(ws)):SHA(p.read_bytes())for p in ws.rglob('*')if p.is_file()}
 assert final==ledger(pin(H/'SUCCESSOR-STAGE-SHA256.txt',NEW))
 assert sum((ws/n).stat().st_size for n in final)==9178497
 print('Configured DAA successor materialized: exact 475 files, 473 unchanged vs PR140, all runtime UNRUN')
if __name__=='__main__':main()

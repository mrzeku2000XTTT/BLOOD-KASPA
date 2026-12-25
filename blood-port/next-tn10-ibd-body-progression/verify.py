"""Exact small source workspace, no network or large native node build."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
D=Path(__file__).resolve().parent;P=D.parent
p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--stage',type=Path);p.add_argument('--receipt',type=Path);p.add_argument('--verify-vectors',action='store_true');a=p.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
if a.verify_vectors:subprocess.run([sys.executable,str(D/'vectors.py'),str(a.upstream),'--verify'],check=True)
names=['peer-block-body-transport/body','peer-block-body-transport/deps/transaction-codec','peer-block-body-transport/deps/merkle','peer-block-body-transport/deps/peer-header/transport','peer-block-body-transport/deps/peer-header/deps/header-parser','peer-message-stream/stream','peer-message-stream/deps/peer-handshake','peer-message-stream/deps/p2p-codec','peer-message-stream/deps/grpc-record','peer-sync-messages']
def run(stage):
 pins={};paths=[]
 for name in names:
  out=stage/name;out.mkdir(parents=True);paths.append(name)
  for f in (P/name).glob('*.blood'):
   if 'test' in f.name or 'fixture' in f.name or 'vector' in f.name:continue
   shutil.copyfile(f,out/f.name);assert f.read_bytes()==(out/f.name).read_bytes();pins[name+'/'+f.name]=sha(f.read_bytes())
 for line in (P/'peer-block-body-transport/SNAPSHOTS.sha256').read_text().splitlines():
  digest,copy,source=line.split('  ');d=P/'peer-block-body-transport'
  assert sha((d/copy).read_bytes())==digest and (d/copy).read_bytes()==(d/source).read_bytes()
 out=stage/'adapter';out.mkdir();paths.append('adapter')
 for f in D.glob('*.blood'):shutil.copyfile(f,out/f.name);pins['adapter/'+f.name]=sha(f.read_bytes())
 (stage/'workspace.blood').write_text('Workspace { members: '+json.dumps(paths)+' }\n')
 tmp=stage/'tmp';tmp.mkdir();env=dict(os.environ,TMPDIR=str(tmp),BLOOD_PKG_CACHE=str(stage/'pkg-cache'),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0')
 cmd=[str(a.blood.resolve(strict=True)),'--db',str(stage/'db')]
 checks=[]
 for op in [['check','adapter'],['lint','adapter'],['test','adapter','--engine','vm','-k','pure','--timeout','180'],['test','adapter','--engine','native','--release','--timeout','180']]:
  r=subprocess.run(cmd+op,cwd=stage,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300);print(r.stdout,flush=True)
  checks.append({'command':op,'returncode':r.returncode,'output':r.stdout})
  if a.receipt:a.receipt.write_text(json.dumps({'scope':'Pure offline ordered body capture; exact historical reconstructed bodies and actual configured-genesis captures, no admission/authority/network.','compiler_sha256':sha(a.blood.read_bytes()),'vectors_sha256':sha((D/'VECTORS.json').read_bytes()),'staged_sources':pins,'results':checks},indent=2)+'\n')
  assert r.returncode==0,op
if a.stage:
 a.stage.mkdir();run(a.stage)
else:
 with tempfile.TemporaryDirectory(prefix='header-progression-',dir='/tmp')as w:run(Path(w))

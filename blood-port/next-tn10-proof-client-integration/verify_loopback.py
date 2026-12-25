"""Actual native TCP/H2/gRPC client and replay fixture server in fresh loopback-only namespace."""
import argparse,hashlib,json,os,pathlib,selectors,subprocess,sys,time,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent
G='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
C='640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5'
def run(src,bin,outer,work):
 sys.dont_write_bytecode=True
 p=src/'blood-port/peer-rust-reference-loopback/isolation.py'
 s=importlib.util.spec_from_file_location('iso',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 assert os.getpid()==1
 isolation,check=m.activate(outer)
 work.mkdir(parents=True);rows=[]
 for mode,point,ms,cap,expect,calls in [
  ('normal',G,5000,65536,'COMPLETE',1),('timeout',G,750,65536,'Timeout',1),
  ('route',G,5000,65536,'Route',1),('oversize',G,5000,256,'Bounds',1),
  ('disconnect',G,5000,65536,'Incomplete',1),('normal',C,5000,65536,'Proof',1),
  ('network',G,5000,65536,'Handshake',0),('version',G,5000,65536,'Handshake',0)]:
  e=m.isolated_env(work/f'case{len(rows)}');dirs=Path(e['HOME'])
  node=subprocess.Popen([bin,'serve-fixture',mode],cwd=dirs,env=e,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  try:
   with selectors.DefaultSelector() as sel:
    sel.register(node.stdout,selectors.EVENT_READ)
    assert sel.select(3),'fixture startup timeout'
   ready=node.stdout.readline().strip();assert ready.startswith('READY '),ready
   port=int(ready.split()[1]);assert 1024<=port<=65535
   start=time.monotonic();p=subprocess.run([bin,'fixture-client',str(port),point,str(ms),str(cap)],cwd=dirs,env=e,capture_output=True,text=True,timeout=10);elapsed=time.monotonic()-start
   o,err=node.communicate(timeout=10);assert node.returncode==0,(mode,node.returncode,err)
   assert f'REPLAY END connections=1 requests={calls}' in o,(mode,o,p.stdout,p.stderr)
   if expect=='COMPLETE':assert p.returncode==0 and 'PROOF COMPLETE source=fixture-client levels=251 refs=251 import=false synced=false' in p.stdout,(mode,p.returncode,p.stdout,p.stderr)
   else:assert p.returncode==2 and f'PROOF REFUSED {expect}' in p.stdout,(mode,p.returncode,p.stdout,p.stderr)
   # Neither process has a filesystem or persistence capability in its command.
   files=[str(f.relative_to(dirs))for f in dirs.rglob('*')if f.is_file()];assert not files,files
   check();rows.append(dict(mode=mode,expectedPoint=point,clientRc=p.returncode,client=p.stdout.strip(),fixtureRequests=calls,elapsed=round(elapsed,3),durableFiles=0))
   print('PASS',mode,expect,'local only;',p.stdout.strip(),flush=True)
  finally:
   if node.poll() is None:node.kill();node.wait()
 return {'scope':'separate native Blood client/fixture server processes with actual local TCP H2 gRPC, fixture streams exact original official isolated-genesis frames, no new direct official reference', 'tests':rows,'isolation':isolation,'exeSha256':hashlib.sha256(bin.read_bytes()).hexdigest(),'noPublicPeers':True}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('binary',type=Path);p.add_argument('outer');p.add_argument('work',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
 doc=run(a.source,a.binary,a.outer,a.work);a.receipt.write_text(json.dumps(doc,indent=2)+'\n')

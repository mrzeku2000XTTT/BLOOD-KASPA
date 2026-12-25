"""Actual native isolated transport, synthetic positive framing only."""
import argparse, hashlib, importlib.util, json, os, selectors, subprocess, sys, time
from pathlib import Path
def run(src,exe,outer,w):
 sys.dont_write_bytecode=True
 p=src/'blood-port/peer-rust-reference-loopback/isolation.py';s=importlib.util.spec_from_file_location('iso',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 assert os.getpid()==1;isolation,check=m.activate(outer);w.mkdir()
 cases=[
 ('normal',5000,'COMPLETE',1,1),
 ('proof-incomplete',5000,'Incomplete',0,0),
 ('proof-wrong-route',5000,'Route',0,0),
 ('proof-wrong-point',5000,'Proof',0,0),
 ('trusted-wrong-route',5000,'Capture.Route',1,0),
 ('trusted-early-done',5000,'Capture.Incomplete',1,0),
 ('trusted-disconnect',5000,'Incomplete',1,0),
 ('trusted-timeout',1200,'Timeout',1,0),
 ('trusted-bad-merkle',5000,'Capture.Malformed',1,0),
 ('trusted-wrong-point',5000,'Capture.History',1,0),
 ('trusted-duplicate',5000,'Capture.Metadata',1,0),
 ('trusted-order',5000,'Capture.Order',1,0),
 ('trusted-oversize',5000,'Bounds',1,0),
 ('trusted-no-credit-reply',1200,'Timeout',1,1)]
 rows=[]
 for mode,ms,expect,trusted,credits in cases:
  e=m.isolated_env(w/f'case-{mode}');home=Path(e['HOME'])
  node=subprocess.Popen([exe,'serve-fixture',mode],cwd=home,env=e,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  try:
   with selectors.DefaultSelector() as sel:
    sel.register(node.stdout,selectors.EVENT_READ);assert sel.select(4),'fixture startup timeout'
   ready=node.stdout.readline().strip();assert ready.startswith('READY '),ready
   port=int(ready.split()[1]);assert 1024<=port<=65535
   t=time.monotonic();p=subprocess.run([exe,'fixture-client',str(port),str(ms)],cwd=home,env=e,capture_output=True,text=True,timeout=10);elapsed=time.monotonic()-t
   out,err=node.communicate(timeout=24);assert node.returncode==0,(mode,node.returncode,err)
   assert f'TRUSTED END connections=1 proofs=1 trusted={trusted} credits={credits}' in out,(mode,out,p.stdout,p.stderr)
   if expect=='COMPLETE':assert p.returncode==0 and 'SYNTHETIC TRUSTED CAPTURE history=2 metadata=3 entries=100 full=1 credits=1' in p.stdout,(mode,p.returncode,p.stdout,p.stderr)
   else:assert p.returncode==2 and f'TRUSTED REFUSED {expect}' in p.stdout,(mode,p.returncode,p.stdout,p.stderr)
   assert not [f for f in home.rglob('*') if f.is_file()]
   check();rows.append({'mode':mode,'expected':expect,'client':p.stdout.strip(),'rc':p.returncode,'server':out.strip(),'elapsedSeconds':round(elapsed,3),'durableFiles':0})
   print('PASS',mode,p.stdout.strip(),out.strip(),flush=True)
  finally:
   if node.poll() is None:node.kill();node.wait()
 return {'scope':'Explicit native synthetic test fixture positive/negative over isolated loopback, no genuine current proof, no authority.','tests':rows,'isolation':isolation,'nativeClientSha256':hashlib.sha256(exe.read_bytes()).hexdigest()}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('binary',type=Path);p.add_argument('outer');p.add_argument('work',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
 a.receipt.write_text(json.dumps(run(a.source,a.binary,a.outer,a.work),indent=2)+'\n')

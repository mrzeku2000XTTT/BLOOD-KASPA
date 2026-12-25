"""Actual fresh official v2.3.0 genesis daemon + native Blood proof client. Isolated lo only."""
import argparse,hashlib,json,os,sys,subprocess,socket,time,signal,importlib.util
from pathlib import Path
def run(src,exe,ref,outer,w):
 assert os.getpid()==1 and hashlib.sha256(ref.read_bytes()).hexdigest()=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 sys.dont_write_bytecode=True
 p=src/'blood-port/peer-rust-reference-loopback/isolation.py';s=importlib.util.spec_from_file_location('iso',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 proof,check=m.activate(outer)
 try: os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 nenv=m.isolated_env(w/'ref-home');cenv=m.isolated_env(w/'client-home')
 with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 args=[ref,'--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(w/'ref-home/data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
 log=w/'reference.log'
 with log.open('w') as f:
  node=subprocess.Popen(list(map(str,args)),cwd=w/'ref-home',env=nenv,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   ready=False
   for _ in range(200):
    if node.poll() is not None:raise RuntimeError('Reference exited')
    if log.stat().st_size>2*1024*1024:raise RuntimeError('Reference log budget')
    check()
    if any(r.split()[1]==f'0100007F:{port:04X}' and r.split()[3]=='0A' for r in Path('/proc/net/tcp').read_text().splitlines()[1:]):ready=True;break
    time.sleep(.1)
   assert ready
   t=time.monotonic()
   p=subprocess.run([exe,'reference-client',str(port),'f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370','20000','1048576'],env=cenv,cwd=w/'client-home',capture_output=True,text=True,timeout=25)
   elapsed=time.monotonic()-t;assert p.returncode==0,(p.stdout,p.stderr)
   assert 'PROOF COMPLETE source=reference-client levels=251 refs=251 import=false synced=false' in p.stdout
   assert not [f for f in (w/'client-home').rglob('*') if f.is_file()]
   check();time.sleep(.2)
  finally:
   node.send_signal(signal.SIGINT)
   try:node.wait(timeout=10)
   except subprocess.TimeoutExpired:node.kill();node.wait()
   check()
 lines=log.read_text().splitlines()
 assert node.returncode==0 and any('Sent pruning point proof' in x for x in lines) and any('Built headers proof with overall 251 headers (1 unique)' in x for x in lines)
 assert any('Registering p2p flows' in x and 'protocol version 11' in x for x in lines)
 return {'scope':'Actual separately launched checksum-pinned fresh official TN10 genesis reference over OS loopback. No public contact, no non-genesis proof or current state','client':p.stdout.strip(),'referenceWitnesses':[x for x in lines if any(s in x for s in ['Sent pruning point proof','Built headers proof','Registering p2p flows'])],'elapsedSeconds':round(elapsed,3),'isolation':proof,'nativeClientSha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'referenceBinSha256':hashlib.sha256(ref.read_bytes()).hexdigest(),'clientDurableFiles':0}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('binary',type=Path);p.add_argument('reference',type=Path);p.add_argument('outer');p.add_argument('work',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
 a.work.mkdir();d=run(a.source,a.binary,a.reference,a.outer,a.work);a.receipt.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))

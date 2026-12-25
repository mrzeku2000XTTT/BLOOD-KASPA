"""Preflight the actual shared fixture server's delayed handshake signal."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,subprocess,time
P=Path(__file__).resolve().parent
def run(x):
 s=importlib.util.spec_from_file_location('iso',x.src/'blood-port/peer-rust-reference-loopback/isolation.py')
 m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 assert os.getpid()==1
 isolated,check=m.activate(x.outer)
 env=m.isolated_env(x.work)
 binary=str(x.exe)
 server=subprocess.Popen([binary,'serve-fixture','delayed'],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 client=None
 try:
  ready=server.stdout.readline().strip();assert ready.startswith('READY '),ready;port=ready.split()[1]
  start=time.monotonic()
  client=subprocess.Popen([binary,'fixture-client',port,'f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370','20000','1048576'],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  mark=server.stdout.readline().strip();assert mark=='HANDSHAKE COMPLETE BEFORE PROOF RESPONSE',mark
  delay=time.monotonic()-start
  out,err=client.communicate(timeout=30);so,se=server.communicate(timeout=15)
  assert server.returncode==0 and 'REPLAY END connections=1 requests=1' in so,(so,se)
  if x.expect=='complete':
   assert client.returncode==0 and 'PROOF COMPLETE' in out,(out,err)
  else:assert client.returncode==2 and 'PROOF REFUSED Bounds' in out,(out,err)
  total=time.monotonic()-start;assert total>=1.8 and delay<total
  check()
  result=dict(fixture_exe_sha256=hashlib.sha256(x.exe.read_bytes()).hexdigest(),expected=x.expect,client_exit=client.returncode,client_output=out.strip(),server_output=so.strip(),marker=mark,handshake_signal_seconds=round(delay,3),completion_seconds=round(total,3),isolation=isolated)
  x.receipt.write_text(json.dumps(result,indent=2)+'\n')
  print('PASS delayed fixture signal',x.expect,'after',round(total,3),'seconds')
 finally:
  for p in (client,server):
   if p is not None and p.poll() is None:p.terminate();p.wait(timeout=5)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('exe','src','work','receipt'):a.add_argument(n,type=Path)
 a.add_argument('--outer',required=True);a.add_argument('--expect',choices=('complete','bounds'),default='complete')
 run(a.parse_args())

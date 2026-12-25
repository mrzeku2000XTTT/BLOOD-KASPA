"""Fresh pinned official v2.3.0 genesis proof and trusted-data refusal on one call."""
import argparse,hashlib,json,os,sys,subprocess,socket,time,signal,importlib.util
from pathlib import Path
from datetime import datetime, timezone
D=Path(__file__).resolve().parent
def run(src,exe,ref,outer,w):
 sha=lambda b:hashlib.sha256(b).hexdigest()
 assert os.getpid()==1 and sha(ref.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 sys.dont_write_bytecode=True
 p=src/'blood-port/peer-rust-reference-loopback/isolation.py';s=importlib.util.spec_from_file_location('iso',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 isolation,check=m.activate(outer)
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
   t=time.monotonic();p=subprocess.run([exe,'reference-genesis',str(port)],env=cenv,cwd=w/'client-home',capture_output=True,text=True,timeout=25)
   elapsed=time.monotonic()-t;assert p.returncode==0,(p.stdout,p.stderr)
   assert 'GENESIS PROOF COMPLETE levels=251 refs=251 import=false' in p.stdout
   assert 'GENESIS TRUSTED DATA REFUSAL verified=true observation=false current_admission=false' in p.stdout
   rows=[]
   actual=next(x for x in json.loads((D.parent/'peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json').read_text())['cases'] if x['mode']=='trusted-genesis')
   for prefix,original in zip(['HISTORY47 ','REJECT22 '],actual['actual_frames']):
    lines=[x for x in p.stdout.splitlines() if x.startswith(prefix)];assert len(lines)==1
    raw=bytes.fromhex(lines[0][len(prefix):]);assert sha(raw)==original['wire_sha256'] and raw.hex()==original['wire_hex']
    rows.append({'field':original['field'],'wire_hex':raw.hex(),'wire_sha256':sha(raw),'matches_previous_independent_capture':True})
   assert not [f for f in (w/'client-home').rglob('*') if f.is_file()]
   check();time.sleep(.2)
  finally:
   node.send_signal(signal.SIGINT)
   try:node.wait(timeout=10)
   except subprocess.TimeoutExpired:node.kill();node.wait()
   check()
 lines=log.read_text().splitlines()
 required=['Registering p2p flows','Built headers proof with overall 251 headers (1 unique)','Sent pruning point proof','Got request for pruning point and its anticone','local pruning point is genesis']
 for needle in required:
  matches=[ln for ln in lines if needle in ln];assert len(matches)==1,(needle,matches)
 assert node.returncode==0
 return {'scope':'Actual separate fresh official configured-genesis TN10 native daemon, same isolated local h2c session proof then trusted refusal; no current-data receipt, admission or public contact.','observedUtc':datetime.now(timezone.utc).isoformat(),'client':p.stdout.strip(),'rawFrames':rows,'referenceWitnesses':[x for x in lines if any(s in x for s in required)],'elapsedSeconds':round(elapsed,3),'isolation':isolation,'nativeClientSha256':sha(exe.read_bytes()),'referenceBinSha256':sha(ref.read_bytes()),'clientDurableFiles':0}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('binary',type=Path);p.add_argument('reference',type=Path);p.add_argument('outer');p.add_argument('work',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
 a.work.mkdir();d=run(a.source,a.binary,a.reference,a.outer,a.work);a.receipt.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))

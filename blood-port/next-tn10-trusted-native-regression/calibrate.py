"""Run existing actual native fixture over independent loopback wire observer."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,re,selectors,subprocess,tempfile,time
import wiretap
H=Path(__file__).resolve().parent;P=H.parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('--outer',required=True);a=p.parse_args()
isom=load('isolation',P/'peer-rust-reference-loopback/isolation.py')
prior=load('prior',P/'next-tn10-loopback-authority-regression/verify.py')
assert os.getpid()==1;iso,check=isom.activate(a.outer)
raw=(P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json').read_bytes();assert wiretap.sha(raw)=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
cap=json.loads(raw)
with tempfile.TemporaryDirectory()as d:
 env=isom.isolated_env(Path(d)/'server');srv=subprocess.Popen([str(a.binary),'serve-fixture','normal'],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 sel=selectors.DefaultSelector();sel.register(srv.stdout,selectors.EVENT_READ);buf=b''
 try:
  buf=prior.wait_line(srv,sel,buf,r'READY \d+',10);port=int(re.search(r'READY (\d+)',buf.decode())[1])
  with wiretap.Relay(a.outer,port)as relay:
   child=subprocess.run([str(a.binary),'fixture-client',str(relay.port),cap['configured_genesis'],'5000','1048576'],env=isom.isolated_env(Path(d)/'client'),stdin=subprocess.DEVNULL,capture_output=True,timeout=10)
   assert child.returncode==0 and b'PROOF COMPLETE' in child.stdout,(child.returncode,child.stdout,child.stderr)
   log=prior.finish_server(srv,buf)
   time.sleep(.1)
  records=[q for q in relay.events if q['direction']=='in' and q.get('field')in (64,65)]
  assert len(records)==252 and all(q['wire_sha256']==r['wire_sha256']for q,r in zip(records,cap['frames']))
  out=[q for q in relay.events if q['direction']=='out' and q.get('field')not in (16,17,19,20,50)]
  assert len(out)==1 and out[0]['field']==48 and out[0]['request_id']==71 and out[0]['response_id']==0 and out[0]['raw']==bytes.fromhex('820300b00647')
  assert prior.parse_server_log(log)=={'connections':1,'requests':1} and not relay.inc.errors and not relay.out.errors
  check()
  print(json.dumps({'scope':'actual prior literal-loopback fixture calibration, no public peers or state import','binary_sha256':wiretap.sha(a.binary.read_bytes()),'isolation':iso,'captured_proof_frames_exact':252,'server_log':log,'client_stdout':child.stdout.decode(),'wiretap':relay.report()},indent=2))
 finally:
  sel.close()
  if srv.poll()is None:srv.terminate();srv.wait(timeout=5)

"""Calibrate independent raw-H2 control against prior actual loopback binary."""
import argparse,json,subprocess,tempfile,hashlib,pathlib
import verify as v,isolation as i
p=argparse.ArgumentParser();p.add_argument('prior_client',type=pathlib.Path);p.add_argument('capture',type=pathlib.Path);p.add_argument('--outer',required=True)
a=p.parse_args();isolation=i.activate(a.outer);raw=a.capture.read_bytes();assert hashlib.sha256(raw).hexdigest()=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
point=json.loads(raw)['configured_genesis'];results=[]
with tempfile.TemporaryDirectory()as d:
 for n in (16,1048577):
  with v.listener('127.0.0.1')as ls:
   child=subprocess.Popen([str(a.prior_client),'reference-client','16211',point,'3000','1048576'],env=i.environment(d),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   r=v.raw_refusal(child,ls,n,b'PROOF REFUSED ',True)
  assert r['stdout']==('PROOF REFUSED Timeout\n' if n==16 else 'PROOF REFUSED Handshake\n')
  results.append(r);i.check(a.outer)
assert results[0]['elapsed_ms']-results[1]['elapsed_ms']>1000
print(json.dumps({'scope':'prior independently built literal-loopback Blood connector only; calibrates H2 differential for new opt-in client; no external connection','isolation':isolation,'binary_sha256':hashlib.sha256(a.prior_client.read_bytes()).hexdigest(),'results':results},indent=2))

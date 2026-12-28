"""Actual isolated localhost-only original curl/RPC clients and independent DAA oracle."""
from pathlib import Path as P
import sys,os,json,hashlib,importlib.util,subprocess
cap=P(sys.argv[1]);outer=sys.argv[2];oracle=P(sys.argv[3]);root=cap/'source';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.dont_write_bytecode=True
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
assert os.readlink('/proc/self/ns/net')!=outer
assert {l.split(':')[0].strip() for l in P('/proc/net/dev').read_text().splitlines()[2:]}=={'lo'}
assert os.statvfs(root).f_flag & os.ST_RDONLY
actual=json.loads((cap/'CANDIDATE-BUILD.json').read_bytes())
for k in ('lab','parity'):
 b=cap/(k+'-native');assert os.statvfs(b).f_flag&os.ST_RDONLY and sha(b)==actual[k]['binary_sha256']
iso=load('prior_isolation',root/'blood-port/peer-rust-reference-loopback/isolation.py')
isolation,check=iso.activate(outer)
l=load('prior_lab',root/'blood-port/node-grpc-readonly-loopback/verify_rpc.py')
probe=load('prior_probe',root/'blood-port/peer-grpc-independent-loopback/verify_independent.py')
env=iso.isolated_env(cap/'socket-home')
base=cap/'socket-results';base.mkdir()
new=json.loads(oracle.read_bytes());assert sha(oracle)=='7dc0a8b50519cbb0ec2e5fe31c303eff240025736c864c7f06927317c42295a1'
assert len(new['valid'])==13 and len(new['invalid'])==8
rows=[]
for scope,pkg in [('lab','node-grpc-readonly-loopback'),('parity','node-rpc-genesis-parity')]:
 d=base/scope;d.mkdir();binary=cap/(scope+'-native')
 # Same original independent curl fixture/protocol paths for both native services.
 m=json.loads((root/'blood-port'/pkg/'FIXTURES.json').read_bytes())
 def curl(label,req,ans,status):
  check()
  q=l.curl_case(binary,probe,env,d,label,req,ans,status)
  check()
  # Keep semantic original wire bytes and process result; no private path payload.
  rows.append(dict(service=scope,**q));print('LOCAL_CASE',scope,label,flush=True)
 def streams(label,vs):
  req=b''.join(l.grpc_frame(bytes.fromhex(v['request_hex'])) for v in vs)
  ans=b''.join(l.grpc_frame(bytes.fromhex(v['response_hex'])) for v in vs if v['response_hex'])
  curl(label,req,ans,0)
 assert len(m['pairs'])==(12 if scope=='lab' else 14)
 curl('legacy-exact',b''.join(l.grpc_frame(bytes.fromhex(x['request'])) for x in m['pairs']),b''.join(l.grpc_frame(bytes.fromhex(x['response'])) for x in m['pairs']),0)
 curl('legacy-refusal',l.grpc_frame(bytes.fromhex(m['denied'][0])),b'',12)
 streams('new-daa-13',new['valid'])
 for v in new['invalid']:
  curl(v['label'],l.grpc_frame(bytes.fromhex(v['request_hex'])),b'',v['grpc_status'])
 if scope=='lab':
  # Reproduce original valid/malformed/refusal/budget/idle native client controls
  # plus Grok's separate native client mode dda; independent curl tests above
  # already prove the new cases regardless of internal matching vectors.
  q=subprocess.run([str(binary),'client','127.0.0.1','valid'],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
  assert q.returncode==3 and not q.stdout and not q.stderr
  for mode in ['valid','unsupported','malformed','wrong-path','oversize','budget','idle','daa']:
   check();r=probe.run_case(binary,mode,env);check();rows.append(dict(service=scope,**r))
assert len(rows)==30
check()
out=dict(scope='isolated localhost standalone genesis RPC lab and parity, not configured daemon or current sync',rows=rows,old_lab_exact_replies=12,old_parity_exact_replies=14,independent_daa_responses_per_service=13,independent_daa_malformed_refusals_per_service=8,legacy_forbidden_refusals=2,actual_loopback_only=True,bind_verified=isolation['bind_verified'],public_network=False,current_adoption=False,proof_or_wallet_authority=False)
(cap/'SOCKET-RECEIPT.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print('PASS 30 actual local service cases; exact old replies and DAA independently matched',flush=True)

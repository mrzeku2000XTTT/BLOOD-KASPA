#!/usr/bin/env python3
"""Synthetic read-only preflight negatives before actual peer connection."""
import argparse,hashlib,importlib.util,json,os,select,socket,subprocess,tempfile
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
a=argparse.ArgumentParser()
a.add_argument('--outer-namespace',required=True)
for k in ('requester','isolation','local-prefix','receipt'):a.add_argument('--'+k,type=Path,required=True)
o=a.parse_args()
for k in ('requester','isolation','local_prefix','receipt'):setattr(o,k,getattr(o,k).resolve())
assert __debug__ and os.getpid()==1 and not o.receipt.exists()
assert sha(o.isolation.read_bytes())=='7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c'
spec=importlib.util.spec_from_file_location('iso',o.isolation);iso=importlib.util.module_from_spec(spec);spec.loader.exec_module(iso)
e,check=iso.activate(o.outer_namespace)
local=o.local_prefix.read_bytes();pin=sha(local);assert pin=='cd78fbcb5f17bb74fb460153674c20b37ffa57fabe4a9f49be5ef3aa1883ef5e'
rows=[]
with tempfile.TemporaryDirectory(prefix='bk002-native-preflight-')as td:
 root=Path(td)
 for case,v,expected_rc in [('wrong-source',bytes([local[0]^1])+local[1:],2),
                             ('truncated-source',local[:-1],2),
                             ('unsupported-protocol',local,3)]:
  for protocol in ((10,11) if expected_rc==2 else (12,)):
   home=root/f'{case}-{protocol}';env=iso.isolated_env(home)
   src=home/'local-prefix.bin';src.write_bytes(v)
   before={str(x.relative_to(home)):sha(x.read_bytes()) for x in home.rglob('*') if x.is_file()}
   with socket.socket()as witness:
    witness.bind(('127.0.0.1',0));witness.listen(1);port=witness.getsockname()[1];check()
    r=subprocess.run([str(o.requester),str(port),str(src),'full',str(protocol)],cwd=home,env=env,capture_output=True,timeout=45)
    assert r.returncode==expected_rc,(case,protocol,r.returncode,r.stdout,r.stderr)
    assert b'DYNAMIC ACQUIRED ' not in r.stdout and b'LOCAL PREFIX' not in r.stdout
    assert not select.select([witness],[],[],.2)[0], 'attempted a connection despite failed local preflight'
    assert before=={str(x.relative_to(home)):sha(x.read_bytes()) for x in home.rglob('*') if x.is_file()}
    check()
    if expected_rc==2:assert b'local original archive proof refused' in r.stderr
    rows.append(dict(case=case,protocol=protocol,rc=r.returncode,no_socket_connection=True,owned_files_unchanged=True))
assert len(rows)==5 and sha(o.local_prefix.read_bytes())==pin
o.receipt.write_text(json.dumps(dict(scope='isolated synthetic public archival fixture before any peer dial',binary_sha256=sha(o.requester.read_bytes()),source_sha256=pin,network_loopback_only=True,cases=rows,current_admission=False,public_network=False),indent=2)+'\n')

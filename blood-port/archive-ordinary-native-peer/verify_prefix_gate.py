#!/usr/bin/env python3
"""Three bounded native pre-connect checks, no partner/peer or real chain.

Run only in an empty isolated user/PID/network namespace. No inputs apart
from executable pin and the exact original local KBDLOC01 prefix.
"""
import os,sys,subprocess,hashlib,tempfile,json,argparse
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--binary",type=Path,required=True)
p.add_argument("--sha",required=True)
p.add_argument("--local-prefix",type=Path,required=True)
p.add_argument("--outer",required=True)
a=p.parse_args()
assert __debug__
assert os.readlink('/proc/self/ns/net')!=a.outer
assert [x.split(':',1)[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert not a.binary.is_symlink() and not a.local_prefix.is_symlink()
b=a.binary.resolve();p=a.local_prefix.resolve()
assert hashlib.sha256(b.read_bytes()).hexdigest()==a.sha
raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=="cd78fbcb5f17bb74fb460153674c20b37ffa57fabe4a9f49be5ef3aa1883ef5e"
q=subprocess.run([str(b),'65534',str(p),'full','10'],capture_output=True,timeout=120)
assert q.returncode!=0 and b'LOCAL PREFIX count=212' in q.stdout and b'EVENT send' not in q.stdout
with tempfile.TemporaryDirectory(prefix="bk002-source-refusal-") as t:
 f=Path(t)/"invalid-local.bin";f.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
 z=subprocess.run([str(b),'65534',str(f),'full','10'],capture_output=True,timeout=30)
 assert z.returncode==2 and b'LOCAL PREFIX' not in z.stdout and b'local original archive proof refused' in z.stderr
 z2=subprocess.run([str(b),'65534',str(p),'full','12'],capture_output=True,timeout=5)
 assert z2.returncode==3 and not z2.stdout
print(json.dumps({"scope":"fresh isolated empty network, no peer or application exchange","nativeBinarySha256":hashlib.sha256(b.read_bytes()).hexdigest(),"sourceSha256":hashlib.sha256(raw).hexdigest(),"verifiedPrefixBeforeMissingConnection":True,"alteredOriginalPrefixRefusedBeforeSocket":True,"unsupportedProtocolRefused":True,"applicationSendCount":0,"stateWrite":False},indent=2))

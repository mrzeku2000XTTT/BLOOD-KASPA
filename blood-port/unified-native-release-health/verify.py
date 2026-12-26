#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
D=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=argparse.ArgumentParser()
for n in ('blood','scratch','receipt'):a.add_argument('--'+n,required=True,type=Path)
o=a.parse_args();s=o.scratch.resolve();s.mkdir();tmp=s/'tmp';tmp.mkdir();w=s/'stage'
os.environ.update(TMPDIR=str(tmp),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
for line in (D/'SOURCE-SHA256.txt').read_text().splitlines():h,p=line.split('  ');assert sha(D/p)==h,p
subprocess.run([sys.executable,str(D/'stage.py'),'--stage',str(w)],check=True)
blood=str(o.blood.resolve(strict=True));checks=[]
def step(args):
 r=subprocess.run([blood,'--db',str(s/'db'),*map(str,args)],cwd=w,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300);out=r.stdout.replace(str(s),'<scratch>');assert r.returncode==0,(args,out);print(out.strip(),flush=True);checks.append(dict(command=[str(x).replace(str(s),'<scratch>')for x in args],rc=0,output=out.strip()))
step(['check']);step(['lint'])
for k in ('vm','native'):step(['test','--engine',k,'--timeout','100'])
step(['build','kaspa.unified_readiness.main','--release','-o',s/'reader'])
subprocess.run([sys.executable,str(D/'privacy.py'),'--stage',str(w),'--blood',blood,'--work',str(s/'privacy'),'--receipt',str(s/'privacy.json')],check=True,timeout=300)
run=s/'run';run.mkdir()
subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_release.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--reader',str(s/'reader'),'--work',str(run),'--receipt',str(o.receipt.resolve())],check=True,timeout=120)
d=json.loads(o.receipt.read_text());d.update(compiler='Blood 0.0.22',source_manifest_sha256=sha(D/'SOURCE-SHA256.txt'),staged_manifest_sha256=sha(D/'STAGED-SHA256.txt'),compiler_checks=checks,external_privacy=json.loads((s/'privacy.json').read_text()),source_only=True,raw_capture_distributed=False,opaque_capture_distributed=False)
o.receipt.write_text(json.dumps(d,indent=2)+'\n')

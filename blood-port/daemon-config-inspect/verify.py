#!/usr/bin/env python3
"""Compile and verify the small actual native Blood inspector and exact
original compiled Rust method adapter; original official parser uses
only fatal-sentinel or help/version controls in private isolation."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
D=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=argparse.ArgumentParser()
for n in ('blood','rustc','original','scratch','receipt'):a.add_argument('--'+n,type=Path,required=True)
o=a.parse_args();s=o.scratch.resolve();s.mkdir();tmp=s/'tmp';tmp.mkdir()
os.environ.update(TMPDIR=str(tmp),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
for l in (D/'SOURCE-SHA256.txt').read_text().splitlines():h,p=l.split('  ');assert sha(D/p)==h,p
blood=str(o.blood.resolve(strict=True));checks=[]
def step(args):
 r=subprocess.run([blood,'--db',str(s/'db'),*map(str,args)],cwd=D,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300);out=r.stdout.replace(str(s),'<scratch>');print(out.strip(),flush=True);assert r.returncode==0
 checks.append(dict(command=[str(x).replace(str(s),'<scratch>')for x in args],rc=0,output=out.strip()))
step(['check']);step(['lint'])
for v in ('vm','native'):step(['test','--engine',v,'--timeout','100'])
step(['build','kaspa.daemon_config.main','--release','-o',s/'reader'])
r=s/'reference';subprocess.run([sys.executable,str(D/'reference.py'),'--work',str(r),'--rustc',str(o.rustc.resolve(strict=True))],check=True,timeout=180)
gold=json.loads((D/'RUST-METHOD-REFERENCE.json').read_text());got=json.loads((r/'pins.json').read_text())
for k in ('sources','methods','adapter_sha256','extracted_source_sha256'):assert gold[k]==got[k],k
work=s/'run';work.mkdir()
subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_native.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--reader',str(s/'reader'),'--reference',str(r/'reference'),'--original',str(o.original.resolve(strict=True)),'--work',str(work),'--receipt',str(o.receipt.resolve())],check=True,timeout=180)
z=json.loads(o.receipt.read_text());z.update(compiler='Blood 0.0.22',compiler_checks=checks,source_manifest_sha256=sha(D/'SOURCE-SHA256.txt'),exact_original_method_source=got,source_only=True,raw_capture_distributed=False,opaque_capture_distributed=False)
o.receipt.write_text(json.dumps(z,indent=2)+'\n')

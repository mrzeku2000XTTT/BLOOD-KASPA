#!/usr/bin/env python3
"""Compile native status composer and verify on prior already-authorized
actual archived/current directories. Never starts acquisition or rewrites
state. Existing exact native role executables required."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
D=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 a=argparse.ArgumentParser()
 for n in ('blood','scratch','cold-bin','current-bin','cold-run','cold-receipt','local319','current-prefix','roster','receipt'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();s=o.scratch.resolve();s.mkdir();tmp=s/'tmp';tmp.mkdir();os.environ.update(TMPDIR=str(tmp),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 for l in (D/'SOURCE-SHA256.txt').read_text().splitlines():h,f=l.split('  ');assert sha(D/f)==h,f
 blood=str(o.blood.resolve(strict=True));checks=[]
 def step(args):
  r=subprocess.run([blood,'--db',str(s/'db'),*map(str,args)],cwd=D,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300);out=r.stdout.replace(str(s),'<scratch>');print(out.strip(),flush=True);assert r.returncode==0
  checks.append(dict(command=[str(x).replace(str(s),'<scratch>')for x in args],rc=0,output=out.strip()))
 step(['check']);step(['lint'])
 for k in ('vm','native'):step(['test','--engine',k,'--timeout','100'])
 step(['build','kaspa.unified_readiness.main','--release','-o',s/'reader'])
 subprocess.run([sys.executable,str(D/'privacy.py'),'--blood',blood,'--work',str(s/'privacy'),'--receipt',str(s/'privacy.json')],check=True,timeout=300)
 run=s/'run';run.mkdir();args=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--reader',str(s/'reader'),'--run-root',str(run)]
 for n in ('cold-bin','current-bin','cold-run','cold-receipt','local319','current-prefix','roster','receipt'):args.extend(['--'+n,str(getattr(o,n.replace('-','_')).resolve())])
 subprocess.run(args,check=True,timeout=900)
 d=json.loads(o.receipt.read_text());d.update(compiler='Blood 0.0.22',source_manifest_sha256=sha(D/'SOURCE-SHA256.txt'),compiler_checks=checks,external_privacy=json.loads((s/'privacy.json').read_text()),publication_evidence=dict(source_only=True,raw_capture_distributed=False,opaque_capture_distributed=False,actual_status_reports_inspectable=True))
 o.receipt.write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':main()

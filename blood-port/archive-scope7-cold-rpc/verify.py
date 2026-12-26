#!/usr/bin/env python3
"""Reproduce cold local read only from an actual previously authorized
cold inverse run. No network acquisition or generation from fixture."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys,shutil
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 a=argparse.ArgumentParser()
 for n in ('blood','scratch','prior-run','prior-receipt','supplement','receipt','capture'):a.add_argument('--'+n,type=Path,required=True)
 for n in ('cold-base','rpc-base'):a.add_argument('--'+n,type=Path)
 o=a.parse_args();s=o.scratch.resolve();s.mkdir();tmp=s/'tmp';tmp.mkdir();w=s/'stage'
 os.environ.update(TMPDIR=str(tmp),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 for line in (D/'SOURCE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha(D/n)==h,n
 def py(path,*args):subprocess.run([sys.executable,str(path),*map(str,args)],check=True,timeout=1200)
 cold=o.cold_base
 if cold is None:
  cold=s/'cold';py(P/'archive-scope7-cold-inverse/cold_stage.py','--stage',cold,'--net',s/'cold-net','--smt',s/'cold-smt')
 rpc=o.rpc_base
 if rpc is None:
  mixed=s/'mixed';py(P/'archive-sparse-mixed-admission/stage.py','--stage',mixed,'--net',s/'mixed-net','--smt',s/'mixed-smt')
  old=s/'joint';py(P/'archive-dynamic-joint-replay/stage.py','--stage',old,'--net',s/'rpc-net','--smt',s/'rpc-smt')
  for n in ('archive-dynamic-joint-rpc','archive-dynamic-joint-rpc-body','archive-dynamic-joint-rpc-range','archive-dynamic-joint-rpc-acceptance','archive-dynamic-joint-rpc-stats','archive-dynamic-joint-rpc-populated','archive-dynamic-joint-rpc-lane-proof'):
   next=s/n;py(P/n/'stage.py','--stage',next,'--base',old);old=next
  rpc=s/'mixed-rpc';py(P/'archive-sparse-mixed-rpc/stage.py','--mixed-base',mixed,'--rpc-base',old,'--stage',rpc)
 py(D/'stage.py','--cold-base',cold.resolve(),'--rpc-base',rpc.resolve(),'--stage',w)
 blood=str(o.blood.resolve(strict=True));checks=[]
 def step(args):
  r=subprocess.run([blood,'--db',str(s/'db'),*map(str,args)],cwd=w,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=1200);out=r.stdout.replace(str(s),'<scratch>');print(out.strip(),flush=True);assert r.returncode==0
  checks.append(dict(command=[str(x).replace(str(s),'<scratch>')for x in args],rc=0,output=out.strip()))
 step(['check','dynamic-receiver']);step(['lint','dynamic-receiver'])
 for engine in ('vm','native'):
  for k in ('archival stats','cold receipt pointer'):step(['test','dynamic-receiver','-k',k,'--engine',engine,'--timeout','180'])
 pv=s/'privacy';shutil.copytree(w,pv);py(D/'privacy.py','--workspace',pv,'--db',s/'privacy-db','--blood',blood,'--receipt',s/'privacy.json')
 step(['build','kaspa.archive_dynamic.main','--release','-o',s/'reader'])
 run=s/'run';run.mkdir()
 subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_cold.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--reader',str(s/'reader'),'--prior-run',str(o.prior_run.resolve()),'--prior-receipt',str(o.prior_receipt.resolve()),'--supplement',str(o.supplement.resolve()),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],check=True,timeout=900,cwd=D)
 z=json.loads(o.receipt.read_text());z.update(compiler='Blood 0.0.22',checks=checks,external_privacy=json.loads((s/'privacy.json').read_text()),source_manifest_sha256=sha(D/'SOURCE-SHA256.txt'),staged_manifest_sha256=sha(D/'STAGED-SHA256.txt'))
 z['publication_evidence']['rerun_command']='python verify.py --blood /verified/blood --scratch /private/new --prior-run /private/actual-cold-run --prior-receipt /private/cold-verification.json --supplement /private/local319-archive.bin --receipt /private/verification.json --capture /private/actual-query.json'
 o.receipt.write_text(json.dumps(z,indent=2)+'\n')
if __name__=='__main__':main()

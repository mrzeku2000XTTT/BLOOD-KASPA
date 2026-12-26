#!/usr/bin/env python3
"""Reproduce exact source build and actual 8-connection joint archive lab."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',required=True,type=Path);a.add_argument('--scratch',required=True,type=Path);a.add_argument('--prior-roles',type=Path);a.add_argument('--receipt',required=True,type=Path);a.add_argument('--capture',required=True,type=Path);a.add_argument('--physical-receipt',required=True,type=Path);o=a.parse_args();s=o.scratch.resolve();s.mkdir();w=s/'ws';n=s/'net';m=s/'smt';run=s/'runtime';run.mkdir();inp=s/'companion';blood=str(o.blood.resolve(strict=True));cmd=[blood,'--db',str(s/'db')];checks=[]
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():d,p=l.split('  ');assert sha(H/p)==d,p
 subprocess.run([sys.executable,str(P/'archive-dynamic-admission/generate.py'),'--emit',str(inp)],check=True,timeout=600);subprocess.run([sys.executable,str(H/'oracle.py'),'--check'],check=True,timeout=600)
 subprocess.run([sys.executable,str(H/'stage.py'),'--stage',str(w),'--net',str(n),'--smt',str(m)],check=True,timeout=600)
 def step(args):
  r=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=900);out=(r.stdout+r.stderr).replace(str(s),'<scratch>');print(out.strip(),flush=True);assert r.returncode==0,(args,out);checks.append(dict(command=args,rc=0,output=out.strip()))
 for pkg in ('dynamic-receiver','smt-live-client'):
  step(['check',pkg]);step(['lint',pkg])
 for e in ('vm','native'):step(['test','dynamic-receiver','-k','scope6 selected','--engine',e,'--timeout','180'])
 q=s/'privacy';shutil.copytree(w,q);r=subprocess.run([sys.executable,str(H/'privacy.py'),'--workspace',str(q),'--blood',blood,'--db',str(s/'privacy-db')],check=True,capture_output=True,text=True,timeout=600);print(r.stdout,flush=True);checks.append(dict(command=['external_privacy'],rc=0,output=r.stdout.strip()))
 step(['build','kaspa.archive_dynamic.main','--release','-o',str(s/'requester')]);step(['build','kaspa.archive_live_smt_client.main','--release','-o',str(s/'server')])
 if o.prior_roles:
  prior=o.prior_roles.resolve(strict=True);assert sha(prior/'producer')=='808250e59420ea6e53724a10eb9ff2429885794b0b2779e937baf87940335754'
 else:
  prior=s/'prior';prior.mkdir();subprocess.run([sys.executable,str(P/'archive-live-smt-ibd-state-loopback/generate.py'),'--emit',str(prior/'input')],check=True,timeout=1200);subprocess.run([sys.executable,str(P/'archive-live-dynamic-receiver/generate.py'),'--emit',str(prior/'plans')],check=True,timeout=600);step(['build','kaspa.archive_smt_full_server.main','--release','-o',str(prior/'producer')])
 subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(H/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--producer',str(prior/'producer'),'--server',str(s/'server'),'--requester',str(s/'requester'),'--inputs',str(prior/'input'),'--plans',str(prior/'plans'),'--supplement',str(inp/'local319-archive.bin'),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=H,check=True,timeout=1500)
 subprocess.run([sys.executable,str(H/'verify_physical.py'),'--prefix',str(run/'dynamic-joint/joint'),'--out',str(o.physical_receipt.resolve())],check=True,timeout=600)
 z=json.loads(o.receipt.read_text());z.update(compiler='Blood 0.0.22',checks=checks,source_manifest_sha256=sha(H/'SOURCE-SHA256.txt'),staged_manifest_sha256=sha(H/'STAGED-SHA256.txt'),physical_receipt_sha256=sha(o.physical_receipt));o.receipt.write_text(json.dumps(z,indent=2)+'\n')
if __name__=='__main__':main()

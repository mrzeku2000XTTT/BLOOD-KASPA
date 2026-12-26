#!/usr/bin/env python3
"""Source-only reproducible build, optional exact prior native roles reuse,
actual combined native isolated dynamic acquisition and archive gate."""
from pathlib import Path
import argparse,hashlib,os,subprocess,sys,shutil,json
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',required=True,type=Path);a.add_argument('--scratch',required=True,type=Path);a.add_argument('--prior-roles',type=Path);a.add_argument('--receipt',required=True,type=Path);a.add_argument('--capture',required=True,type=Path);o=a.parse_args();s=o.scratch.resolve();s.mkdir();w=s/'ws';net=s/'net';smt=s/'smt';inp=s/'source';run=s/'runtime';run.mkdir();blood=str(o.blood.resolve(strict=True));cmd=[blood,'--db',str(s/'db')];checks=[]
 for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():d,f=line.split('  ');assert sha(H/f)==d,f
 subprocess.run([sys.executable,str(H/'generate.py'),'--emit',str(inp)],check=True,timeout=600)
 subprocess.run([sys.executable,str(H/'stage.py'),'--stage',str(w),'--net',str(net),'--smt',str(smt)],check=True,timeout=600)
 def step(args):
  r=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=900);out=(r.stdout+r.stderr).replace(str(s),'<scratch>');print(out.strip(),flush=True);assert r.returncode==0,(args,out);checks.append(dict(command=args,rc=0,output=out.strip()))
 step(['check','dynamic-receiver']);step(['lint','dynamic-receiver'])
 for e in ('vm','native'):step(['test','dynamic-receiver','-k','archive post-receive','--engine',e,'--timeout','180'])
 q=s/'privacy';shutil.copytree(w,q);r=subprocess.run([sys.executable,str(H/'privacy.py'),'--workspace',str(q),'--blood',blood,'--db',str(s/'privacy-db')],check=True,capture_output=True,text=True,timeout=600);print(r.stdout,flush=True);checks.append(dict(command=['external_privacy'],rc=0,output=r.stdout.strip()))
 step(['build','kaspa.archive_dynamic.main','--release','-o',str(s/'requester')])
 if o.prior_roles:
  prior=o.prior_roles.resolve(strict=True);assert sha(prior/'producer')=='808250e59420ea6e53724a10eb9ff2429885794b0b2779e937baf87940335754' and sha(prior/'server')=='8466a31caee0e04976c354511fe2f82600912d70143663a51f5f309e20910b29'
 else:
  prior=s/'prior';prior.mkdir();subprocess.run([sys.executable,str(P/'archive-live-smt-ibd-state-loopback/generate.py'),'--emit',str(prior/'input')],check=True,timeout=1200);subprocess.run([sys.executable,str(P/'archive-live-dynamic-receiver/generate.py'),'--emit',str(prior/'plans')],check=True,timeout=600)
  for role,target in [('producer','kaspa.archive_smt_full_server.main'),('server','kaspa.archive_live_smt_client.main')]:step(['build',target,'--release','-o',str(prior/role)])
 subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(H/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--producer',str(prior/'producer'),'--server',str(prior/'server'),'--requester',str(s/'requester'),'--inputs',str(prior/'input'),'--plans',str(prior/'plans'),'--supplement',str(inp/'local319-archive.bin'),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=H,check=True,timeout=1200)
 z=json.loads(o.receipt.read_text());z.update(compiler='Blood 0.0.22',checks=checks,source_manifest_sha256=sha(H/'SOURCE-SHA256.txt'),staged_manifest_sha256=sha(H/'STAGED-SHA256.txt'));o.receipt.write_text(json.dumps(z,indent=2)+'\n')
if __name__=='__main__':main()

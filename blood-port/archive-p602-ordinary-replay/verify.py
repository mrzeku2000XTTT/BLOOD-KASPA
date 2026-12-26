#!/usr/bin/env python3
"""Reproducible source-only build and actual isolated native witness checks."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--blood',required=True,type=Path);p.add_argument('--scratch',required=True,type=Path);p.add_argument('--multi-input',type=Path);p.add_argument('--receipt',required=True,type=Path);p.add_argument('--capture',required=True,type=Path);o=p.parse_args();s=o.scratch.resolve();s.mkdir();w=s/'ws';n=s/'net';m=s/'smt';b=s/'p602';i=s/'input';pi=s/'prior-input';run=s/'run';run.mkdir()
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,f=l.split('  ');assert sha(H/f)==d,(f,sha(H/f))
 subprocess.run([sys.executable,str(H/'generate.py'),'--emit',str(i)],check=True,timeout=600)
 cmd=[sys.executable,str(P/'archive-p602-proof-state-loopback/generate.py'),'--emit',str(pi)];
 if o.multi_input:cmd+=['--multi-input',str(o.multi_input)]
 subprocess.run(cmd,check=True,timeout=1200)
 for f in ('archive.bin','smt-context.bin','producer.bin'):shutil.copyfile(pi/f,i/f)
 subprocess.run([sys.executable,str(H/'stage.py'),'--stage',str(w),'--network-stage',str(n),'--smt-stage',str(m),'--p602-stage',str(b)],check=True,timeout=600)
 blood=str(o.blood.resolve(strict=True));cmd=[blood,'--db',str(s/'db')];checks=[]
 def step(args):
  r=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(r.stdout+r.stderr).replace(str(s),'<scratch>');print(out.strip(),flush=True);assert r.returncode==0,(args,out);checks.append(dict(command=args,rc=0,output=out.strip()))
 for n in ('p602-client','p602-server','p602-ordinary','p602-join'):
  step(['check',n]);step(['lint',n])
 for n in ('p602-ordinary','p602-join'):
  for engine in ('vm','native'):step(['test',n,'--engine',engine,'--timeout','180'])
 q=s/'privacy';shutil.copytree(w,q);r=subprocess.run([sys.executable,str(H/'verify_privacy.py'),'--workspace',str(q),'--blood',blood,'--db',str(s/'privacy-db')],check=True,capture_output=True,text=True,timeout=600);print(r.stdout,flush=True);checks.append(dict(command=['external_privacy'],rc=0,output=r.stdout.strip()))
 for n in ('client','server'):
  step(['build','kaspa.archive_p602_'+n+'.main','--release','-o',str(s/n)])
 subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(H/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--server',str(s/'server'),'--client',str(s/'client'),'--inputs',str(i),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=H,check=True,timeout=900)
 data=json.loads(o.receipt.read_text());data.update(compiler='Blood 0.0.22',checks=checks,source_manifest_sha256=sha(H/'SOURCE-SHA256.txt'),staged_manifest_sha256=sha(H/'STAGED-SHA256.txt'),fixture_manifest_sha256=sha(H/'FIXTURES.json'));o.receipt.write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()

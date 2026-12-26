#!/usr/bin/env python3
"""Reproduce source-only new client and independent frozen prior producer/input.
The separate archive-p602-durable-oracle harness exercises the actual processes."""
from pathlib import Path
import argparse,hashlib,os,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--blood',required=True,type=Path);p.add_argument('--scratch',required=True,type=Path);p.add_argument('--prior-server',type=Path);p.add_argument('--multi-input',type=Path);o=p.parse_args();s=o.scratch.resolve();s.mkdir();w=s/'ws';n=s/'net';m=s/'smt';b=s/'p602';i=s/'input';pi=s/'prior-input';blood=str(o.blood.resolve(strict=True))
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():d,f=l.split('  ');assert sha(H/f)==d,(f,sha(H/f))
 prev=P/'archive-p602-ordinary-replay';subprocess.run([sys.executable,str(prev/'generate.py'),'--emit',str(i)],check=True,timeout=600)
 cmd=[sys.executable,str(P/'archive-p602-proof-state-loopback/generate.py'),'--emit',str(pi)]
 if o.multi_input:cmd+=['--multi-input',str(o.multi_input)]
 subprocess.run(cmd,check=True,timeout=1200)
 for f in ('archive.bin','smt-context.bin','producer.bin'):shutil.copyfile(pi/f,i/f)
 def stage(script,paths):
  args=[sys.executable,str(script)];
  for k,x in zip(('stage','network-stage','smt-stage','p602-stage'),paths):args+=['--'+k,str(x)]
  subprocess.run(args,check=True,timeout=600)
 stage(H/'stage.py',(w,n,m,b));cmd=[blood,'--db',str(s/'db')]
 for n in ('p602-client','shards'):
  for k in ('check','lint'):subprocess.run(cmd+[k,n],cwd=w,check=True,timeout=300)
 for engine in ('vm','native'):subprocess.run(cmd+['test','shards','-k','p602 scope5','--engine',engine,'--timeout','180'],cwd=w,check=True,timeout=600)
 rogue=s/'privacy';shutil.copytree(w,rogue);subprocess.run([sys.executable,str(H/'privacy.py'),'--workspace',str(rogue),'--db',str(s/'privacy-db'),'--blood',blood],check=True,timeout=600)
 subprocess.run(cmd+['build','kaspa.archive_p602_client.main','--release','-o',str(s/'client')],cwd=w,check=True,timeout=600)
 # The counterpart is the exact independent prior frozen producer. It is not
 # rebuilt with the new state writer or embedded response fixtures in consumer.
 if o.prior_server:
  assert sha(o.prior_server)=='eb9ab9cb8f97551050b6477ffcaf4f1c53f3630a8aa24a534ea4f2d349dce26a';shutil.copyfile(o.prior_server,s/'server');(s/'server').chmod(0o755)
 else:
  pw=s/'prior-ws';stage(prev/'stage.py',(pw,s/'prior-net',s/'prior-smt',s/'prior-p602'))
  subprocess.run([blood,'--db',str(s/'producer-db'),'build','kaspa.archive_p602_server.main','--release','-o',str(s/'server')],cwd=pw,check=True,timeout=600)
 print('Verified source stage and native binaries in selected scratch. No execution outside private harness.')
if __name__=='__main__':main()

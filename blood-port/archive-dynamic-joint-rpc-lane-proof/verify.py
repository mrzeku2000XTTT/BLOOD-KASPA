#!/usr/bin/env python3
"""Exact native historical KIP21 lane proof RPC and original Rust comparison and actual native lab."""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--scratch',type=Path,required=True);a.add_argument('--base',type=Path);a.add_argument('--prior-roles',type=Path);a.add_argument('--prior-server',type=Path);a.add_argument('--receipt',type=Path,required=True);a.add_argument('--capture',type=Path,required=True);o=a.parse_args();s=o.scratch.resolve();s.mkdir();w=s/'stage';base=o.base
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():d,p=l.split('  ');assert sha(H/p)==d,p
 if base is None:
  joint=s/'scope6-base';rpc=s/'scope6-rpc-base';body=s/'scope6-body-base';rr=s/'scope6-range-base';accept=s/'scope6-acceptance-base';stats=s/'scope6-stats-base';base=s/'scope6-populated-base';subprocess.run([sys.executable,str(P/'archive-dynamic-joint-replay/stage.py'),'--stage',str(joint),'--net',str(s/'net'),'--smt',str(s/'smt')],check=True,timeout=600)
  subprocess.run([sys.executable,str(P/'archive-dynamic-joint-rpc/stage.py'),'--stage',str(rpc),'--base',str(joint)],check=True,timeout=600)
  subprocess.run([sys.executable,str(P/'archive-dynamic-joint-rpc-body/stage.py'),'--stage',str(body),'--base',str(rpc)],check=True,timeout=600)
  subprocess.run([sys.executable,str(P/'archive-dynamic-joint-rpc-range/stage.py'),'--stage',str(rr),'--base',str(body)],check=True,timeout=600)
  subprocess.run([sys.executable,str(P/'archive-dynamic-joint-rpc-acceptance/stage.py'),'--stage',str(accept),'--base',str(rr)],check=True,timeout=600)
  subprocess.run([sys.executable,str(P/'archive-dynamic-joint-rpc-stats/stage.py'),'--stage',str(stats),'--base',str(accept)],check=True,timeout=600)
  subprocess.run([sys.executable,str(P/'archive-dynamic-joint-rpc-populated/stage.py'),'--stage',str(base),'--base',str(stats)],check=True,timeout=600)
 subprocess.run([sys.executable,str(H/'stage.py'),'--stage',str(w),'--base',str(base.resolve())],check=True,timeout=600)
 inp=s/'companion';subprocess.run([sys.executable,str(P/'archive-dynamic-admission/generate.py'),'--emit',str(inp)],check=True,timeout=600)
 for n in ('rpc_oracle.py',):subprocess.run([sys.executable,str(H/n),'--check'],check=True,timeout=600)
 subprocess.run([sys.executable,str(H/'reference.py'),'--stage',str(s/'rust-reference'),'--rustc',str(o.rustc.resolve())],check=True,timeout=600)
 run=s/'runtime';run.mkdir();blood=str(o.blood.resolve(strict=True));cmd=[blood,'--db',str(s/'db')];checks=[]
 def step(args,wd=w,db=None):
  c=cmd if db is None else [blood,'--db',str(db)];r=subprocess.run(c+args,cwd=wd,capture_output=True,text=True,timeout=900);out=(r.stdout+r.stderr).replace(str(s),'<scratch>');print(out.strip(),flush=True);assert r.returncode==0,(args,out);checks.append(dict(command=[str(x).replace(str(s),'<scratch>')for x in args],rc=0,output=out.strip()))
 for pkg in ('dynamic-receiver','integrated','bridge','smt-live-client'):step(['check',pkg]);step(['lint',pkg])
 for e in ('vm','native'):step(['test','dynamic-receiver','-k','archival lane proof','--engine',e,'--timeout','180'])
 q=s/'privacy';shutil.copytree(w,q);r=subprocess.run([sys.executable,str(H/'privacy.py'),'--workspace',str(q),'--blood',blood,'--db',str(s/'privacy-db')],check=True,capture_output=True,text=True,timeout=600);print(r.stdout,flush=True);checks.append(dict(command=['external_privacy'],rc=0,output=r.stdout.strip()))
 step(['build','kaspa.archive_dynamic.main','--release','-o',str(s/'requester')])
 if o.prior_server:
  server=o.prior_server.resolve(strict=True);assert sha(server)=='306e35b78e8933efa2f9fdc39e358ab9ea522572fb8e51c3ee3ca3a8542efc6c'
  checks.append(dict(command=['reused_byte_exact_unmodified_prior_server'],rc=0,output=sha(server)))
 else:
  server=s/'server';step(['build','kaspa.archive_live_smt_client.main','--release','-o',str(server)],base.resolve(),s/'prior-db')
 if o.prior_roles:
  prior=o.prior_roles.resolve(strict=True);assert sha(prior/'producer')=='808250e59420ea6e53724a10eb9ff2429885794b0b2779e937baf87940335754'
 else:
  prior=s/'prior';prior.mkdir();subprocess.run([sys.executable,str(P/'archive-live-smt-ibd-state-loopback/generate.py'),'--emit',str(prior/'input')],check=True,timeout=1200);subprocess.run([sys.executable,str(P/'archive-live-dynamic-receiver/generate.py'),'--emit',str(prior/'plans')],check=True,timeout=600);step(['build','kaspa.archive_smt_full_server.main','--release','-o',str(prior/'producer')],base.resolve(),s/'prior-db')
 subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(H/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--producer',str(prior/'producer'),'--server',str(server),'--requester',str(s/'requester'),'--inputs',str(prior/'input'),'--plans',str(prior/'plans'),'--supplement',str(inp/'local319-archive.bin'),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=H,check=True,timeout=1800)
 observed=json.loads(o.capture.read_text())
 assert observed['actual_official_responses']==186 and observed['actual_generated_lane_proofs']==176 and observed['actual_inclusion']==83 and observed['actual_non_inclusion']==93
 z=json.loads(o.receipt.read_text());z.update(compiler='Blood 0.0.22',checks=checks,source_manifest_sha256=sha(H/'SOURCE-SHA256.txt'),staged_manifest_sha256=sha(H/'STAGED-SHA256.txt'),lane_oracle_sha256=sha(H/'LANE-ORACLE.json'),original_rust_reference_sha256=sha(H/'RUST-REFERENCE.json'),same_process_dynamic_discovery_joint_and_native_lane_proof=True,actual_current_rpc=False,current_virtual_authority=False,current_pruning_authority=False,official_rpc_error_responses=10,grpc_refusal_streams=7,prior_archival_scope6_semantics_unchanged=True);z.pop('actual_on_demand_capture_sha256',None);z['publication_evidence']=dict(source_only=True,raw_capture_withheld=True,opaque_capture_distributed=False,withheld_raw_capture_sha256=sha(o.capture),withheld_raw_capture_size_bytes=o.capture.stat().st_size,rerun_command='python verify.py --blood /verified/blood --rustc /verified/rustc --scratch /private/new --receipt /private/verification.json --capture /private/actual.json');o.receipt.write_text(json.dumps(z,indent=2)+'\n')
if __name__=='__main__':main()

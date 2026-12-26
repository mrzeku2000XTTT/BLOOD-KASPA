#!/usr/bin/env python3
"""Native reproducibility runner. Exact original source, no new published
capture. Existing private verified roles optionally reused by exact SHA."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 a=argparse.ArgumentParser()
 for n in ('blood','scratch','receipt','capture'):a.add_argument('--'+n,type=Path,required=True)
 for n in ('mixed-base','rpc-base','prior-roles','prior-peers'):a.add_argument('--'+n,type=Path)
 o=a.parse_args();s=o.scratch.resolve();s.mkdir();w=s/'stage';tmp=s/'tmp';tmp.mkdir()
 os.environ.update(TMPDIR=str(tmp),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 for line in (D/'SOURCE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha(D/n)==h,n
 def py(path,*args):subprocess.run([sys.executable,str(path),*[str(v)for v in args]],check=True,timeout=1200)
 mixed=o.mixed_base
 if mixed is None:
  mixed=s/'mixed';py(P/'archive-sparse-mixed-admission/stage.py','--stage',mixed,'--net',s/'mixed-net','--smt',s/'mixed-smt')
 rpc=o.rpc_base
 if rpc is None:
  joint=s/'scope6-joint';py(P/'archive-dynamic-joint-replay/stage.py','--stage',joint,'--net',s/'rpc-net','--smt',s/'rpc-smt')
  rpc=joint
  for name in ('archive-dynamic-joint-rpc','archive-dynamic-joint-rpc-body','archive-dynamic-joint-rpc-range','archive-dynamic-joint-rpc-acceptance','archive-dynamic-joint-rpc-stats','archive-dynamic-joint-rpc-populated','archive-dynamic-joint-rpc-lane-proof'):
   next=s/name;py(P/name/'stage.py','--stage',next,'--base',rpc);rpc=next
 py(D/'stage.py','--mixed-base',mixed.resolve(),'--rpc-base',rpc.resolve(),'--stage',w)
 py(D/'rpc_oracle.py')
 inp=s/'companion';py(P/'archive-dynamic-admission/generate.py','--emit',inp)
 blood=str(o.blood.resolve(strict=True));checks=[]
 def step(args,wd=w,db=None):
  r=subprocess.run([blood,'--db',str(db or s/'db'),*map(str,args)],cwd=wd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=1200)
  out=r.stdout.replace(str(s),'<scratch>');print(out.strip(),flush=True);assert r.returncode==0,(args,out)
  checks.append(dict(command=[str(x).replace(str(s),'<scratch>')for x in args],rc=0,output=out.strip()))
 for pkg in ('dynamic-receiver','integrated','bridge'):step(['check',pkg]);step(['lint',pkg])
 for engine in ('vm','native'):step(['test','dynamic-receiver','-k','archival lane proof','--engine',engine,'--timeout','180'])
 pv=s/'privacy';shutil.copytree(w,pv);py(D/'privacy.py','--workspace',pv,'--blood',blood,'--db',s/'privacy-db','--receipt',s/'privacy.json')
 step(['build','kaspa.archive_dynamic.main','--release','-o',s/'requester'])
 if o.prior_peers:
  peers=o.prior_peers.resolve(strict=True);assert sha(peers/'server')=='31a71b2fb18c0c63c2005eafe3f041cf5d8fcafd8b919904cff2f562d4ad57fd' and sha(peers/'discovery')=='fd3254a0eae1f8b4603d39effd17f878aa9f5ac18c9e118b526132eccb609f39'
 else:
  peers=s/'peers';peers.mkdir()
  step(['build','kaspa.peer_addresses.main','--release','-o',peers/'discovery'],mixed.resolve(),s/'prior-db')
  step(['build','kaspa.archive_live_smt_client.main','--release','-o',peers/'server'],mixed.resolve(),s/'prior-db')
 if o.prior_roles:
  roles=o.prior_roles.resolve(strict=True);assert sha(roles/'producer')=='808250e59420ea6e53724a10eb9ff2429885794b0b2779e937baf87940335754'
 else:
  roles=s/'roles';roles.mkdir();py(P/'archive-live-smt-ibd-state-loopback/generate.py','--emit',roles/'input');py(P/'archive-live-dynamic-reconnect/generate.py','--emit',roles/'plans')
  step(['build','kaspa.archive_smt_full_server.main','--release','-o',roles/'producer'],mixed.resolve(),s/'prior-db')
 # Verify new receiver doesn't encode the captured remote response or original
 # P2P consumer payload in its executable or local prefix. No opaque new input.
 py(P/'archive-live-dynamic-reconnect/check_absence.py','--producer',roles/'producer','--server',peers/'server','--requester',s/'requester','--inputs',roles/'input','--local',roles/'plans/local-prefix.bin')
 run=s/'run';run.mkdir()
 subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--producer',str(roles/'producer'),'--server',str(peers/'server'),'--requester',str(s/'requester'),'--discovery',str(peers/'discovery'),'--inputs',str(roles/'input'),'--plans',str(roles/'plans'),'--supplement',str(inp/'local319-archive.bin'),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],check=True,timeout=1800,cwd=D)
 z=json.loads(o.receipt.read_text());q=z['mixed_rpc'];assert len(q['queries'])==14 and sum(x['responses']for x in q['queries'])==21 and q['actual_lane_proofs']==5
 z.update(compiler='Blood 0.0.22',checks=checks,privacy=json.loads((s/'privacy.json').read_text()),source_manifest_sha256=sha(D/'SOURCE-SHA256.txt'),staged_manifest_sha256=sha(D/'STAGED-SHA256.txt'),current_admission=False,active_current_state_write=False,actual_current_rpc=False)
 z['publication_evidence']=dict(source_only=True,raw_capture_withheld=True,opaque_capture_distributed=False,withheld_capture_sha256=sha(o.capture),withheld_capture_size_bytes=o.capture.stat().st_size,rerun_command='python verify.py --blood /verified/blood --scratch /private/new --receipt /private/verification.json --capture /private/actual.json')
 o.receipt.write_text(json.dumps(z,indent=2)+'\n')
if __name__=='__main__':main()

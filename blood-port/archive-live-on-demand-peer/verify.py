#!/usr/bin/env python3
from pathlib import Path
import argparse,sys,os,subprocess,json,hashlib,tempfile,shutil
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True;import stage
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--receipt',type=Path);a.add_argument('--capture',type=Path);a.add_argument('--retain-runtime',type=Path);o=a.parse_args();stage.sources(o.write_pins)
 with tempfile.TemporaryDirectory(prefix='live-on-demand-') as scratch:
  t=Path(scratch);root=t/'ws';net=t/'net';smt=t/'smt';root.mkdir();net.mkdir();smt.mkdir();inp=t/'input';plans=t/'plans'
  subprocess.run([sys.executable,str(P/'archive-live-smt-ibd-state-loopback/generate.py'),'--emit',str(inp)],check=True,timeout=1200);subprocess.run([sys.executable,str(D/'generate.py'),'--emit',str(plans)],check=True,timeout=300);stage.stage(root,net,smt,o.write_pins)
  cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def check(step):
   r=subprocess.run(cmd+step,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=420);out=r.stdout.replace(str(root),'<temporary-test-workspace>').replace(str(t),'<temporary-test-workspace>');print(out.strip(),flush=True);assert r.returncode==0,step;checks.append(dict(command=step,rc=r.returncode,output=out.strip()))
  for n in ('complete','scaled','on-demand-wire','on-demand-client','smt-live-client','smt-live-server'):check(['check',n]);check(['lint',n])
  rogue=root/'rogue';rogue.mkdir();w=root/'workspace.blood';old=w.read_text();w.write_text(old.replace('"on-demand-wire"','"on-demand-wire","rogue"'))
  (rogue/'package.blood').write_text('Package{name:"archive_on_demand_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]}]}\n')
  probes=[('sealed_view_rows','namespace external.forgery\npub fn fake(mut v:kaspa.archive_complete.ArchivePeerView){v.rows=[]}\n','sealed_field_write'),('sealed_service_history','namespace external.forgery\npub fn fake(v:kaspa.archive_complete.ArchivePeerService)->kaspa.archive_complete.Complete{v.complete.clone()}\n','sealed_field_read')]
  for label,code,needle in probes:
   (rogue/'probe.blood').write_text(code);r=subprocess.run(cmd+['check','rogue'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180);out=r.stdout.replace(str(root),'<temporary-test-workspace>').replace(str(t),'<temporary-test-workspace>');assert r.returncode!=0 and needle in out,(label,out);checks.append(dict(command=['external_privacy',label],rc=r.returncode,expected_denial=needle,output=out.strip()));print('external privacy refused',label,flush=True)
  w.write_text(old);shutil.rmtree(rogue)
  for n in ('on-demand-wire','on-demand-client','complete'):check(['test',n,'--engine','vm','--timeout','180'])
  if not o.native:return
  for n in ('on-demand-wire','on-demand-client','complete'):check(['test',n,'--engine','native','--release','--timeout','300'])
  producer=t/'producer';server=t/'server';requester=t/'requester'
  for target,b in [('kaspa.archive_smt_full_server.main',producer),('kaspa.archive_live_smt_client.main',server),('kaspa.archive_on_demand_requester.main',requester)]:subprocess.run(cmd+['build',target,'--release','-o',str(b)],cwd=root,check=True,timeout=900)
  prior=json.loads((P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());remote=[bytes.fromhex(x['wire_hex'])for x in prior['events']if x['direction']=='recv'and x['field']in (25,51,57,66,60,61)];assert len(remote)==171
  j=json.loads((D/'FIXTURES.json').read_text());extra=[bytes.fromhex(x['wire_hex'])for x in j['cases'][0]['events']if x['direction']=='recv'and x['field']in (2,41)];assert len(extra)==10
  excluded=[producer.read_bytes(),server.read_bytes(),requester.read_bytes()]+[(inp/n).read_bytes()for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')]+[x.read_bytes()for x in sorted(plans.glob('*.plan'))]
  for b in remote+extra:assert all(b not in x and b.hex().encode() not in x for x in excluded),'full received response embedded in native roles/inputs'
  assert o.receipt and o.capture and o.retain_runtime;o.retain_runtime.mkdir();run=o.retain_runtime.resolve()
  try:
   subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--producer',str(producer),'--server',str(server),'--requester',str(requester),'--inputs',str(inp),'--plans',str(plans),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=D,check=True,timeout=1200)
  except subprocess.CalledProcessError:
   retry=run.parent/'failed-runtime-build';retry.mkdir();[shutil.copy2(x,retry/x.name)for x in (producer,server,requester)];shutil.copytree(inp,retry/'input');shutil.copytree(plans,retry/'plans');(retry/'checks.json').write_text(json.dumps(checks));raise
  r=json.loads(o.receipt.read_text());r.update(compiler='blood 0.0.22 (#22a8a91f, store vintage #97d9c993)',checks=checks,source_manifest_sha256=sha((D/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((D/'STAGED-SHA256.txt').read_bytes()),checked_absent_prior_remote_envelopes=len(remote),checked_absent_on_demand_response_envelopes=len(extra));o.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

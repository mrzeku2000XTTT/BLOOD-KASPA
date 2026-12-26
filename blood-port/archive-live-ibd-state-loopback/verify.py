#!/usr/bin/env python3
from pathlib import Path
import argparse,sys,os,subprocess,json,hashlib,tempfile
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True;import stage
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--receipt',type=Path);a.add_argument('--capture',type=Path);a.add_argument('--retain-runtime',type=Path);o=a.parse_args();stage.sources(o.write_pins)
 with tempfile.TemporaryDirectory(prefix='live-archive-state-') as scratch:
  t=Path(scratch);root=t/'ws';net=t/'net';root.mkdir();net.mkdir();inp=t/'input';subprocess.run([sys.executable,str(D/'generate.py'),'--emit',str(inp)],check=True,timeout=1200);stage.stage(root,net,o.write_pins)
  cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def verify(step,where=root):
   r=subprocess.run(cmd+step,cwd=where,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=420);out=r.stdout.replace(str(root),'<temporary-test-workspace>').replace(str(t),'<temporary-test-workspace>');print(out.strip(),flush=True);assert r.returncode==0,step;checks.append(dict(command=step,rc=r.returncode,output=out.strip()))
  for n in ('live-client','complete','live-wire'):verify(['check',n]);verify(['lint',n])
  # Positive wrapper requires inaccessible sealed live wire Review, not raw-only caller assertion.
  rogue=root/'rogue';rogue.mkdir();w=root/'workspace.blood';old=w.read_text();w.write_text(old.replace('"live-client"','"live-client","rogue"'))
  (rogue/'package.blood').write_text('Package{name:"live_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_archive_complete_ibd"},Dep{name:"kaspa_archive_pruning_bundle"},Dep{name:"kaspa_archive_ibd_wire"}]}\n')
  probes=[('forge_live_review','namespace external.forgery\npub fn fake(r:kaspa.archive_complete_ibd.Report,p:kaspa.archive_pruning_bundle.Review,o:kaspa.archive_ibd_wire.Review)->kaspa.archive_complete_ibd.Review{kaspa.archive_complete_ibd.Review{report:r,pruning:p,ordinary:o,ordinary_frames:[]}}\n','privacy_violation'),('sealed_live_anchor','namespace external.forgery\npub fn fake(p:kaspa.archive_complete_ibd.Prepared)->kaspa.archive_complete_ibd.AnchorReport{p.anchor.clone()}\n','sealed_field_read')]
  for label,code,needle in probes:
   (rogue/'probe.blood').write_text(code);r=subprocess.run(cmd+['check','rogue'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180);out=r.stdout.replace(str(root),'<temporary-test-workspace>').replace(str(t),'<temporary-test-workspace>');assert r.returncode!=0 and needle in out,(label,out);checks.append(dict(command=['external_privacy',label],rc=r.returncode,expected_denial=needle,output=out.strip()));print('external privacy refused',label,flush=True)
  w.write_text(old);__import__('shutil').rmtree(rogue)
  for n in ('live-wire','complete'):verify(['test',n,'--engine','vm','--timeout','180'])
  if not o.native:return
  for n in ('live-wire','complete'):verify(['test',n,'--engine','native','--release','--timeout','300'])
  server=t/'server';client=t/'client'
  # Build exact previous frozen producer in its own independent staged graph;
  # client links existing consensus and durable state engine into same native process.
  subprocess.run([str(o.blood.resolve(strict=True)),'--db',str(t/'net-db'),'build','kaspa.archive_complete_server.main','--release','-o',str(server)],cwd=net,check=True,timeout=600)
  subprocess.run(cmd+['build','kaspa.archive_live_client.main','--release','-o',str(client)],cwd=root,check=True,timeout=900)
  # Complete significant remotely received envelopes do not exist in either
  # executable (raw/hex) or in ANY consumer-local input, including complement.
  d=json.loads((P/'archive-complete-ibd-loopback/ACTUAL-COMPLETE-IBD.json').read_text())
  remote=[bytes.fromhex(x['wire_hex'])for x in d['events'] if x['direction']=='recv' and x['field'] in (25,51,57,66)]
  assert len(remote)==169
  excluded=[server.read_bytes(),client.read_bytes()]+[(inp/n).read_bytes() for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')]
  for b in remote:assert all(b not in x and b.hex().encode() not in x for x in excluded),'remote original response embedded'
  assert o.receipt and o.capture and o.retain_runtime
  o.retain_runtime.mkdir();run=o.retain_runtime.resolve()
  subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--server',str(server),'--client',str(client),'--inputs',str(inp),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=D,check=True,timeout=1800)
  r=json.loads(o.receipt.read_text());r.update(compiler='blood 0.0.22 (#22a8a91f, store vintage #97d9c993)',checks=checks,source_manifest_sha256=sha((D/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((D/'STAGED-SHA256.txt').read_bytes()),checked_absent_received_envelopes=len(remote),compiled_roles_and_all_consumer_inputs_exclude_raw_or_hex_complete_received_trusted_utxo_ordinary_envelopes=True);o.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

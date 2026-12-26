#!/usr/bin/env python3
from pathlib import Path
import sys,os,subprocess,json,argparse,hashlib,tempfile,runpy,shutil
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True;import stage
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--stage-only',type=Path);a.add_argument('--receipt',type=Path);a.add_argument('--capture',type=Path);o=a.parse_args();stage.sources(o.write_pins)
 if o.stage_only:o.stage_only.mkdir();stage.stage(o.stage_only,o.write_pins);return
 with tempfile.TemporaryDirectory(prefix='archive-complete-ibd-') as tmp:
  t=Path(tmp);root=t/'ws';root.mkdir();inp=t/'input';subprocess.run([sys.executable,str(D/'generate.py'),'--emit',str(inp)],check=True,timeout=780);stage.stage(root,o.write_pins)
  cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def verify(step):
   r=subprocess.run(cmd+step,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=360);out=r.stdout.replace(str(root),'<temporary-test-workspace>').replace(str(t),'<temporary-test-workspace>');print(out.strip(),flush=True);assert r.returncode==0,step;checks.append(dict(command=step,rc=r.returncode,output=out.strip()))
  for n in ('common','server','client'):verify(['check',n]);verify(['lint',n])
  rogue=root/'rogue';rogue.mkdir();w=root/'workspace.blood';old=w.read_text();w.write_text(old.replace('"common"','"common","rogue"'))
  (rogue/'package.blood').write_text('Package{name:"complete_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_archive_complete_ibd"}]}\n')
  probes=[('forge_review','namespace external.forgery\npub fn fake(r:kaspa.archive_complete_ibd.Report,p:kaspa.archive_pruning_bundle.Review,o:kaspa.archive_ibd_wire.Review)->kaspa.archive_complete_ibd.Review{kaspa.archive_complete_ibd.Review{report:r,pruning:p,ordinary:o,ordinary_frames:[]}}\n','privacy_violation'),('sealed_anchor','namespace external.forgery\npub fn fake(p:kaspa.archive_complete_ibd.Prepared)->kaspa.archive_complete_ibd.AnchorReport{p.anchor.clone()}\n','sealed_field_read')]
  # External rogue declares dependent read-only review types, no authority.
  (rogue/'package.blood').write_text('Package{name:"complete_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_archive_complete_ibd"},Dep{name:"kaspa_archive_pruning_bundle"},Dep{name:"kaspa_archive_ibd_wire"}]}\n')
  for label,code,needle in probes:
   (rogue/'probe.blood').write_text(code);r=subprocess.run(cmd+['check','rogue'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180);out=r.stdout.replace(str(root),'<temporary-test-workspace>').replace(str(t),'<temporary-test-workspace>');assert r.returncode!=0 and needle in out,(label,out);checks.append(dict(command=['external_privacy',label],rc=r.returncode,expected_denial=needle,output=out.strip()));print('external privacy refused',label,flush=True)
  w.write_text(old);shutil.rmtree(rogue)
  verify(['test','common','--engine','vm','--timeout','180'])
  if not o.native:return
  verify(['test','common','--engine','native','--release','--timeout','180'])
  server=t/'server';client=t/'client';run=t/'run';run.mkdir()
  for target,b in [('kaspa.archive_complete_server.main',server),('kaspa.archive_complete_client.main',client)]:subprocess.run(cmd+['build',target,'--release','-o',str(b)],cwd=root,check=True,timeout=480)
  excluded=[server.read_bytes(),client.read_bytes()]+[(inp/n).read_bytes()for n in ('archive.bin','plan.bin','headers.bin','metadata.bin')]
  assert all((inp/'producer-utxo.bin').read_bytes() not in x for x in excluded)
  helper=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='complete_helpers')
  src=(inp/'producer-trusted.bin').read_bytes();n=int.from_bytes(src[8:16],'little');at=16
  for i in range(n):
   sz=int.from_bytes(src[at:at+8],'little');at+=8;raw=src[at:at+sz];at+=sz;f,_,_,b=helper['envelope'](raw)
   if f in (51,66) and len(b)>128:assert all(b not in x for x in excluded),f
  assert at==len(src)
  src=(inp/'producer-bodies.bin').read_bytes();assert src[:8]==b'KBAIBB01';n=int.from_bytes(src[8:16],'little');assert n==115;at=16
  for i in range(n):
   at+=8;sz=int.from_bytes(src[at:at+8],'little');at+=8;b=src[at:at+sz];at+=sz;assert all(b not in x for x in excluded),i
  assert at==len(src) and o.receipt and o.capture
  subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--server',str(server),'--client',str(client),'--inputs',str(inp),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=D,check=True,timeout=1500)
  r=json.loads(o.receipt.read_text());r.update(compiler='blood 0.0.22 (#22a8a91f, store vintage #97d9c993)',checks=checks,source_manifest_sha256=sha((D/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((D/'STAGED-SHA256.txt').read_bytes()),compiled_roles_and_consumer_inputs_exclude_complete_trust_utxo_ordinary_body_wire_bytes=True);o.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

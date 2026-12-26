#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;sys.dont_write_bytecode=True
sys.path.insert(0,str(P/'peer-pruning-wire-sync'));import verify_pruning as vp
sha=lambda b:hashlib.sha256(b).hexdigest()
GRPC=P/'peer-grpc-transport';DUAL=P/'node-genesis-dual-service';IBD=P/'archive-ibd-witness-loopback';COVER=P/'trusted-pruning-window-cover';DESC=P/'archive-pruning-proof-descriptor-builder';CTX=P/'scalable-pruning-proof-context'
def sources(write):
 vp.base.snapshot_verify()
 for base in (DUAL,IBD):
  for line in (base/'PACKAGE-SHA256.txt').read_text().splitlines():
   h,rel=line.split('  ');assert sha((base/rel).read_bytes())==h,rel
 files=[U/'protocol/p2p/proto/messages.proto',U/'protocol/p2p/proto/p2p.proto',U/'protocol/flows/src/ibd/trusted_data.rs',U/'protocol/flows/src/ibd/streams.rs',U/'protocol/flows/src/ibd/flow.rs',U/'protocol/flows/src/v10/request_pruning_point_and_anticone.rs',U/'protocol/p2p/src/convert/model/trusted.rs',U/'protocol/p2p/src/convert/messages.rs',U/'consensus/src/processes/pruning_proof/mod.rs',U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',GRPC/'pkg/grpc/server.blood',DUAL/'grpc-handler-accessors.blood',IBD/'grpc-bounded-pending.blood',IBD/'generate.py',IBD/'verify_live.py',IBD/'PACKAGE-SHA256.txt',COVER/'generate.py',COVER/'cover.blood',COVER/'source-receipt.json',COVER/'native_fixture.blood',DESC/'builder.blood',DESC/'source-receipt.json',DESC/'verification.log',P/'archive-context-windows/windows.blood',CTX/'materialize.py',CTX/'context.blood',CTX/'apply.blood',CTX/'coloring.blood']
 files.extend(P/x for x in ('peer-header-transport/verify_headers.py','cli-replay/replay_go_bodies.py','block-body-validation/generate.py','kip21-smt-proof-stream/generate.py','transaction-codec/fixtures/blake3_fixture.py','peer-rust-reference-loopback/isolation.py','peer-rust-reference-sync-loopback/verify_sync_reference.py'))
 for n in ['block-work','pow-validation','ghostdag-bounded-archive','pruning-trusted-data-transport']:
  files.extend(x for x in (P/n).glob('*.blood') if 'test' not in x.name and 'fixture' not in x.name and 'vector' not in x.name)
 text=''.join(f'{sha(x.read_bytes())}  {x.relative_to(U)}\n' for x in sorted(set(files)));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(text.splitlines()),'exact source pins',flush=True)
def stage(root,write):
 vp.base.stage(root);w=root/'workspace.blood';members=json.loads(w.read_text().split('members: ',1)[1].split(', toolchain:',1)[0]);members.remove('app');shutil.rmtree(root/'app')
 g=root/'pkg/grpc/server.blood';assert g.read_bytes()==(GRPC/'pkg/grpc/server.blood').read_bytes();g.write_bytes(g.read_bytes()+b'\n'+(DUAL/'grpc-handler-accessors.blood').read_bytes()+b'\n'+(IBD/'grpc-bounded-pending.blood').read_bytes())
 def pkg(name,files,manifest=None):
  dest=root/name;dest.mkdir();members.append(name)
  for p in files:shutil.copyfile(p,dest/p.name)
  if manifest is not None:(dest/'package.blood').write_text(manifest+'\n')
 hp=root/'ibd/deps/block-transport/deps/peer-header/deps/header-parser'
 assert (P/'pow-validation/header.blood').read_bytes()==(hp/'header.blood').read_bytes()
 pkg('pow',[P/'pow-validation'/n for n in ('pow.blood','target.blood')],'Package {name:"kaspa_public_pow_validation",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}')
 pkg('work',[P/'block-work'/n for n in ('package.blood','work.blood')])
 pkg('ghost',[P/'ghostdag-bounded-archive'/n for n in ('package.blood','coloring.blood')])
 pkg('trust',[P/'pruning-trusted-data-transport'/n for n in ('package.blood','wire.blood','session.blood')])
 pkg('adapter',[CTX/n for n in ('context.blood','apply.blood','coloring.blood')]+[COVER/'cover.blood',DESC/'builder.blood',P/'archive-context-windows/windows.blood'],'Package {name:"kaspa_scalable_pruning_proof_context",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_public_pow_validation"},Dep{name:"kaspa_block_work"},Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_ghostdag_bounded_archive"},Dep{name:"kaspa_pruning_trusted_data_transport"}]}')
 for n in ('common','server','client'):shutil.copytree(D/n,root/n);members.append(n)
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 text=''.join(f'{sha(x.read_bytes())}  {x.relative_to(root)}\n' for x in sorted(root.rglob('*')) if x.is_file());f=D/'STAGED-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(text.splitlines()),'staged file pins',flush=True)
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--stage-only',type=Path);a.add_argument('--receipt',type=Path);a.add_argument('--capture',type=Path);o=a.parse_args();sources(o.write_pins)
 if o.stage_only:o.stage_only.mkdir();stage(o.stage_only,o.write_pins);return
 with tempfile.TemporaryDirectory(prefix='archive-trusted-') as tmp:
  t=Path(tmp);root=t/'ws';root.mkdir();inp=t/'input';subprocess.run([sys.executable,str(D/'generate.py'),'--emit',str(inp)],check=True,timeout=240);stage(root,o.write_pins)
  cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def verify(step):
   r=subprocess.run(cmd+step,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=360);out=r.stdout.replace(str(root),'<temporary-test-workspace>');print(out.strip(),flush=True);assert r.returncode==0,step;checks.append(dict(command=step,rc=r.returncode,output=out.strip()))
  for n in ('common','server','client'):verify(['check',n]);verify(['lint',n])
  # External package must not construct/read sealed archival readiness.
  rogue=root/'rogue';rogue.mkdir();w=root/'workspace.blood';original=w.read_text()
  (rogue/'package.blood').write_text('Package {name:"trusted_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_archive_trusted_wire"}]}\n')
  w.write_text(original.replace('"common"', '"common","rogue"'))
  probes=[('fake_review','namespace external.forgery\npub fn fake()->kaspa.archive_trusted_wire.Review{kaspa.archive_trusted_wire.Review{cover:[],descriptor:[],metadata:77,bodies:7,tail:43,entries:50}}\n','privacy_violation'),('read_prepared','namespace external.forgery\npub fn fake(p:kaspa.archive_trusted_wire.Prepared)->Vec<u8>{p.descriptor.clone()}\n','sealed_field_read'),('private_issuer','namespace external.forgery\npub fn fake(s:kaspa.archive_trusted_wire.Consumer)->Result<Option<kaspa.peerstream.Envelope>,kaspa.archive_trusted_wire.Error>{kaspa.archive_trusted_wire.refuse(mut s,.Pin)}\n','unbound_name')]
  for label,code,needle in probes[:2]:
   (rogue/'probe.blood').write_text(code);r=subprocess.run(cmd+['check','rogue'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180);out=r.stdout.replace(str(root),'<temporary-test-workspace>').replace(str(t),'<temporary-test-workspace>');assert r.returncode!=0 and needle in out,(label,out);checks.append(dict(command=['external_privacy',label],rc=r.returncode,expected_denial=needle,output=out.strip()));print('external privacy refused',label,flush=True)
  w.write_text(original);shutil.rmtree(rogue)
  verify(['test','common','--engine','vm','--timeout','180'])
  if not o.native:return
  verify(['test','common','--engine','native','--release','--timeout','180'])
  server=t/'server';client=t/'client';run=t/'run';run.mkdir()
  for target,b in [('kaspa.archive_trusted_server.main',server),('kaspa.archive_trusted_client.main',client)]:subprocess.run(cmd+['build',target,'--release','-o',str(b)],cwd=root,check=True,timeout=360)
  # Actual raw metadata/trusted full entry bytes excluded from client and archive source.
  helper=__import__('runpy').run_path(str(IBD/'verify_live.py'),run_name='archive_native_helpers')
  for p in (10,11):
   src=(inp/f'producer{p}.bin').read_bytes();n=int.from_bytes(src[8:16],'little');at=16
   for i in range(n):
    sz=int.from_bytes(src[at:at+8],'little');at+=8;raw=src[at:at+sz];at+=sz;f,_,_,b=helper['envelope'](raw)
    if f in (51,52,66) and len(b)>128:
     assert all(b not in x for x in (server.read_bytes(),client.read_bytes(),(inp/'archive.bin').read_bytes(),(inp/'plan.bin').read_bytes())),f
   assert at==len(src)
  assert o.receipt and o.capture
  subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--server',str(server),'--client',str(client),'--inputs',str(inp),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=D,check=True,timeout=1200)
  r=json.loads(o.receipt.read_text());r.update(compiler='blood 0.0.22 (#22a8a91f, store vintage #97d9c993)',checks=checks,source_manifest_sha256=sha((D/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((D/'STAGED-SHA256.txt').read_bytes()),compiled_roles_and_consumer_inputs_exclude_complete_metadata_and_entry_bytes=True);o.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

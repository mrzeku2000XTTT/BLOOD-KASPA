#!/usr/bin/env python3
"""Strict source-pinned native independent archived IBD witness build/test."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(P/'peer-pruning-wire-sync'));import verify_pruning as vp
sha=lambda b:hashlib.sha256(b).hexdigest()
AUTH=P/'archive-pruning-finality-authority';DUAL=P/'node-genesis-dual-service';GRPC=P/'peer-grpc-transport'

def pinned(write=False):
    vp.base.snapshot_verify()
    for line in (DUAL/'PACKAGE-SHA256.txt').read_text().splitlines():
        h,rel=line.split('  ');assert sha((DUAL/rel).read_bytes())==h,rel
    files=[U/'protocol/p2p/proto/messages.proto',U/'protocol/p2p/proto/p2p.proto',U/'protocol/flows/src/ibd/negotiate.rs',U/'protocol/flows/src/ibd/streams.rs',U/'protocol/flows/src/ibd/flow.rs',U/'protocol/flows/src/v10/request_headers.rs',U/'protocol/flows/src/v10/request_block_bodies.rs',U/'protocol/flows/src/v10/request_ibd_chain_block_locator.rs',U/'consensus/src/processes/sync/mod.rs',U/'consensus/src/model/stores/ghostdag.rs',U/'consensus/src/consensus/mod.rs',U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',P/'kip21-smt-proof-stream/generate.py',P/'kip21-smt-proof-stream/PACKAGE-SHA256.txt',P/'transaction-codec/fixtures/blake3_fixture.py',P/'cli-replay/replay_go_bodies.py',P/'block-body-validation/generate.py',P/'peer-rust-reference-loopback/isolation.py',P/'peer-rust-reference-sync-loopback/verify_sync_reference.py',P/'peer-rust-reference-sync-loopback/INTEGRATION-SHA256.txt',GRPC/'pkg/grpc/server.blood',DUAL/'grpc-handler-accessors.blood',DUAL/'PACKAGE-SHA256.txt',DUAL/'VERIFICATION.json',D/'grpc-bounded-pending.blood']
    files += [AUTH/x for x in ('package.blood','authority.blood','source.blood','work.blood','header.blood','hash.blood','parse.blood','source-receipt.json','verification.log')]
    text=''.join(f'{sha(x.read_bytes())}  {x.relative_to(U)}\n' for x in sorted(set(files)));f=D/'SOURCE-SHA256.txt'
    if write:f.write_text(text)
    else:assert f.read_text()==text,'source pin mismatch'
    print(len(text.splitlines()),'exact additional source pins; previous official native dependency and archive authority source checked',flush=True)

def stage(root,write=False):
    vp.base.stage(root);w=root/'workspace.blood';members=json.loads(w.read_text().split('members: ',1)[1].split(', toolchain:',1)[0]);members.remove('app');shutil.rmtree(root/'app')
    d=root/'archive-authority';d.mkdir();members.append('archive-authority')
    for n in ('header.blood','hash.blood','parse.blood'):
        assert (AUTH/n).read_bytes()==(root/'ibd/deps/block-transport/deps/peer-header/deps/header-parser'/n).read_bytes()
    for n in ('authority.blood','source.blood','work.blood'):shutil.copyfile(AUTH/n,d/n)
    (d/'package.blood').write_text('Package {name:"kaspa_archive_pruning_finality_authority",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}\n')
    g=root/'pkg/grpc/server.blood';assert g.read_bytes()==(GRPC/'pkg/grpc/server.blood').read_bytes();g.write_bytes(g.read_bytes()+b'\n'+(DUAL/'grpc-handler-accessors.blood').read_bytes()+b'\n'+(D/'grpc-bounded-pending.blood').read_bytes())
    for n in ('common','server','client'):shutil.copytree(D/n,root/n);members.append(n)
    w.write_text('Workspace { members: '+json.dumps(members)+', toolchain: "0.0.22" }\n')
    text=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*')) if p.is_file());f=D/'STAGED-SHA256.txt'
    if write:f.write_text(text)
    else:assert f.read_text()==text,'staged source mismatch'
    print(len(text.splitlines()),'exact staged source/file pins',flush=True)

def body_split(body_source,server,client,inputdir):
    b=body_source.read_bytes();assert b[:8]==b'KBAIBB01';count=int.from_bytes(b[8:16],'little');assert count==115;p=16;raws=[]
    for i in range(count):p+=8;n=int.from_bytes(b[p:p+8],'little');p+=8;raws.append(b[p:p+n]);p+=n
    assert p==len(b)
    sb=server.read_bytes();cb=client.read_bytes();meta=(inputdir/'metadata.bin').read_bytes();headers=(inputdir/'headers.bin').read_bytes()
    assert all(x not in sb and x not in cb and x.hex().encode() not in cb and x not in meta and x not in headers for x in raws),'complete remote body present in compiled or consumer source'
    return True

def main():
    a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'));a.add_argument('--write-pins',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--receipt',type=Path);a.add_argument('--capture',type=Path);a.add_argument('--stage-only',type=Path);o=a.parse_args();pinned(o.write_pins)
    if o.stage_only:o.stage_only.mkdir();stage(o.stage_only,o.write_pins);return
    with tempfile.TemporaryDirectory(prefix='archive-ibd-') as scratch:
        t=Path(scratch);root=t/'ws';root.mkdir();src=t/'input';subprocess.run([sys.executable,str(D/'generate.py'),'--protoc',o.protoc,'--emit',str(src)],check=True,timeout=240);stage(root,o.write_pins)
        cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
        def verify(step):
            r=subprocess.run(cmd+step,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=360);out=r.stdout.replace(str(root),'<temporary-test-workspace>');print(out.strip(),flush=True);assert r.returncode==0,step;checks.append({'command':step,'rc':r.returncode,'output':out.strip()})
        for n in ('common','server','client'):verify(['check',n]);verify(['lint',n])
        verify(['test','common','--engine','vm','--timeout','180'])
        if not o.native:return
        verify(['test','common','--engine','native','--release','--timeout','180'])
        server=t/'server';client=t/'client';run=t/'run';run.mkdir()
        for target,b in [('kaspa.archive_ibd_server.main',server),('kaspa.archive_ibd_client.main',client)]:subprocess.run(cmd+['build',target,'--release','-o',str(b)],cwd=root,check=True,timeout=360)
        assert body_split(src/'producer-bodies.bin',server,client,src)
        assert o.receipt and o.capture,'native actual proof requires receipt and capture destinations'
        subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--server',str(server),'--client',str(client),'--inputs',str(src),'--run-root',str(run),'--protoc',str(Path(o.protoc).resolve()),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=D,check=True,timeout=900)
        r=json.loads(o.receipt.read_text());r.update(compiler='blood 0.0.22 (#22a8a91f, store vintage #97d9c993)',checks=checks,source_manifest_sha256=sha((D/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((D/'STAGED-SHA256.txt').read_bytes()),compiled_binaries_and_consumer_inputs_exclude_exact_complete_remote_body_bytes=True);o.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

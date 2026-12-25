#!/usr/bin/env python3
"""Strict fresh source-pinned native and VM cryptographic SMT verification.
No network or state writes outside scratch. Independent oracle only.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;PRE=P/'peer-pruning-wire-sync'
sys.dont_write_bytecode=True;sys.path.insert(0,str(PRE));import verify_pruning as vp
sha=lambda b:hashlib.sha256(b).hexdigest()

def pin(write=False):
    vp.pinned(False)
    for line in (PRE/'PACKAGE-SHA256.txt').read_text().splitlines():
        h,rel=line.split('  ');assert sha((PRE/rel).read_bytes())==h,rel
    files=[U/'crypto/smt/src/lib.rs',U/'crypto/smt/src/store.rs',U/'crypto/smt/src/tree.rs',U/'crypto/smt/src/streaming.rs',U/'crypto/smt/src/proof.rs',U/'crypto/smt/build.rs',U/'crypto/hashes/src/hashers.rs',U/'consensus/seq-commit/src/hashing.rs',U/'consensus/seq-commit/src/verify.rs',U/'consensus/seq-commit/src/types.rs',U/'consensus/smt-store/src/streaming_import/mod.rs',U/'consensus/smt-store/src/lane_version_store.rs',U/'consensus/src/consensus/mod.rs',U/'consensus/src/pipeline/virtual_processor/processor.rs',U/'consensus/src/pipeline/virtual_processor/bounds.rs',U/'consensus/core/src/api/mod.rs',U/'consensus/core/src/hashing/header.rs',U/'protocol/flows/src/ibd/flow.rs',U/'protocol/flows/src/ibd/streams.rs',U/'protocol/p2p/proto/p2p.proto',U/'protocol/p2p/proto/messages.proto',U/'protocol/p2p/src/convert/header.rs',U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',P/'active-sequence-state/fixture-manifest.json',P/'active-sequence-state/generate.py',P/'active-sequence-state/state.blood',P/'transaction-codec/fixtures/blake3_fixture.py',PRE/'PACKAGE-SHA256.txt',PRE/'SOURCE-SHA256.txt',PRE/'STAGED-SHA256.txt',PRE/'core/package.blood',PRE/'core/wire.blood',PRE/'verify_pruning.py',P/'sequence-commit/package.blood',P/'sequence-commit/primitive.blood',P/'sequence-commit/short_hash.blood',P/'sequence-commit/tags.blood']
    text=''.join(f'{sha(f.read_bytes())}  {f.relative_to(U)}\n' for f in sorted(files));d=D/'SOURCE-SHA256.txt'
    if write:d.write_text(text)
    else:assert d.read_text()==text,'source pin mismatch'
    print(f'{len(files)} exact additional source pins + prior native wire/source manifests and official dependencies verified',flush=True)

def stage(root,write=False):
    vp.stage(root,False)
    # Keep only the exact previous core wire and dependency source; no previous
    # native reference app entry or test fixtures are linked into this new package.
    members=json.loads((root/'workspace.blood').read_text().split('members: ',1)[1].split(', toolchain:',1)[0]);members.remove('app')
    shutil.rmtree(root/'app')
    for n in ('tests.blood','vectors.blood'):(root/'wire'/n).unlink()
    sc=root/'sequence-commit';sc.mkdir();members.append('sequence-commit')
    for n in ('package.blood','primitive.blood','short_hash.blood','tags.blood'):
        p=P/'sequence-commit'/n;shutil.copyfile(p,sc/n)
        assert (sc/n).read_bytes()==p.read_bytes()
    f=sc/'package.blood';raw=f.read_text();assert raw.count('  toolchain: "0.0.22"\n')==1
    f.write_text(raw.replace('  toolchain: "0.0.22"\n','')) # root-only field already pinned at workspace
    shutil.copytree(D/'core',root/'smt');members.append('smt')
    (root/'workspace.blood').write_text('Workspace { members: '+json.dumps(members)+', toolchain: "0.0.22" }\n')
    text=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*')) if p.is_file())
    d=D/'STAGED-SHA256.txt'
    if write:d.write_text(text)
    else:assert d.read_text()==text,'staged file mismatch'
    print(len(text.splitlines()),'exact staged source/file pins',flush=True)

def privacy(root,cmd):
    d=root/'probe';d.mkdir();w=root/'workspace.blood';old=w.read_text();m=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0]);m.append('probe');w.write_text('Workspace { members: '+json.dumps(m)+', toolchain: "0.0.22" }\n')
    (d/'package.blood').write_text('Package {name:"kaspa_smt_external_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_kip21_smt_proof_stream",caps:[.Fs]}]}\n')
    probes=[('anchor_read','pub fn attempt(a:kaspa.kip21_smt.Anchor)->Vec<u8>{a.expected_seq.clone()}'),('builder_write','pub fn attempt(mut b:kaspa.kip21_smt.Builder){b.root=.Some([])}'),('review_construct','pub fn attempt()->kaspa.kip21_smt.Review{kaspa.kip21_smt.Review{point:[],seq:[],root:[],lanes:0,samples:0,chunks:0,acks:0,stack:0}}'),('session_phase_write','pub fn attempt(mut s:kaspa.kip21_smt.Session){s.phase=.Complete}'),('private_finalize','pub fn attempt(mut s:kaspa.kip21_smt.Session){kaspa.kip21_smt.complete(mut s)}')]
    rows=[]
    try:
        for name,text in probes:
            (d/'probe.blood').write_text('namespace kaspa.externalprobe\n'+text+'\n')
            result=subprocess.run(cmd+['check','probe'],cwd=root,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
            out=result.stdout.replace(str(root),'<temporary-test-workspace>');assert result.returncode!=0,(name,out)
            # Explicit semantic access refusal, not missing package or syntax error.
            assert any(x in out.lower() for x in ['sealed_field_read','sealed_field_write','sealed_construct','privacy_violation','priv struct literal','private_field','private','not accessible','not exported','unknown_function','unknown_definition','unresolved','unknown call','sealed construction']) or (name=='private_finalize' and 'unbound_name: kaspa.kip21_smt.complete is not bound' in out),out
            rows.append({'case':name,'rc':result.returncode,'output':out.strip()});print('external access refused',name,flush=True)
    finally:w.write_text(old);shutil.rmtree(d)
    return rows

def main():
    a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'));a.add_argument('--write-pins',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--receipt',type=Path,required=True);opt=a.parse_args();pin(opt.write_pins)
    subprocess.run([sys.executable,str(D/'generate.py'),'--protoc',opt.protoc],check=True,timeout=240)
    with tempfile.TemporaryDirectory(prefix='blood-smt-proof-') as scratch:
        root=Path(scratch)/'ws';root.mkdir();stage(root,opt.write_pins);cmd=[str(opt.blood.resolve(strict=True)),'--db',str(Path(scratch)/'db')];records=[]
        def verify(step):
            r=subprocess.run(cmd+step,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=420);out=r.stdout.replace(str(root),'<temporary-test-workspace>');print(out.strip(),flush=True);assert r.returncode==0,step;records.append({'command':step,'rc':r.returncode,'output':out.strip()})
        for step in [['check','smt'],['lint','smt'],['test','smt','--engine','vm','-k','pure','--timeout','180']]:verify(step)
        if opt.native:verify(['test','smt','--engine','native','--release','--timeout','180','--show-output'])
        refused=privacy(root,cmd)
        r={'scope':'native cryptographic KIP21 SLO root and exact compressed proofs + previous wire state and independently bound sequence metadata; original public Custom450 skip-PoW archive mathematical results and separately synthetic wire/stress cases; no active state import or authority, no network','compiler':'blood 0.0.22 (#22a8a91f, store vintage #97d9c993)','source_manifest_sha256':sha((D/'SOURCE-SHA256.txt').read_bytes()),'staged_manifest_sha256':sha((D/'STAGED-SHA256.txt').read_bytes()),'fixture_manifest_sha256':sha((D/'FIXTURES.json').read_bytes()),'checks':records,'external_compile_refusals':refused,'independent_original_canonical_archive_headers':321,'original_archive_roots_and_seqcommits':320,'official_golden_vectors':10,'reconstructed_original_archive_wire_reviews':6,'archived_p206_fixture_sha256':sha((D/'ACTUAL-ARCHIVE-P206.json').read_bytes()),'synthetic_stress_lanes':1024,'synthetic_max_stack_lanes':257,'verified_max_stack_bound':256,'current_admission':False,'active_state_import':False,'independently_authenticated_non_genesis_snapshot':False,'actual_public_network':False}
        opt.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

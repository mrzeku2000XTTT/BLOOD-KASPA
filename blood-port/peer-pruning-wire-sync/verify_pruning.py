#!/usr/bin/env python3
"""Source-pinned pure state and actual isolated official Rust read-only IBD wire tests."""
import argparse, hashlib, importlib.util, json, os, shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path
D=Path(__file__).resolve().parent; PORT=D.parent; UP=PORT.parent; SCHEMA=UP/'protocol/p2p/proto'
BASE=PORT/'peer-rust-reference-sync-loopback'; sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('verified_sync_ref',BASE/'verify_sync_reference.py'); base=importlib.util.module_from_spec(spec);sys.modules[spec.name]=base;spec.loader.exec_module(base)
EXTRA=['pruning-utxo-import','storage-codec','storage-value','utxo-state','utxo-persistence','utxo-commitment','pruning-trusted-data-transport']

def sha(b):return hashlib.sha256(b).hexdigest()
def prod(p):
    return p.suffix=='.blood' and not ('test' in p.name or 'fixture' in p.name or 'vectors' in p.name)
def pinned(write=False):
    iso,ref,oracle=base.snapshot_verify()
    names=[UP/'protocol/p2p/proto/p2p.proto',UP/'protocol/p2p/proto/messages.proto',UP/'protocol/flows/src/ibd/streams.rs',UP/'protocol/p2p/src/common.rs',UP/'protocol/flows/src/ibd/negotiate.rs',UP/'protocol/flows/src/ibd/flow.rs',UP/'protocol/flows/src/v10/request_headers.rs',UP/'protocol/flows/src/v10/request_pp_proof.rs',UP/'protocol/flows/src/v10/request_pruning_point_utxo_set.rs',UP/'protocol/flows/src/v10/request_pruning_point_and_anticone.rs',UP/'protocol/flows/src/v10/request_pruning_point_smt_state.rs',UP/'consensus/src/processes/pruning_proof/build.rs',UP/'consensus/src/processes/pruning_proof/mod.rs',UP/'consensus/src/consensus/mod.rs',UP/'consensus/src/pipeline/virtual_processor/processor.rs',UP/'consensus/src/model/stores/utxo_set.rs',UP/'consensus/core/src/api/mod.rs',UP/'consensus/core/src/config/genesis.rs',UP/'consensus/core/src/config/params.rs',UP/'crypto/smt/src/proof.rs',UP/'crypto/muhash/src/lib.rs',BASE/'verify_sync_reference.py',BASE/'INTEGRATION-SHA256.txt',BASE/'app/genesis_vectors.blood',PORT/'pruning-utxo-import/fixtures.json',PORT/'pruning-utxo-import/generate_fixtures.py',PORT/'utxo-commitment/generate_fixtures.py']
    for n in EXTRA:names += [p for p in (PORT/n).glob('*.blood') if prod(p)]
    text=''.join(f'{sha(p.read_bytes())}  {p.relative_to(UP)}\n' for p in sorted(set(names)))
    dest=D/'SOURCE-SHA256.txt'
    if write:dest.write_text(text)
    else:assert dest.read_text()==text,'source pin mismatch'
    print(len(names),'exact new sources + prior reference/grpc/snapshot pins',flush=True)
    return iso,ref,oracle

def fixtures(oracle,protoc,write=False):
    tx,root,g,commit,ts,bits,nonce=oracle.genesis_sources();text=oracle.header_text(root,commit,ts,bits,nonce);canonical=oracle.header_pre(root,commit,ts,bits,nonce);assert oracle.b2(canonical,b'BlockHash')==g
    def pack(kind,t):return subprocess.check_output([protoc,f'-I{SCHEMA}',f'--encode=protowire.{kind}','messages.proto' if kind=='KaspadMessage' else 'p2p.proto'],input=t.encode('ascii'))
    q=oracle.quote; proof=bytes([255]*32+[1,0]);md=bytes(range(96)); wrong=bytes([1])*32
    vs={'genesis':g,'commitment':commit,'canonical_header':canonical,'proof0':pack('PruningPointProofChunkMessage',f'chunk {{{text}}}'), 'proof250':pack('PruningPointProofChunkMessage',f'chunk {{{text}}} level:250'), 'proof249':pack('PruningPointProofChunkMessage',f'chunk {{{text}}} level:249'), 'proof_two':pack('PruningPointProofChunkMessage',f'chunk {{{text}}} chunk {{{text}}} level:250'), 'request_proof':pack('KaspadMessage','requestPruningPointProof {} request_id:71'), 'request_utxo':pack('KaspadMessage',f'requestPruningPointUTXOSet {{pruningPointHash {{bytes:{q(g)}}}}}'), 'request_smt':pack('KaspadMessage',f'requestPruningPointSmtState {{pruningPointHash {{bytes:{q(g)}}}}}'), 'request_next_smt':pack('KaspadMessage','requestNextPruningPointSmtChunk {}'), 'request_next_utxo':pack('KaspadMessage','requestNextPruningPointUtxoSetChunk {}'), 'utxo_empty':pack('KaspadMessage','pruningPointUtxoSetChunk {}'), 'utxo_done':pack('KaspadMessage','donePruningPointUtxoSetChunks {}'), 'metadata11':pack('SmtMetadataMessage',f'data:{q(md)} activeLanesCount:11'), 'metadata10':pack('SmtMetadataMessage',f'data:{q(md)} activeLanesCount:10'), 'metadata0':pack('SmtMetadataMessage',f'data:{q(md)}'), 'proof_shape_fixture':proof,'wrong_point':wrong}
    prior=json.loads((PORT/'pruning-utxo-import/fixtures.json').read_text())
    for k in ('chunk_abc','chunk_cba','chunk_dup','expected_root','header_id'):vs['prior_'+k]=bytes.fromhex(prior[k])
    vs['proof250_alt']=pack('PruningPointProofChunkMessage',f'chunk {{{oracle.header_text(root,commit,ts,bits,nonce+1)}}} level:250')
    for i in range(11):
        data=bytes([i])*32+bytes([240+i])*32
        vs[f'lane{i}']=pack('SmtLaneChunkMessage',f'entries {{data:{q(data)} blueScore:{100+i}'+(f' proof:{q(proof)}' if i==0 else '')+'}')
    vs['lane_extra_proof']=pack('SmtLaneChunkMessage',f'entries {{data:{q(bytes([1])*64)} proof:{q(proof)}}}')
    content='namespace kaspa.pruningwire\n'+'\n'.join(f'priv fn fx_{k}()->Vec<u8>{{{list(v)}}}' for k,v in vs.items())+'\n'
    if write:(D/'core/vectors.blood').write_text(content)
    else:assert (D/'core/vectors.blood').read_text()==content
    doc={'scope':'pinned TN10 genesis public oracle; SMT lane bodies and alternate nonce/UTXO rows are independent synthetic framing and MuHash tests only','genesis':g.hex(),'commitment':commit.hex(),'canonical_header':canonical.hex(),'vectors':{k:{'bytes':len(v),'sha256':sha(v)} for k,v in vs.items()},'protoc':subprocess.check_output([protoc,'--version'],text=True).strip()}
    txt=json.dumps(doc,indent=2)+'\n'
    if write:(D/'FIXTURES.json').write_text(txt)
    else:assert (D/'FIXTURES.json').read_text()==txt
    # Reuse exact previous independent genesis oracle fixtures for reference app.
    old,expected=base.fixture_source(oracle,protoc);assert (BASE/'app/genesis_vectors.blood').read_text()==old
    return doc

def stage(root,write=False):
    base.stage(root)
    # Prior stage includes previous app; retain only exact verified shared helpers and independent oracle.
    (root/'app/sync.blood').unlink();shutil.copyfile(D/'app/package.blood',root/'app/package.blood');shutil.copyfile(D/'app/client.blood',root/'app/client.blood')
    # Omit old reference entrypoint, use only known helper prefix as staged by prior verifier.
    members=json.loads((root/'workspace.blood').read_text().split('members: ',1)[1].split(', toolchain:',1)[0]);
    for n in EXTRA:
        dest=root/n; dest.mkdir(); members.append(n)
        for p in (PORT/n).glob('*.blood'):
            if prod(p):shutil.copyfile(p,dest/p.name)
    shutil.copytree(D/'core',root/'wire');members.append('wire')
    (root/'workspace.blood').write_text('Workspace { members: '+json.dumps(members)+', toolchain: "0.0.22" }\n')
    m=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*')) if p.is_file())
    if write:(D/'STAGED-SHA256.txt').write_text(m)
    else:assert (D/'STAGED-SHA256.txt').read_text()==m,'staged source mismatch'
    print(len(m.splitlines()),'staged file pins',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--blood',type=Path,required=True);ap.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'));ap.add_argument('--write-pins',action='store_true');ap.add_argument('--native',action='store_true');ap.add_argument('--reference-zip',type=Path);ap.add_argument('--receipt',type=Path);ap.add_argument('--stage-only',type=Path);a=ap.parse_args()
    iso,ref,oracle=pinned(a.write_pins);doc=fixtures(oracle,a.protoc,a.write_pins)
    if a.stage_only:
        a.stage_only.mkdir();stage(a.stage_only,a.write_pins);sys.exit(0)
    with tempfile.TemporaryDirectory(prefix='blood-pruning-wire-') as td:
        root=Path(td)/'ws';root.mkdir();stage(root,a.write_pins)
        exe=str(a.blood.resolve(strict=True));cmd=[exe,'--db',str(Path(td)/'db')]
        checks=[]
        def verify(step):
            result=subprocess.run(cmd+step,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300)
            print(result.stdout.strip(),flush=True);assert result.returncode==0,f'failed: {step}'
            checks.append({'command':step,'rc':result.returncode,'output':result.stdout.strip()})
        for step in [['check','wire'],['lint','wire'],['check','app'],['lint','app'],['test','wire','--engine','vm','-k','pure','--timeout','180']]:verify(step)
        if a.native:verify(['test','wire','--engine','native','--release','--timeout','180'])
        if a.reference_zip:
            assert a.native and a.receipt, 'actual isolated reference run needs --native and --receipt'
            daemon=Path(td)/'kaspad';client=Path(td)/'pruning-client';run=Path(td)/'isolated-run';run.mkdir()
            ref.extract(a.reference_zip.resolve(strict=True),daemon)
            subprocess.run(cmd+['build','kaspa.reference.main','--release','-o',str(client)],cwd=root,check=True,timeout=300)
            subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--reference-bin',str(daemon),'--client-bin',str(client),'--run-root',str(run),'--protoc',str(Path(a.protoc).resolve()),'--receipt',str(a.receipt.resolve())],cwd=D,check=True,timeout=480)

            receipt=json.loads(a.receipt.read_text());receipt.update(compiler='blood 0.0.22 (#22a8a91f, store vintage #97d9c993)', checks=checks, source_manifest_sha256=sha((D/'SOURCE-SHA256.txt').read_bytes()), staged_manifest_sha256=sha((D/'STAGED-SHA256.txt').read_bytes()), fixtures_sha256=sha((D/'FIXTURES.json').read_bytes()))
            a.receipt.write_text(json.dumps(receipt,indent=2)+'\n')

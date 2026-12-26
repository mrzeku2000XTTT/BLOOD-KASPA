"""Stage exact frozen local native h2c source and archived KIP21 verifier."""
from pathlib import Path
import argparse,hashlib,json,shutil,sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
B=P/'archive-pruning-bundle-loopback';X=P/'archive-received-compact-smt-binding';L=P/'archive-compact-received-retained-layout'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sources(write=False):
    v=runpy.run_path(str(B/'stage.py'),run_name='prior_bundle_smt_source');v['sources'](False)
    files=[B/'SOURCE-SHA256.txt',B/'STAGED-SHA256.txt',B/'PACKAGE-SHA256.txt',
        P/'archive-complete-ibd-loopback/ACTUAL-COMPLETE-IBD.json',
        P/'kip21-smt-proof-stream/ACTUAL-ARCHIVE-P206.json',P/'kip21-smt-proof-stream/core/smt.blood',
        P/'peer-pruning-wire-sync/core/wire.blood',P/'current-mls-state-gate/state_gate.blood',
        X/'source-receipt.json',X/'smt_context.blood',X/'expected.blood',L/'layout.blood']
    files += [P/'sequence-commit'/n for n in ('primitive.blood','tags.blood','short_hash.blood')]
    files += [H/n for n in ('transport_anchor.blood','generate.py','FIXTURES.json','stage.py','verify.py','verify_live.py')]
    files += [p for n in ('common','server','client')for p in sorted((H/n).glob('*.blood'))]
    files += [R/'protocol/flows/src/v10/request_pruning_point_smt_state.rs'] if (R/'protocol/flows/src/v10/request_pruning_point_smt_state.rs').exists() else []
    text=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));f=H/'SOURCE-SHA256.txt'
    if write:f.write_text(text)
    else:assert f.read_text()==text,'source pin mismatch'
    print(len(text.splitlines()),'exact new source pins plus prior native archive source manifests',flush=True)
def stage(root,write=False):
    v=runpy.run_path(str(B/'stage.py'),run_name='prior_bundle_smt_stage')
    v['stage'](root,False)
    w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
    # Old independent roles and transport app logic not needed. Keep
    # exact runtime, compact proof codec, source/descriptor and read-only UTXO.
    for n in ('server','client','common','trusted-common'):
        members.remove(n);shutil.rmtree(root/n)
    adapter=root/'adapter'
    src=P/'peer-pruning-wire-sync/core/wire.blood'
    assert sha(src)=='59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc'
    shutil.copyfile(src,root/'current-observer'/'wire.blood')
    seq=root/'sequence';seq.mkdir();members.append('sequence')
    for n in ('primitive.blood','tags.blood','short_hash.blood'):shutil.copyfile(P/'sequence-commit'/n,seq/n)
    (seq/'package.blood').write_text('Package{name:"kaspa_sequence_commit",src:".",caps:[]}\n')
    smt=root/'smt';smt.mkdir();members.append('smt')
    core=P/'kip21-smt-proof-stream/core/smt.blood'
    assert sha(core)=='76c32a81df0bb7ebe019f372b4c47c6b1345462515b65cef3e741e6ad082a5c0'
    shutil.copyfile(core,smt/'smt.blood')
    (smt/'package.blood').write_text('Package{name:"kaspa_kip21_smt_proof_stream",src:".",caps:[],deps:[Dep{name:"kaspa_sequence_commit"},Dep{name:"kaspa_peer_pruning_wire_sync"},Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_peer_message_stream"}]}\n')
    sg=P/'current-mls-state-gate/state_gate.blood';assert sha(sg)=='3a01b9adc2ae3821b47f7d69c225fa7f38a581ff762d2d14b235604380c84371'
    mark='// Even matching actual opaque root reviews';text=sg.read_text();assert text.count(mark)==1
    (adapter/'archive_snapshot_link.blood').write_text(text.split(mark,1)[0])
    assert sha(X/'smt_context.blood')=='23625f893ccbc1cae23db8122bab1a8ac9db0790c2c6ead6d2fb7c5133dcbb42'
    shutil.copyfile(X/'smt_context.blood',adapter/'smt_context.blood')
    shutil.copyfile(X/'expected.blood',adapter/'received_smt_expected.blood')
    prior=L/'layout.blood';assert sha(prior)=='63eae8e69b6f3b39a98ecbce72d796926d9686173f5f57ab6ad37f646275ebc1'
    constants=[x for x in prior.read_text().splitlines() if x.startswith(('priv fn layout_wire_pin()','priv fn layout_geom_pin()'))]
    assert len(constants)==2;(adapter/'layout_pins.blood').write_text('namespace kaspa.scalable_proof\n'+'\n'.join(constants)+'\n')
    shutil.copyfile(H/'transport_anchor.blood',adapter/'transport_anchor.blood')
    p=adapter/'package.blood';s=p.read_text().strip();assert s.endswith(']}')
    p.write_text(s[:-2]+',Dep{name:"kaspa_kip21_smt_proof_stream"}]}\n')
    for n in ('common','server','client'):shutil.copytree(H/n,root/n);members.append(n)
    w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
    text=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());f=H/'STAGED-SHA256.txt'
    if write:f.write_text(text)
    else:assert f.read_text()==text,'staged source mismatch'
    print(len(text.splitlines()),'exact staged file pins',flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--stage-only',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args()
    sources(o.write_pins);o.stage_only.mkdir();stage(o.stage_only,o.write_pins)

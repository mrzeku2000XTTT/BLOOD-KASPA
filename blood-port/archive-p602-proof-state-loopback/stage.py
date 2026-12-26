"""Stage exact previous p206 native runtime and frozen multipoint SMT core."""
from pathlib import Path
import argparse,hashlib,json,shutil,sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
A=P/'archive-smt-witness-loopback';M=P/'archive-smt-multipoint-stream'
def sources(write=False):
    for base in (A,M):
        for l in (base/'PACKAGE-SHA256.txt').read_text().splitlines():
            h,n=l.split('  ');assert sha(base/n)==h,(base.name,n)
    v=runpy.run_path(str(A/'stage.py'),run_name='prior_p206_stage');v['sources'](False)
    files=[A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'PACKAGE-SHA256.txt',M/'PACKAGE-SHA256.txt',M/'VERIFICATION.json',M/'FIXTURES.json',M/'core/stream.blood',M/'core/pins.blood',
        P/'archive-compact-pruning-proof-wire/generate.py',P/'archive-compact-pruning-proof-wire/source-receipt.json',P/'archive-pruning-wire-utxo-state/utxo-fixture.blood.source',P/'archive-pruning-wire-utxo-state/source-receipt.json',P/'archive-wire-scaled-proof-geometry/source-receipt.json',P/'current-mls-state-gate/state_gate.blood']
    files += [p for p in H.rglob('*')if p.is_file() and p.suffix in ('.blood','.py')]+[H/'FIXTURES.json']
    text=''.join(f'{sha(p)}  {p.relative_to(R)}\n'for p in sorted(set(files)));q=H/'SOURCE-SHA256.txt'
    if write:q.write_text(text)
    else:assert q.read_text()==text,'source pin mismatch'
    print(len(text.splitlines()),'exact additional source pins',flush=True)
def stage(root,write=False):
    v=runpy.run_path(str(A/'stage.py'),run_name='prior_native_stage');v['stage'](root,False)
    w=root/'workspace.blood';m=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
    for n in ('common','server','client'):
        m.remove(n);shutil.rmtree(root/n)
    # Retain exact previous descriptor/full geometry and snapshot verifier;
    # remove unrelated p206-only anchor/context wrappers from temporary stage.
    for n in ('smt_context.blood','received_smt_expected.blood','layout_pins.blood','transport_anchor.blood'):
        (root/'adapter'/n).unlink()
    shutil.copyfile(H/'full_projection.blood',root/'adapter/full_projection.blood')
    d=root/'multi';d.mkdir();m.append('multi')
    for n in ('stream.blood','pins.blood'):shutil.copyfile(M/'core'/n,d/n)
    # Source is unchanged; previous p206 stage already strips Fs-only test
    # manifests and builds pure wire/math package dependencies.
    p=(M/'core/package.blood').read_text().replace('caps:[.Fs]','caps:[]')
    (d/'package.blood').write_text(p)
    for n in ('common','client','server'):
        if (H/n/'package.blood').exists():shutil.copytree(H/n,root/n);m.append(n)
    w.write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
    text=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());q=H/'STAGED-SHA256.txt'
    if write:q.write_text(text)
    else:assert q.read_text()==text,'stage pin mismatch'
    print(len(text.splitlines()),'exact staged source pins',flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--stage-only',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args()
    o.stage_only.mkdir();stage(o.stage_only,o.write_pins)

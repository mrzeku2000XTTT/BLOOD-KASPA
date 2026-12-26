"""Fresh exact-source staging from frozen KIP21 engine and independent actors."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sources(write=False):
    # Validate parent immutable pins separately from new source pins.
    prior=runpy.run_path(str(P/'kip21-smt-proof-stream/verify.py'),run_name='smt_prior_verify');prior['pin'](False)
    files=[P/'kip21-smt-proof-stream'/n for n in ('generate.py','FIXTURES.json','SOURCE-SHA256.txt','STAGED-SHA256.txt','PACKAGE-SHA256.txt','core/smt.blood','verify.py')]
    files += [P/'archive-continuous-pruning-full'/n for n in ('source-receipt.json','verification.log','reproducibility.json')]
    files += [P/'peer-grpc-transport/pkg/grpc/server.blood',P/'node-genesis-dual-service/grpc-handler-accessors.blood',P/'node-genesis-dual-service/PACKAGE-SHA256.txt',P/'block-body-validation/generate.py',P/'archive-ibd-witness-loopback/verify_live.py']
    files += [R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz']
    files += [p for p in H.rglob('*')if p.is_file() and p.suffix in ('.blood','.py') and p.name!='__init__.py']+[H/'FIXTURES.json']
    text=''.join(f'{sha(p)}  {p.relative_to(R)}\n'for p in sorted(set(files)));q=H/'SOURCE-SHA256.txt'
    if write:q.write_text(text)
    else:assert q.read_text()==text,'source pin mismatch'
    print(len(text.splitlines()),'exact additional source pins',flush=True)
def stage(root,write=False,inputs=None):
    v=runpy.run_path(str(P/'kip21-smt-proof-stream/verify.py'),run_name='smt_prior_stage');v['stage'](root,False)
    w=root/'workspace.blood';m=json.loads(w.read_text().split('members: ',1)[1].split(', toolchain:',1)[0])
    for n in ('tests.blood','vectors.blood'):(root/'smt'/n).unlink()
    g=root/'pkg/grpc/server.blood';assert g.read_bytes()==(P/'peer-grpc-transport/pkg/grpc/server.blood').read_bytes();g.write_bytes(g.read_bytes()+b'\n'+(P/'node-genesis-dual-service/grpc-handler-accessors.blood').read_bytes())
    for n in ('core','server','client'):
        if (H/n/'package.blood').exists():shutil.copytree(H/n,root/n);m.append(n)
    w.write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
    text=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());q=H/'STAGED-SHA256.txt'
    if write:q.write_text(text)
    else:assert q.read_text()==text,'stage pin mismatch'
    print(len(text.splitlines()),'exact staged source pins',flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--stage-only',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args()
    o.stage_only.mkdir();stage(o.stage_only,o.write_pins)

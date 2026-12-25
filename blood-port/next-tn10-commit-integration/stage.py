"""Stage the reviewed native candidate CLI and exact existing replay/UTXO plans."""
import argparse,importlib.util,hashlib,json,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(src,w):
    for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
        digest,name=line.split('  ')
        if sha(H.parent/name)!=digest:raise ValueError('Unexpected predecessor source: '+name)
    for rel,pin in [
        ('consensus/src/pipeline/virtual_processor/utxo_validation.rs','dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0'),
        ('consensus/src/pipeline/virtual_processor/processor.rs','dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb')]:
        if sha(src/rel)!=pin:raise ValueError('Unexpected reference source: '+rel)
    r=H.parent/'tn10-unified-candidate-review/stage.py'
    spec=importlib.util.spec_from_file_location('native_candidate_stage',r);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    m.stage(src,w)
    # Only new packages required beyond the existing native candidate workspace.
    modules={'accepted-state':'accepted-tx-state','revision-replay':'storage-revision-replay',
             'journal-state':'journal-state-replay','committed-replay':'committed-utxo-replay',
             'blockstate':'block-state-commitment'}
    for name,folder in modules.items():
        d=w/name;d.mkdir()
        for f in sorted((H.parent/folder).glob('*.blood')):
            if f.name in ('tests.blood','fixtures.blood','host_tests.blood') or f.name.endswith('_tests.blood'):continue
            shutil.copyfile(f,d/f.name)
        if name=='accepted-state':
            # Existing stage's canonical transaction codec is the same namespace
            # but package alias differs; adjust only the manifest.
            p=d/'package.blood';p.write_text(p.read_text().replace('blood_kaspa_tx_hash_lab','kaspa_txcodec'))
    # Test-only synthetic source fixture factory. Extract predecessor's exact
    # fixture definitions and preparation helpers, not its existing tests.
    b=H.parent/'block-state-commitment'
    shutil.copyfile(b/'fixtures.blood',w/'blockstate/fixtures.blood')
    helpers=(b/'tests.blood').read_text().split('test "pure actual independent')[0]
    (w/'blockstate/fixture_only.blood').write_text(helpers+'''
pub fn detached_fixture_plan()->Option<Plan>{
 let .Ok(r)=verified() else{return .None}
 let .Ok(base)=initial() else{return .None}
 let .Ok(p)=prepare(base,0,old_witness(),new_meta(target_id()),r) else{return .None}
 .Some(p)
}
''')
    d=w/'commit-gate';d.mkdir()
    for n in ('package.blood','gate.blood','tests.blood'):shutil.copyfile(H/n,d/n)
    ac=w/'native-acquire';shutil.copyfile(H/'command.blood',ac/'commit_prepare.blood')
    p=ac/'package.blood';s=p.read_text();assert s.count('deps:[')==1;p.write_text(s.replace('deps:[','deps:[Dep{name:"kaspa_tn10_commit_integration",caps:[.Fs]},'))
    p=ac/'bridge.blood';s=p.read_text();needle=' if cmd==.Some("candidate-review")';assert s.count(needle)==1;p.write_text(s.replace(needle,' if cmd==.Some("commit-prepare"){return commit_prepare_command()}\n'+needle))
    p=w/'workspace.blood';s=p.read_text();members=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0]);members+=list(modules)+['commit-gate']
    p.write_text('Workspace {members:'+json.dumps(sorted(set(members)))+',toolchain:"0.0.22"}\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('ws',type=Path);a=p.parse_args();stage(a.src,a.ws)

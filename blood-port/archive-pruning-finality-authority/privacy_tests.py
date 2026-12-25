"""Verify distinct package cannot construct authority/NetworkAdoption or call bypass."""
from pathlib import Path
import os,shutil,sys,tempfile,subprocess
HERE=Path(__file__).resolve().parent;exe=str(Path(sys.argv[1]).resolve())
with tempfile.TemporaryDirectory(prefix='prune-finality-privacy-',dir=os.environ.get('TMPDIR') or HERE.parent.parent.parent) as name:
    root=Path(name);tmp=root/'tmp';tmp.mkdir();core=root/'core';core.mkdir();rogue=root/'rogue';rogue.mkdir()
    env=dict(os.environ,TMPDIR=str(tmp),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
    for p in HERE.glob('*.blood'):
        if not p.name.endswith('_tests.blood'):shutil.copyfile(p,core/p.name)
    (root/'workspace.blood').write_text('Workspace {members:["core","rogue"],toolchain:"0.0.22"}\n')
    (rogue/'package.blood').write_text('Package {name:"untrusted_prune_consumer",src:".",caps:[],deps:[Dep{name:"kaspa_archive_pruning_finality_authority"}]}\n')
    attacks=[('authority','namespace unrelated.consumer\npub fn forge()->kaspa.archive_pruning.Authority{kaspa.archive_pruning.Authority{pin:[],rows:[],past:[],words:0}}\n','privacy_violation: priv struct literal'),('adoption','namespace unrelated.consumer\npub fn forge()->kaspa.archive_pruning.NetworkAdoption{kaspa.archive_pruning.NetworkAdoption{source:[]}}\n','privacy_violation: priv struct literal'),('same_namespace','namespace kaspa.archive_pruning\npub fn forge()->NetworkAdoption{NetworkAdoption{source:[]}}\n','privacy_violation: priv struct literal'),('bypass','namespace unrelated.consumer\npub fn forge(input:[kaspa.archive_pruning.Input])->Result<kaspa.archive_pruning.Authority,kaspa.archive_pruning.Error>{kaspa.archive_pruning.reconstruct(input,move [])}\n','unbound_name: kaspa.archive_pruning.reconstruct')]
    for name,code,expect in attacks:
        (rogue/'forge.blood').write_text(code)
        p=subprocess.run([exe,'check'],cwd=root,env=env,capture_output=True,text=True)
        out=p.stdout+p.stderr;assert p.returncode and expect in out,(name,out)
        print(name+': correctly refused '+expect)

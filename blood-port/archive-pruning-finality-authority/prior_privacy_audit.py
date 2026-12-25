"""Separate-package compile refusal on previously exposed raw archive token and proof helpers."""
from pathlib import Path
import os,shutil,sys,tempfile,subprocess
HERE=Path(__file__).resolve().parent;exe=str(Path(sys.argv[1]).resolve())
ARCHIVE=[('archive_literal','namespace unrelated.consumer\npub fn forge()->kaspa.archive_authority.VerifiedArchive{kaspa.archive_authority.VerifiedArchive{pin:[],profile:.CustomPruning,input:[],contexts:[],past:[],words:0}}\n','privacy_violation: priv struct literal'),('archive_same_namespace','namespace kaspa.archive_authority\npub fn forge()->VerifiedArchive{VerifiedArchive{pin:[],profile:.CustomPruning,input:[],contexts:[],past:[],words:0}}\n','privacy_violation: priv struct literal'),('raw_chain','namespace unrelated.consumer\npub fn bypass(a:kaspa.archive_authority.VerifiedArchive)->bool{kaspa.archive_authority.on_chain(a,0,0)}\n','unbound_name: kaspa.archive_authority.on_chain')]
AUTH=[('raw_prepared','namespace unrelated.consumer\npub fn bypass(b:kaspa.pruningproofstructure.Bundle,p:kaspa.pruningproofstructure.Policy,i:kaspa.pruningproofstructure.ProofInput)->bool{kaspa.pruningproofstructure.prepare_verified(b,p,i).is_ok()}\n','unbound_name: kaspa.pruningproofstructure.prepare_verified'),('raw_reuse','namespace unrelated.consumer\npub fn bypass(b:kaspa.pruningproofstructure.Bundle,p:kaspa.pruningproofstructure.Policy,a:kaspa.pruningproofstructure.Prepared)->bool{kaspa.pruningproofstructure.prepare_same(b,p,a).is_ok()}\n','unbound_name: kaspa.pruningproofstructure.prepare_same')]
AUTHORITY=AUTH+[('raw_authority','namespace unrelated.consumer\npub fn bypass(a:kaspa.pruningproofstructure.AuthorityInput)->bool{kaspa.pruningproofstructure.verify_authority(a,[]).is_ok()}\n','unbound_name: kaspa.pruningproofstructure.verify_authority')]
for package,tests in [('archive-ancestry-authority',ARCHIVE),('archive-header-context',ARCHIVE),('pruning-proof-authentication',AUTH),('pruning-proof-authority',AUTHORITY)]:
    src=HERE.parent/package
    with tempfile.TemporaryDirectory(prefix='prior-privacy-',dir=os.environ.get('TMPDIR') or HERE.parent.parent.parent) as name:
        root=Path(name);tmp=root/'tmp';tmp.mkdir();core=root/'core';core.mkdir();rogue=root/'rogue';rogue.mkdir()
        env=dict(os.environ,TMPDIR=str(tmp),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
        for p in src.glob('*.blood'):
            if not p.name.endswith('_tests.blood'):shutil.copyfile(p,core/p.name)
        (root/'workspace.blood').write_text('Workspace {members:["core","rogue"],toolchain:"0.0.22"}\n')
        import re
        pkg=re.search(r'name:\s*"([^"]+)"',(core/'package.blood').read_text()).group(1)
        (rogue/'package.blood').write_text('Package {name:"untrusted_prior_consumer",src:".",caps:[],deps:[Dep{name:"'+pkg+'"}]}\n')
        for label,source,expect in tests:
            (rogue/'forge.blood').write_text(source)
            p=subprocess.run([exe,'check'],cwd=root,env=env,capture_output=True,text=True);out=p.stdout+p.stderr
            assert p.returncode and expect in out,(package,label,out)
            print(package+'/'+label+': correctly refused '+expect,flush=True)
print('11 intended denials across 4 affected package copies')

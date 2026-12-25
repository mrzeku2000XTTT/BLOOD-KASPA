"""Stage the *unmodified* in-repo native Blood header parser/hash dependency."""
from pathlib import Path
import os, shutil, subprocess, sys, tempfile
here=Path(__file__).resolve().parent
if len(sys.argv)!=3 or sys.argv[2] not in ('vm','native'): raise SystemExit('usage: python run_tests.py BLOOD {vm|native}')
exe=str(Path(sys.argv[1]).resolve())
with tempfile.TemporaryDirectory(prefix='tn14-profile-') as d:
    dst=Path(d); header=dst/'header'; target=dst/'profile'; header.mkdir(); target.mkdir()
    for p in ('package.blood','hash.blood','header.blood','parse.blood'):
        shutil.copyfile(here.parent/'core-workspace'/'header'/p,header/p)
    for p in here.glob('*.blood'): shutil.copyfile(p,target/p.name)
    (dst/'workspace.blood').write_text('Workspace { members:["header","profile"], toolchain:"0.0.22" }\n')
    env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(dst/'cache'),BLOOD_TOOLCHAIN_AUTO='0')
    for args in [['check','profile'],['test','profile','--engine',sys.argv[2],'--timeout','120']]:
        subprocess.run([exe,*args],cwd=dst,env=env,check=True)

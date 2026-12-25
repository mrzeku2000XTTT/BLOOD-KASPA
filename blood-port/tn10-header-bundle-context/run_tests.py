"""Stage source-only tests and separate explicit native scale cases."""
from pathlib import Path
import os,shutil,sys,tempfile,subprocess
HERE=Path(__file__).resolve().parent
exe=str(Path(sys.argv[1]).resolve());engine=sys.argv[2]
assert engine in ("vm","native")
with tempfile.TemporaryDirectory(prefix="archive-authority-",dir=os.environ.get("TMPDIR") or HERE.parent.parent.parent) as name:
    dest=Path(name);tmp=dest/"tmp";tmp.mkdir()
    env=dict(os.environ,TMPDIR=str(tmp),BLOOD_OFFLINE="1",BLOOD_TOOLCHAIN_AUTO="0",BLOOD_NO_VERDICT_CACHE="1")
    for p in HERE.glob("*.blood"):
        if engine=="vm" and p.name in ("native_full_tests.blood","native_bundle_tests.blood"):
            print("VM omits explicit native 251-header real TN10 capture test",flush=True)
            continue
        shutil.copyfile(p,dest/p.name)
    for args in (["check"],["lint"],["test","--engine",engine,"--timeout","180"]):
        subprocess.run([exe,*args],cwd=dest,env=env,check=True)

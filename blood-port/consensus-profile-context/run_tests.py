"""Stage existing source-only packages unchanged."""
from pathlib import Path
import hashlib,os,shutil,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
NAMES=["archive-header-context","consensus-params-activation","transaction-validation"]
engine=sys.argv[2];exe=str(Path(sys.argv[1]).resolve())
assert engine in ("check","vm","native")
with tempfile.TemporaryDirectory(prefix="blood-profile-context-",dir=os.environ.get("TMPDIR") or HERE.parent.parent.parent) as d:
    dst=Path(d);tmp=dst/"tmp";tmp.mkdir()
    env=dict(os.environ,TMPDIR=str(tmp),BLOOD_OFFLINE="1",BLOOD_TOOLCHAIN_AUTO="0",BLOOD_NO_VERDICT_CACHE="1")
    for name in NAMES:
        sub=dst/name;sub.mkdir()
        for p in sorted((HERE.parent/name).glob("*.blood")):
            if not p.is_file() or p.name.endswith("_tests.blood") or p.name=="tests.blood":continue
            shutil.copyfile(p,sub/p.name)
            assert p.read_bytes()==(sub/p.name).read_bytes()
            print(name+"/"+p.name+" sha256="+hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
    sub=dst/"adapter";sub.mkdir()
    for p in HERE.glob("*.blood"):
        if not p.is_file():continue
        if engine=="vm" and p.name=="native_full_tests.blood":
            print("VM omits explicitly larger complete archive proof-context fixtures; smaller actual authentic archives and TN10 diagnostics run",flush=True);continue
        shutil.copyfile(p,sub/p.name)
    (dst/"workspace.blood").write_text("Workspace {members: ["+",".join('"'+x+'"' for x in NAMES+['adapter'])+"] , toolchain: \"0.0.22\"}\n")
    subprocess.run([exe,"check"],cwd=dst,env=env,check=True)
    subprocess.run([exe,"lint","adapter"],cwd=dst,env=env,check=True)
    if engine!="check":subprocess.run([exe,"test","adapter","--engine",engine,"--timeout","180"],cwd=dst,env=env,check=True)

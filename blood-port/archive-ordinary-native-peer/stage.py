"""Exact current-main existing archive peer stage plus scoped known sources.
All changes applied to empty disposable staging paths only. Independent
peer uses original archive decoder/authority graph and only 2 protocol
patches; receiver uses same actual peer graph plus accepted scoped decoder
and architect's published locator adapter. No private fixture in either.
"""
import argparse,hashlib,json,runpy,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def gitblob(p):
 b=p.read_bytes();return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def check_ledger(p,ledger):
 actual={str(f.relative_to(p)):sha(f.read_bytes()) for f in p.rglob('*') if f.is_file()}
 assert actual=={name:h for h,name in [line.split("  ") for line in ledger.read_text().splitlines()]}
def write_exact(p,needle,replacement):
 s=p.read_text();assert s.count(needle)==1
 p.write_text(s.replace(needle,replacement))
def main():
 P=argparse.ArgumentParser();P.add_argument("--repo",type=Path,required=True);P.add_argument("--stage",type=Path,required=True);P.add_argument("--net",type=Path,required=True);P.add_argument("--smt",type=Path,required=True);P.add_argument("--locator",type=Path);P.add_argument("--ordinary",type=Path);P.add_argument("--peer",action="store_true");A=P.parse_args()
 root=A.repo.resolve();out=A.stage.resolve();net=A.net.resolve();smt=A.smt.resolve()
 pin=json.loads((HERE/"PINNED-MAIN.json").read_text())
 for path,h in pin.items():assert gitblob(root/path)==h,path
 paths=[out,net,smt];assert len(set(paths))==3 and all(not p.exists() for p in paths)
 for p in paths:p.mkdir(parents=True)
 lab=root/"blood-port/archive-live-dynamic-receiver"
 stage=runpy.run_path(str(lab/"stage.py"),run_name="original_dynamic_archive_stage")
 stage["sources"](False);stage["stage"](out,net,smt,False)
 check_ledger(out,lab/"STAGED-SHA256.txt")
 # Independent sender code is tested on original parser graph.
 if A.peer:
  subprocess.run(["patch","-p1","--batch","--fuzz=0","--forward","-i",str(HERE/"peer.patch")],cwd=out,check=True)
  check_ledger(out,HERE/"PEER-STAGED-SHA256.txt");return
 ordinary=(A.ordinary or root/"blood-port/ordinary-ibd-native-integration").resolve()
 prev=(ordinary/"canonical-runtime.patch").read_bytes()
 assert sha(prev)=="6212e96cb87adebb0608aaff2aec37f04efddf7cae5fa54b1a19b9462e841f3a"
 # Exact accepted decoder hunk only; no offline review command, extra
 # session patch or change to actual existing provider body policy.
 wire=prev.split(b"--- a/ibd/session.blood",1)[0].replace(b"wire-header/wire.blood",b"wireheader/wire.blood")
 subprocess.run(["patch","-p1","--batch","--fuzz=0","--forward"],input=wire,cwd=out,check=True)
 assert sha((out/"wireheader/wire.blood").read_bytes())=="b5ece142f84dbc6cf03e551f828f5647a1bc73db8065f3e97e772c4699e0fddd"
 loc=(A.locator or root/"blood-port/archive-source-locator-resume").resolve()
 lp=json.loads((HERE/"LOCATOR-GITHUB-PINS.json").read_text())
 for name,x in lp.items():assert gitblob(loc/name)==x["gitBlob"] and sha((loc/name).read_bytes())==x["sha256"],name
 # Respect the architect-owned full dependency ledger. Reuse identical
 # existing production code instead of duplicating its namespaces.
 for r in json.loads((loc/"inputs.json").read_text()):
  assert sha(((root if r["kind"]=="repo" else loc)/r["src"]).read_bytes())==r["sha256"],r["src"]
 a=root/"blood-port/archive-ancestry-authority"
 assert (out/"ghostdag/coloring.blood").read_bytes()==(a/"coloring.blood").read_bytes()
 assert (out/"work/work.blood").read_bytes()==(a/"work.blood").read_bytes()
 d=out/"archive-authority";d.mkdir();shutil.copyfile(a/"authority.blood",d/"authority.blood");shutil.copyfile(loc/"manifests/authority/package.blood",d/"package.blood")
 write_exact(d/"package.blood",'deps:[Dep{name:"kaspa_header_parser"}]','deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_ghostdag_bounded_archive"},Dep{name:"kaspa_block_work"}]')
 d=out/"locator-resume";d.mkdir()
 for name in ["negotiation.blood","pins.blood"]:shutil.copyfile(loc/name,d/name)
 shutil.copyfile(loc/"manifests/app/package.blood",d/"package.blood")
 write_exact(out/"workspace.blood",'"dynamic-receiver"]','"dynamic-receiver","archive-authority","locator-resume"]')
 write_exact(out/"dynamic-receiver/package.blood",'deps:[','deps:[Dep{name:"kaspa_archive_locator_resume"},Dep{name:"kaspa_archive_ancestry_authority"},')
 for patch in ("peer.patch","receiver.patch"):
  subprocess.run(["patch","-p1","--batch","--fuzz=0","--forward","-i",str(HERE/patch)],cwd=out,check=True)
 check_ledger(out,HERE/"RECEIVER-STAGED-SHA256.txt")
if __name__=="__main__":main()

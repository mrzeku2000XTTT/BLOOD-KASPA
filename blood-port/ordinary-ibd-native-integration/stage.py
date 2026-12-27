"""Opt-in exact canonical native stage; no tracked upstream file is edited."""
import argparse,hashlib,importlib.util,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
P=argparse.ArgumentParser();P.add_argument("--blood-port",type=Path,default=HERE.parent);P.add_argument("--out",type=Path,required=True);A=P.parse_args()
root=A.blood_port.resolve();dst=A.out.resolve()
src=root/"tn10-unified-genesis-ibd-completion"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
assert blob(src/"stage.py")=="f3419d3cf74b76de55dc70cb80573219802393a4"
assert blob(src/"STAGED-SHA256.txt")=="bf2821db988b0ad196a3fc7d5079fb6e9c8a9d84"
assert blob(src/"app/ordinary_observation.blood")=="fb87ee95ea940e38f36f1dfeb192a738e9ac2aef"
dst.mkdir(parents=True,exist_ok=False)
sp=importlib.util.spec_from_file_location("canonical_frozen_runtime",src/"stage.py")
mod=importlib.util.module_from_spec(sp);sys.modules[sp.name]=mod;sp.loader.exec_module(mod);mod.stage(dst)
frozen={n:d for d,n in [l.split("  ") for l in (src/"STAGED-SHA256.txt").read_text().splitlines()]}
assert len(frozen)==402
for n,d in frozen.items():assert sha(dst/n)==d,n
patch=HERE/"canonical-runtime.patch"
assert sha(patch)=="6212e96cb87adebb0608aaff2aec37f04efddf7cae5fa54b1a19b9462e841f3a"
subprocess.run(["patch","-p1","--batch","--fuzz=0","--forward","-i",str(patch)],cwd=dst,check=True)
for name,path in [("archived_entry.blood","native-node/archived_entry.blood"),("archived_review.blood","proof-reference/archived_review.blood")]:
    shutil.copyfile(HERE/name,dst/path)
# Exact bytes of the separately compiled full native executable's input
# sources, not just a successful textual patch.
expected={"wire-header/wire.blood":"b5ece142f84dbc6cf03e551f828f5647a1bc73db8065f3e97e772c4699e0fddd",
          "ibd/session.blood":"17224f95694aca72464a3c4467eb66618693cdadd95ab9424ce6d42d81006abe",
          "native-node/unified_entry.blood":"f8339bca0d556a7c880a4268e621dd576b75996432058fcb446b931f2a2c4aad",
          "native-node/archived_entry.blood":"921308508b9ef58807825e1a9c476b7d76b8a44f0c44fdf94b0a93e5907299a6",
          "proof-reference/archived_review.blood":"450ffbbb5307dc1c1008bcd81e10f4a105932443386cc6b1bf8941077911acd0"}
for n,d in frozen.items():assert sha(dst/n)==expected.get(n,d),n
for n,d in expected.items():assert sha(dst/n)==d,n
print("402 original stage fingerprints checked; 3 existing + 2 new paths match the actual tested candidate.")

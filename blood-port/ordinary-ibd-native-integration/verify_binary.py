"""Actual canonical unified node entry-process controls; no network action."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument("--bin",required=True,type=Path);P.add_argument("--archive",required=True,type=Path);P.add_argument("--receipt",required=True,type=Path);A=P.parse_args()
def sha(data):return hashlib.sha256(data).hexdigest()
binary=A.bin.resolve(strict=True);raw=A.archive.read_bytes()
assert sha(raw)=="ba73e52d213731c1989be9a342622b4dc27d69bc9f3b82fa9a905a1a5c6fa0cd"
records=[]
with tempfile.TemporaryDirectory(dir=A.receipt.parent.resolve(),prefix="private-controls-") as td:
    w=Path(td);(w/"archive").write_bytes(raw)
    (w/"tampered").write_bytes(raw[:-1]+bytes([raw[-1]^1]))
    (w/"truncated").write_bytes(raw[:518578])
    (w/"large").write_bytes(raw+b"\0")
    (w/"alias").symlink_to("archive")
    def snapshot():return {x.name:("link:"+str(x.readlink()) if x.is_symlink() else sha(x.read_bytes())) for x in sorted(w.iterdir())}
    before=snapshot()
    for args,ok in [(["10","archive"],True),(["11","archive"],True),(["11","tampered"],False),(["11","truncated"],False),(["11","large"],False),(["11","alias"],False),(["12","archive"],False),(["11","archive","unexpected"],False),(["11"],False),(["10","absent"],False)]:
        cmd=[str(binary),"--offline-header-boundary-review",*args]
        c=subprocess.run(cmd,cwd=w,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
        assert (c.returncode==0)==ok,(args,c.returncode,c.stdout,c.stderr)
        if ok:assert json.loads(c.stdout)=={"protocol":int(args[0]),"scope":"pinned historical reconstructed wire","headers":1198,"chunks":[1025,173],"acks":2,"atHeaderGate":True,"generic1025Refused":True,"antipast1025Refused":True,"stateWrite":False,"currentSynced":False}
        else:assert c.returncode==2 and not c.stdout and c.stderr.strip(),(args,c.stdout,c.stderr)
        assert snapshot()==before
        records.append({"args":args,"expected_ok":ok,"return_code":c.returncode,"stdout":c.stdout,"stderr":c.stderr})
        print(args,c.returncode,flush=True)
A.receipt.write_text(json.dumps({"binary_sha256":sha(binary.read_bytes()),"archive_sha256":sha(raw),"checks":records,"private_inputs_unchanged":True,"accepted_current_headers":0,"current_admission":False,"live_sync":False,"reference_commit":"2607c4629fe3eddad4e957247c6955358fc96e04","scope":"same canonical frozen native node, development-only archived receiver review command; no network or authority"},indent=2)+"\n")

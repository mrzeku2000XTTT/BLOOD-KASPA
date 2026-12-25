"""Re-run actual CLI isolation on public independent fixture manifests."""
import gzip,json,runpy,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
exe=Path(sys.argv[1]).resolve()
def run(args,want=0,data=None,needle=None):
    r=subprocess.run([str(exe),*args],input=data,capture_output=True,timeout=90)
    assert r.returncode==want,(args[0],r.returncode,r.stderr)
    if needle: assert needle.encode() in r.stdout
vectors={x["hash"]:x["preimage_hex"] for x in json.loads((root/"blood-port/live-header-fixtures/fixtures/expected-vectors.json").read_text())}
headers=json.loads((root/"blood-port/block-validation/fixture-manifest.json").read_text())["records"]
count=0
for h in headers:
    if "block_level" not in h: continue
    run(["validate-header-isolation",str(h["now_ms"]),vectors[h["id"]],h["id"]],needle=f"level={h['block_level']}")
    count+=1
first=next(h for h in headers if "block_level" in h)
run(["validate-header-isolation",str(first["now_ms"]-1),vectors[first["id"]],first["id"]],2)
run(["validate-header-isolation",str(first["now_ms"]),vectors[first["id"]],"00"*32],2)
print(f"PASS: {count} public TN10 header isolation proofs + future and identity rejections")
tx=runpy.run_path(str(root/"blood-port/cli-replay/replay_go_bodies.py"),run_name="body_smoke")["tx"]
records=json.loads((root/"blood-port/block-body-validation/fixture-manifest.json").read_text())
count=0
for rec in records:
    if rec["archive"] is None: continue
    arch=rec["archive"]
    with gzip.open(root/arch["file"],"rt") as f:
        next(f);next(f)
        for i,line in enumerate(f,1):
            if i==arch["row"]: d=json.loads(line);break
        else: raise AssertionError("missing archive row")
    raw=[tx(t).hex() for t in d["transactions"]]
    row=rec["root"]+" "+" ".join(raw)+"\n"
    run(["validate-body-isolation"],data=row.encode(),needle="PASS")
    run(["validate-body-isolation"],2,data=("00"*32+" "+" ".join(raw)+"\n").encode())
    count+=1
run(["validate-body-isolation"],2,data=b"")
print(f"PASS: {count} original Go-origin block body isolated rule cases + {count} wrong root rejections + empty input")

"""Read actual independent unified native captured-source fixtures.
No external network, no writes to existing or copied current state.
"""
import hashlib,json,shutil,stat,subprocess,sys
from pathlib import Path
exe=Path(sys.argv[1]);d=Path(sys.argv[2]);d.mkdir(exist_ok=False)
m=json.loads(Path(sys.argv[3]).read_text())
sha=lambda b:hashlib.sha256(b).hexdigest()
for i,n in enumerate((24,32)):
    src=Path(sys.argv[4+i]).resolve();dst=d/f'capture{n}';dst.mkdir();prefix=dst/'node'
    files={}
    for p in sorted(src.parent.glob(src.name+'-*')):
        assert stat.S_ISREG(p.lstat().st_mode)and p.stat().st_size<=16777216
        name='node'+p.name[len(src.name):];q=dst/name;shutil.copyfile(p,q);files[name]=(p,sha(p.read_bytes()))
    assert 16<=len(files)<=256
    def check():
        for name,(p,h)in files.items():assert sha(p.read_bytes())==h and sha((dst/name).read_bytes())==h
        assert len(list(dst.iterdir()))==len(files)
    check()
    x=m['current'][i];assert (dst/'node-sync-active').read_bytes()[8:40].hex()==x['generation']
    assert sha((dst/'node-catalog-active.manifest').read_bytes())==x['catalogue']
    assert sha((dst/'node-genesis').read_bytes())==m['local']['local_image_pin']
    r=subprocess.run([str(exe),str(n),str(prefix)],capture_output=True,timeout=1200)
    expect=b'CURRENT24_LOCAL_GENESIS_EXACT_BODY_ISOLATED_IMPORT_REFUSED\n'if n==24 else b'CURRENT32_LOCAL_GENESIS_EXACT_BODY_MISSING_IMPORT_REFUSED\n'
    assert r.returncode==0 and r.stdout==expect,(r.returncode,r.stdout,r.stderr)
    check()
    agg=sha(b''.join(k.encode()+b'\0'+bytes.fromhex(v[1])for k,v in sorted(files.items())))
    print(f'Actual native {n}-source readiness verified: {len(files)} current files unchanged, aggregate {agg}, receipt {x["review_pin"]}; exact local genesis artifact and current import refusal.',flush=True)

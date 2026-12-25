"""Generate deterministic public vectors; independent Python int/bytes ordering oracle."""
from pathlib import Path
from random import Random
import json
rng=Random(230)
def cmp(a,b): return (a>b)-(a<b)
def fmt(b): return "["+",".join(str(x) for x in b)+"]"
records=[]
# Exact edge cases at the 64- and 128-bit limb boundaries, and max Uint192.
for a,b in [(0,0),(0,1),(2**64-1,2**64),(2**128-1,2**128),(2**192-2,2**192-1),(2**192-1,0)]:
    records.append((a,b,rng.randbytes(32),rng.randbytes(32)))
# Fully random; equal-work ties; common high limb; common 128 highest bits; identical.
for i in range(40):
    a=rng.randrange(2**192)
    if i%5==0: b=a
    elif i%5==1: b=(a&~(2**64-1)) | rng.randrange(2**64)
    elif i%5==2: b=(a&~(2**128-1)) | rng.randrange(2**128)
    elif i%5==3: b=rng.randrange(2**192)
    else: b=a
    ah=rng.randbytes(32); bh=ah if i%5==4 else rng.randbytes(32)
    records.append((a,b,ah,bh))
rows=[]; source=["namespace kaspa.order\n"]
for i,(a,b,ah,bh) in enumerate(records):
    aw=a.to_bytes(24,"little"); bw=b.to_bytes(24,"little")
    expected=cmp((a,ah),(b,bh))
    rows.append(dict(aw_le=aw.hex(),bw_le=bw.hex(),ah=ah.hex(),bh=bh.hex(),expected=expected))
    source.append(f'test "oracle comparator {i:02d}" {{\n    assert compare({fmt(aw)}, {fmt(ah)}, {fmt(bw)}, {fmt(bh)}) == .Some({expected})\n    assert compare({fmt(bw)}, {fmt(bh)}, {fmt(aw)}, {fmt(ah)}) == .Some({-expected})\n}}\n')
Path("oracle_tests.blood").write_text("\n".join(source))
Path("oracle_vectors.json").write_text(json.dumps(rows,indent=2)+"\n")

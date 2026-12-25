"""Independent pinned Rust arithmetic model; emits bounded public fixtures."""
import argparse
import pathlib
import random

DEST=pathlib.Path(__file__).with_name("work_tests.blood")
MASK=(1<<256)-1
CAP=(1<<192)-1

def result(t):
    if t is None or t == 0 or t >= MASK: return None
    # Independent formulation follows Rust's complement identity, not the
    # Blood implementation's widened dividend.
    q=((MASK ^ t)//(t+1))+1
    return q if q<=CAP else None

def decode(b):
    e,m=b>>24,b&0xffffff
    if e>34: return None
    if e<=3: m = m>>(8*(3-e)); s=0
    else: s=8*(e-3)
    if m>0x7fffff: return 0
    # Rust drops high bits of the Uint256 shift; use modulo not bitwise ops.
    return (m * (2**s)) % (1<<256)

def arr(x,n): return str(list(x.to_bytes(n,"big")))
def fixture_line(bits):
    y=result(decode(bits))
    if y is None: return f"    assert calc_work_be({bits}u32) is .None"
    return f"    assert has_work(calc_work_be({bits}u32), {arr(y,24)})"

def targetline(x):
    y=result(x)
    if y is None: return f"    assert calc_target_work_be({arr(x,32)}) is .None"
    return f"    assert has_work(calc_target_work_be({arr(x,32)}), {arr(y,24)})"

def emit():
    chunks=["// Generated from independent Python integer formulas; public data only.",
    "namespace kaspa.blockwork\n",
    "fn has_work(value: Option<Vec<u8>>, expected: Vec<u8>) -> bool {\n    let .Some(actual) = value else { return false }\n    actual == expected\n}"]
    # Genesis values and archived TN10 values.
    bits=[("genesis_mainnet",486722099),("genesis_testnet",0x1e7fffff),
          ("genesis_simnet",0x207fffff),("genesis_devnet",0x1e21bc1c),
          ("archive_tn10_a",503787339),("archive_tn10_b",503787567),
          ("archive_tn10_c",503788694)]
    for label,b in bits:
        chunks.append(f'test "{label}" {{\n{fixture_line(b)}\n}}')
    malformed=[0,0x03800000,0x1d800000,0xff123456,0x23000000,0x22000100,0x22123400,
               0x21010000,0x0900ffff,0x09010000,0x09010001,0x08ffffff,0x017fffff,
               0x20008000,0x2100ffff,0x220000ff,0x22123456,0x21008000,0x1d00ffff]
    for b in malformed:
        chunks.append(f'test "compact {b:08x}" {{\n{fixture_line(b)}\n}}')
    cases=[0,1,(1<<63),(1<<64)-2,(1<<64)-1,(1<<64),(1<<64)+1,
           (1<<128)-1,1<<128,(1<<192)-1,1<<192,
           (1<<255)-1,1<<255,(1<<255)+1,MASK-1,MASK]
    for x in cases:
        chunks.append(f'test "target {x:x}" {{\n{targetline(x)}\n}}')
    for n in (0,1,31,33,256):
        chunks.append(f'test "reject wrong width {n}" {{\n    assert calc_target_work_be(Vec.filled({n},0u8)) is .None\n}}')
    # Every exponent and contrasting mantissas, plus deterministic random values.
    rng=random.Random(1229)
    compact=[(e<<24)|m for e in range(35) for m in (0,1,0x7f,0x80,0xff,0x100,0xffff,0x10000,0x7fffff,0x800000,0xffffff)]
    compact.extend((rng.randrange(256)<<24)|rng.randrange(1<<24) for _ in range(50))
    for i in range(0,len(compact),16):
        chunks.append(f'test "compact sweep {i}" {{\n'+"\n".join(fixture_line(b) for b in compact[i:i+16])+"\n}")
    targets=[rng.getrandbits(w) for w in range(56,257,4)]
    for i in range(0,len(targets),12):
        chunks.append(f'test "target sweep {i}" {{\n'+"\n".join(targetline(x) for x in targets[i:i+12])+"\n}")
    # Cover level_work bounds, with level 0 and threshold for MAX_WORK_LEVEL.
    levels=[(0,0),(0,255),(1,255),(1,128),(127,255),(128,255),(129,255),(255,255),(255,0)]
    levels += [(e,m) for e in (0,1,2,63,64,127,128,255) for m in (0,63,127,128,200,255)]
    for i in range(0,len(levels),10):
        text=[]
        for l,m in levels[i:i+10]:
            w=0 if l==0 else 1<<min(l+256-m,128)
            text.append(f"    assert level_work_be({l},{m}) == {arr(w,24)}")
        chunks.append(f'test "level sweep {i}" {{\n'+"\n".join(text)+"\n}")
    return "\n\n".join(chunks)+"\n"

p=argparse.ArgumentParser()
p.add_argument("--check",action="store_true")
if p.parse_args().check:
    if DEST.read_text()!=emit(): raise SystemExit("fixture mismatch")
    print("fixture check passed")
else: DEST.write_text(emit())

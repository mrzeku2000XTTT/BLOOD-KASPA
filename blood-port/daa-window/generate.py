"""Independent Python integer formula, bounded public synthetic DAA rows only."""
from pathlib import Path
import random
import argparse
MASK=(1<<256)-1
CAP=(1<<255)-1
DEST=Path(__file__).with_name("daa_tests.blood")

def decode(bits):
 e,m=bits>>24,bits&0xffffff
 if e>34: return None
 if e<=3: m >>= 8*(3-e); shift=0
 else: shift=8*(e-3)
 t=(m<<shift)% (1<<256) if m<=0x7fffff else 0
 return t if 0<t<=CAP else None

def encode(x):
 n=(x.bit_length()+7)//8
 m=x<<(8*(3-n)) if n<=3 else x>>(8*(n-3))
 if m&0x800000: m>>=8; n+=1
 return n<<24|m

def array(n,w): return str(list(n.to_bytes(w,"big")))
def identifier(i): return str(list(i.to_bytes(8,"little")+bytes(24)))
def key(row):
 i,w,hi,t,b=row
 return (t,(hi<<184)+w,i.to_bytes(8,"little")+bytes(24))

def oracle(rows):
 r=min(rows,key=key)
 targets=[decode(x[-1]) for x in rows if x!=r]
 assert len(targets)==len(rows)-1
 avg=sum(targets)//len(targets)
 measured=max(1,max(x[3] for x in rows)-r[3])
 expected=4000*len(targets)
 adjusted=min((avg*measured)//expected,CAP)
 return encode(adjusted),r[0],measured,expected,avg,adjusted

def assertion(rows,call):
 b,r,t,e,a,z=oracle(rows)
 return f'''    let .Some(res) = {call} else {{ assert false; return }}
    assert !res.used_fallback
    assert res.bits == {b}
    assert res.removed_id == {identifier(r)}
    assert res.measured_ms == {t}
    assert res.expected_ms == {e}
    assert res.averaged_target_be == {array(a,32)}
    assert res.adjusted_target_be == {array(z,32)}
'''

code=['''// Generated public synthetic window vectors, independent Python reference.
namespace kaspa.daa_window

fn row(id: u64, work: u64, high: u8, timestamp: u64, bits: u32) -> WindowRow {
    let digest: Vec<u8> = Vec.filled(32,0u8)
    let blue: Vec<u8> = Vec.filled(24,0u8)
    blue[0]=high
    for i in 0..8 {
        digest[i]=((id>>(8*i))&255).to_u8()
        blue[23-i]=((work>>(8*i))&255).to_u8()
    }
    WindowRow {timestamp_ms:timestamp,bits:bits,block_id:move digest,blue_work_be:move blue}
}

fn make_rows(count: u64, bits: u32) -> Vec<WindowRow> {
    let out: Vec<WindowRow> = []
    for i in 0..count { out.push(row(i+1,i+1,0,4000*i,bits)) }
    out
}
''']
bits=0x1d02ca33
code.append(f'''test "startup empty window uses genesis bits" {{
    let .Some(r) = mainnet_sampled_bits([],0,true) else {{ assert false; return }}
    assert r.used_fallback
    assert r.bits==486722099
    assert r.removed_id.len()==0
    assert r.averaged_target_be.len()==0
    assert r.adjusted_target_be.len()==0
    assert r.measured_ms==0 && r.expected_ms==0
}}
test "startup 149 rows selected parent bits unchanged" {{
    let .Some(r) = mainnet_sampled_bits(make_rows(149,{bits}),{0x04001234},false) else {{ assert false; return }}
    assert r.used_fallback
    assert r.bits=={0x04001234}
}}
test "reject malformed fallback" {{
    assert mainnet_sampled_bits([],0,false) is .None
}}
''')
for count in (150,661):
 rows=[(i+1,i+1,0,4000*i,bits) for i in range(count)]
 code.append(f'test "mainnet regular {count} rows" {{\n'+assertion(rows,f'mainnet_sampled_bits(make_rows({count},{bits}),0,false)')+"}")
# Make a window that hits the wide (256+63) bit product, then caps.
b=0x207fffff
rows=[(i+1,i+1,0,4000*i,b) for i in range(661)]
rows[-1]=(661,661,0,2**64-1,b)
code.append(f'''test "full window wide multiplication with cap" {{
    let window = make_rows(661,{b})
    window[660].timestamp_ms=18446744073709551615
'''+assertion(rows,'mainnet_sampled_bits(window,0,false)')+"}")
# The tied minimum is by blue_work then raw hash, not insertion index or target bits.
rows=[(1,1,1,0,bits),(258,9,0,0,0x1e00f456),(2,9,0,0,0x1d00abcd),(256,9,0,0,0x1c123456)]
rows += [(i+400,i+1,0,4000*i,bits) for i in range(1,147)]
assert len(rows)==150
def code_rows(rows):
 return "\n".join("    window.push(row("+",".join(map(str,r))+"))" for r in rows)
for name,r in (("timestamp ties use uint192 and lexical raw hash",rows),("row order independence",list(reversed(rows)))):
 code.append(f'test "{name}" {{\n    let window: Vec<WindowRow> = []\n'+code_rows(r)+"\n"+assertion(r,'mainnet_sampled_bits(window,0,false)')+"}")
# Tests of the internal numerical calculation without needing public mainnet minimum.
small=[
 ("division before multiplication",[(1,1,0,0,encode(10)),(2,2,0,8000,encode(5)),(3,3,0,16000,encode(8))]),
 ("all timestamps equal floor one ms",[(1,1,0,5,encode(1)),(2,2,0,5,encode(1))]),
 ("target near limit wide but uncapped",[(1,1,0,3,b),(2,2,0,4002,b)])
]
rng=random.Random(88102)
for round in range(32):
 rows=[(i+1,rng.randrange(1<<63),rng.randrange(256),rng.randrange((1<<64) if round%2 else 40001),rng.randrange(0x18010000,0x1f7fffff)) for i in range(6)]
 # deterministic legal compact targets only, without retrying any header.
 rows=[r if decode(r[-1]) is not None else r[:-1]+(bits,) for r in rows]
 small.append((f"arithmetic random {round}",rows))
for name,rows in small:
 code.append(f'test "{name}" {{\n    let window: Vec<WindowRow> = []\n'+code_rows(rows)+"\n"+assertion(rows,'evaluate(window,0,false,2)')+"}")
code.append(f'''test "window bounds" {{
    assert mainnet_sampled_bits(make_rows(662,{bits}),{bits},false) is .None
    assert evaluate(make_rows(2,{bits}),{bits},false,1) is .None
}}
test "duplicate identity rejected" {{
    let w = make_rows(2,{bits})
    w[1].block_id[0]=w[0].block_id[0]
    assert mainnet_sampled_bits(w,{bits},false) is .None
}}
test "wrong field widths rejected" {{
    let w = make_rows(1,{bits})
    w[0].blue_work_be=[]
    assert mainnet_sampled_bits(w,{bits},false) is .None
    w[0].blue_work_be=Vec.filled(24,0u8)
    w[0].block_id=[]
    assert mainnet_sampled_bits(w,{bits},false) is .None
}}
test "unsupported compact target data rejected" {{
    let w = make_rows(1,{bits})
    w[0].bits=0
    assert mainnet_sampled_bits(w,{bits},false) is .None
    w[0].bits=0x1d800000
    assert mainnet_sampled_bits(w,{bits},false) is .None
    w[0].bits=0x23000000
    assert mainnet_sampled_bits(w,{bits},false) is .None
    w[0].bits=0x21008000
    assert mainnet_sampled_bits(w,{bits},false) is .None
}}
''')
text="\n\n".join(code)+"\n"
p=argparse.ArgumentParser()
p.add_argument("--check",action="store_true")
if p.parse_args().check:
 assert DEST.read_text()==text, "fixtures differ"
 print("fixture check passed")
else: DEST.write_text(text)

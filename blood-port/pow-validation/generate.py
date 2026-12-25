"""Offline fixtures from published Rust matrix test + archived actual headers.

Oracle uses stdlib BLAKE2b and independent libnettle SHA3 permutation with
SP800-185 cSHAKE prefix construction, not Blood's initialized-state constants.
No execution of a network node and no candidate/nonce searching.
"""
import ctypes
import ctypes.util
import json
import struct
import hashlib
import re
from pathlib import Path
import argparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
P=argparse.ArgumentParser()
P.add_argument("--check",action="store_true")
args=P.parse_args()
lib=ctypes.CDLL(ctypes.util.find_library("nettle"))
permute=lib.nettle_sha3_permute
A=ctypes.c_uint64*25
permute.argtypes=[ctypes.POINTER(A)]
permute.restype=None
RATE=136
MASK=(1<<64)-1

def left_encode(n):
    r=n.to_bytes(max(1,(n.bit_length()+7)//8),"big")
    return bytes([len(r)])+r
def encode_string(b): return left_encode(len(b)*8)+b

def cshake(domain,data,n=32):
    assert 0<len(domain) and n<=RATE
    header=left_encode(RATE)+encode_string(b"")+encode_string(domain)
    stream=header+b"\0"*((-len(header))%RATE)+data+b"\x04"
    stream+=b"\0"*((-len(stream))%RATE)
    stream=stream[:-1]+bytes([stream[-1]|128])
    state=A(*([0]*25))
    for k in range(0,len(stream),RATE):
        for i,w in enumerate(struct.unpack("<17Q",stream[k:k+RATE])): state[i]^=w
        permute(ctypes.byref(state))
    return struct.pack("<25Q",*state)[:n]

def rol(n,s): return ((n<<s)|(n>>(64-s)))&MASK
def rand(s):
    a,b,c,d=s
    res=(a+rol((a+d)&MASK,23))&MASK
    c^=a; d^=b; b^=c; a^=d; c^=(s[1]<<17)&MASK; d=rol(d,45)
    s[:]=[a,b,c,d]
    return res

def rank(m):
    # Independently written equivalent floating elimination with pivot order.
    a=[list(map(float,row)) for row in m]
    active=list(range(64))
    for col in range(64):
        pivot=next((i for i in active if abs(a[i][col])>1e-9),None)
        if pivot is None: continue
        active.remove(pivot)
        p=a[pivot][col]
        a[pivot][col+1:]=[x/p for x in a[pivot][col+1:]]
        for i in range(64):
            coeff=a[i][col]
            if i!=pivot and abs(coeff)>1e-9:
                a[i][col+1:]=[x-y*coeff for x,y in zip(a[i][col+1:],a[pivot][col+1:])]
    return 64-len(active)

def matrix(pre):
    s=list(struct.unpack("<4Q",pre))
    if not any(s): raise ValueError("zero seed")
    for iteration in range(1,9):
        nibbles=[]
        for _ in range(256):
            word=rand(s)
            nibbles.extend((word>>(4*i))&15 for i in range(16))
        m=[nibbles[i:i+64] for i in range(0,4096,64)]
        if rank(m)==64: return m,iteration
    raise ValueError("matrix bound")

def heavy(m,digest):
    v=[int(x,16) for x in digest.hex()]
    p=[sum(a*b for a,b in zip(row,v))>>10 for row in m]
    product=bytes(((p[2*i]<<4)|p[2*i+1])^digest[i] for i in range(32))
    return cshake(b"HeavyHash",product)

def pow_value(pre,stamp,nonce):
    m,n=matrix(pre)
    digest=cshake(b"ProofOfWorkHash",pre+struct.pack("<Q",stamp)+bytes(32)+struct.pack("<Q",nonce))
    return heavy(m,digest),n

def decode(b):
    e,m=b>>24,b&0xffffff
    if e<=3: m >>= 8*(3-e); shift=0
    else: shift=8*(e-3)
    return 0 if m>0x7fffff else (m<<shift)%(1<<256)

def le(n,width):return int(n).to_bytes(width,"little")
def binary(s):return bytes.fromhex(s)
def header_bytes(h,override=False):
    b=le(h["version"],2)+le(len(h["parents"]),8)
    for level in h["parents"]:
        b+=le(len(level["parentHashes"]),8)+b"".join(map(binary,level["parentHashes"]))
    for key in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"):b+=binary(h[key])
    b+=le(0 if override else h["timestamp"],8)+le(h["bits"],4)+le(0 if override else h["nonce"],8)
    b+=le(h["daaScore"],8)+le(h["blueScore"],8)
    work=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0")
    b+=le(len(work),8)+work+binary(h["pruningPoint"])
    return b

def arr(b): return str(list(b))
def hdr(h):
    fields=[("version",h["version"]),("level_counts",arr(len(l["parentHashes"]) for l in h["parents"])),
            ("parents",arr(b"".join(binary(x) for l in h["parents"] for x in l["parentHashes"]))),
            ("hash_merkle_root",arr(binary(h["hashMerkleRoot"]))),
            ("accepted_id_merkle_root",arr(binary(h["acceptedIdMerkleRoot"]))),
            ("utxo_commitment",arr(binary(h["utxoCommitment"]))),
            ("timestamp",h["timestamp"]),("bits",h["bits"]),("nonce",h["nonce"]),
            ("daa_score",h["daaScore"]),("blue_score",h["blueScore"]),
            ("blue_work_be",arr(int(h["blueWork"],16).to_bytes(24,"big").rjust(24,b"\0"))),("pruning_point",arr(binary(h["pruningPoint"])))]
    return "kaspa.header.Header {"+", ".join(f"{k}: {v}" for k,v in fields)+"}"

def verify_upstream_matrix():
    src=(ROOT/"consensus/pow/src/matrix.rs").read_text()
    pattern=r"let expected_hash = Hash::from_bytes\(\[\s*(.*?)\]\);\s*#\[rustfmt::skip\]\s*let test_matrix = Matrix\(\[(.*?)\]\);\s*let hash = Hash::from_bytes\(\[(.*?)\]\)"
    match=re.search(pattern,src,re.S)
    expected=bytes(map(int,re.findall(r"\d+",match[1])))
    m=list(map(int,re.findall(r"\d+",match[2])))
    h=bytes(map(int,re.findall(r"\d+",match[3])))
    assert len(m)==4096 and len(h)==len(expected)==32
    assert heavy([m[i:i+64] for i in range(0,4096,64)],h)==expected
    return m,h,expected

# Published fixed custom-cSHAKE sample from NIST SP800-185.
assert cshake(b"Email Signature",bytes(range(4))).hex()=="d008828e2b80ac9d2218ffee1d070c48b8e4c87bff32c9699d5b6896eee0edd1"
m,h,expected=verify_upstream_matrix()
test=["// Generated public fixed vectors only.\nnamespace kaspa.pow_validation\n",
      f'test "upstream fixed matrix golden heavy hash" {{\n    let matrix: Vec<u8> = {arr(m)}\n    let input: Vec<u8> = {arr(h)}\n    let want: Vec<u8> = {arr(expected)}\n    assert heavy_with_matrix(input,matrix)==want\n}}']
for name in ("pow","heavy"):
    data=bytes([42]*32); time=5435345234; nonce=432432432
    expected=cshake(b"ProofOfWorkHash",data+struct.pack("<Q",time)+bytes(32)+struct.pack("<Q",nonce)) if name=="pow" else cshake(b"HeavyHash",data)
    line=f"pow_hash(input,{time},{nonce})" if name=="pow" else "k_heavy_hash(input)"
    test.append(f'test "{name} cshake reference" {{\n    let input: Vec<u8> = {arr(data)}\n    let want: Vec<u8> = {arr(expected)}\n    assert {line}==want\n}}')
base=ROOT/"blood-port/live-header-fixtures/fixtures"
j=json.loads((base/"tn10-headers.json").read_text())
allheaders=[] # per-hash projections known incomplete, not valid archived header fixtures
extra=json.loads((base/"tn10-getblocks.json").read_text())["capture"]["response"]["blocks"]
allheaders+=extra
seen=set(); count=0
for b in allheaders:
    h=b["header"]; supplied=b["verboseData"]["hash"]
    if supplied in seen: continue
    seen.add(supplied)
    computed=hashlib.blake2b(header_bytes(h),digest_size=32,key=b"BlockHash").hexdigest()
    assert supplied==computed,(supplied,computed)
    pre=hashlib.blake2b(header_bytes(h,True),digest_size=32,key=b"BlockHash").digest()
    v,n=pow_value(pre,int(h["timestamp"]),int(h["nonce"]))
    ok=int.from_bytes(v,"little")<=decode(h["bits"])
    assert ok,(supplied,v.hex(),h["bits"],n)
    print(f"archive {count} {supplied} pre={pre.hex()} pow={v.hex()} attempts={n}")
    test.append(f'''test "archive header {count}" {{
    let h = {hdr(h)}
    let .Some(p) = check_claimed_header(h,{arr(binary(supplied))}) else {{ assert false; return }}
    assert p.pre_pow == {arr(pre)}
    assert p.pow_le == {arr(v)}
    assert p.passed
}}''')
    if count==0:
        # Single predetermined malformed time, same archived nonce; no search.
        h=dict(h); h["timestamp"]=str(int(h["timestamp"])+1)
        v,_=pow_value(pre,int(h["timestamp"]),int(h["nonce"]))
        ok=int.from_bytes(v,"little")<=decode(h["bits"])
        assert not ok
        test.append(f'''test "archive timestamp mutation negative" {{
    let h = {hdr(h)}
    let .Some(p) = check_header(h) else {{ assert false; return }}
    assert p.pre_pow == {arr(pre)}
    assert p.pow_le == {arr(v)}
    assert !p.passed
    assert check_claimed_header(h,{arr(binary(supplied))}) is .None
}}''')
        test.append(f'''test "archive impossible claimed target rejected" {{
    let h = {hdr(dict(h,bits=0))}
    assert check_header(h) is .None
}}''')
    count+=1
for entry in j["blocks"]:
    b=entry["response"]; h=b["header"]; supplied=b["verboseData"]["hash"]
    observed=hashlib.blake2b(header_bytes(h),digest_size=32,key=b"BlockHash").hexdigest()
    assert observed!=supplied
    test.append(f'''test "reject incomplete projection {supplied[:12]}" {{
    let h = {hdr(h)}
    assert check_claimed_header(h,{arr(binary(supplied))}) is .None
}}''')
test.append('''test "comparison boundaries and little endian" {
    let p: Vec<u8> = Vec.filled(32,0u8)
    let t: Vec<u8> = Vec.filled(32,0u8)
    assert !at_or_below(p,t)
    t[31]=1
    assert at_or_below(p,t)
    p[0]=1
    assert at_or_below(p,t)
    p[0]=2
    assert !at_or_below(p,t)
    p[0]=0
    p[31]=1
    assert !at_or_below(p,t)
    t[0]=1
    t[31]=0
    assert at_or_below(p,t)
    assert !at_or_below([],t)
    assert !at_or_below(p,[])
}
test "zero matrix seed bounded failure" {
    assert matrix_for(Vec.filled(32,0u8)) is .None
}
test "matrix rank finite pivot checks" {
    let m: Vec<u8> = Vec.filled(4096,0u8)
    assert rank(m)==0
    for i in 0..64 { m[65*i]=1 }
    assert rank(m)==64
    m[0]=0
    m[1]=1
    assert rank(m)==63
}
''')
text="\n\n".join(test)+"\n"
dest=HERE/"pow_tests.blood"
if args.check: assert dest.read_text()==text
else: dest.write_text(text)
print(f"fixtures ready: {count} genuine archived header vectors")

"""Independent standard-library public MuHash oracle; no wallet data or keys.
Reads pinned upstream public tests and verifies them before writing fixtures.
"""
from pathlib import Path
import re,json,hashlib,struct
HERE=Path(__file__).resolve().parent
RUST=HERE.parent.parent/"crypto/muhash/src/lib.rs"
P=(1<<3072)-1103717
MASK=(1<<32)-1

def rot(x,n):
    return ((x<<n)|(x>>(32-n)))&MASK

def chacha(key,counter):
    # Original 64-bit counter/64-bit stream-id layout (stream ID = zero).
    orig=list(struct.unpack("<4I",b"expand 32-byte k"))+list(struct.unpack("<8I",key))+[counter&MASK,counter>>32,0,0]
    x=orig.copy()
    def q(a,b,c,d):
        x[a]=(x[a]+x[b])&MASK; x[d]=rot(x[d]^x[a],16)
        x[c]=(x[c]+x[d])&MASK; x[b]=rot(x[b]^x[c],12)
        x[a]=(x[a]+x[b])&MASK; x[d]=rot(x[d]^x[a],8)
        x[c]=(x[c]+x[d])&MASK; x[b]=rot(x[b]^x[c],7)
    for _ in range(10):
        q(0,4,8,12);q(1,5,9,13);q(2,6,10,14);q(3,7,11,15)
        q(0,5,10,15);q(1,6,11,12);q(2,7,8,13);q(3,4,9,14)
    return struct.pack("<16I",*((a+b)&MASK for a,b in zip(x,orig)))

def digest(domain,data):
    return hashlib.blake2b(data,key=domain,digest_size=32).digest()
def stream(data):
    seed=digest(b"MuHashElement",data)
    return b"".join(chacha(seed,i) for i in range(6))
def element(d):
    return int.from_bytes(stream(d),"little")%P
def serialize(add=(),remove=()):
    n=d=1
    for x in add:n=n*element(x)%P
    for x in remove:d=d*element(x)%P
    # Upstream U3072 uses inverse(0)==0 explicitly.
    return (n*(pow(d,-1,P) if d else 0)%P).to_bytes(384,"little")
def finalize(add=(),remove=()):
    return digest(b"MuHashFinalize",serialize(add,remove))
def arr(n):return "["+",".join(map(str,n))+"]"
def nums(s):return bytes(int(x) for x in re.findall(r"\d+",s))

rust=RUST.read_text()
expected_empty=bytes.fromhex("544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0")
assert finalize()==expected_empty
matches=re.findall(r"data:\s*&\[([^]]+)\],\s*multiset_hash:\s*Hash::from_bytes\(\[([^]]+)\]\),\s*cumulative_hash:\s*Hash::from_bytes\(\[([^]]+)\]\)",rust)
assert len(matches)==3
vectors=[]
for a,b,c in matches:
    data,one,cumulative=nums(a),nums(b),nums(c)
    assert finalize([data])==one
    vectors.append(data)
    assert finalize(vectors)==cumulative
    print("upstream vector",len(vectors),one.hex(),cumulative.hex())

def elem_byte(n):return bytes([n])+bytes(31)
neg=finalize([elem_byte(0),elem_byte(1)],[elem_byte(2)])
assert neg.hex()=="b557f7cfc13cf9abc31374832715e7bff2cf5859897523337a0ead9dde012974"
expected_serial=nums(re.search(r"fn test_serialize\(\)\s*\{\s*let expected = \[([^]]+)\];",rust).group(1))
assert serialize([elem_byte(1),elem_byte(2)])==expected_serial

def row(id,index,amount,score,coinbase,version,script,covenant=None):
    return dict(id=bytes([id])*32,index=index,amount=amount,score=score,coinbase=coinbase,version=version,script=script,covenant=covenant)
def row_bytes(r):
    return r["id"]+struct.pack("<IQQBHQ",r["index"],r["score"],r["amount"],r["coinbase"],r["version"],len(r["script"]))+r["script"]+(r["covenant"] or b"")
def row_code(r):
    return "kaspa.utxostate.Record {tx_id:"+arr(r["id"])+",index:"+str(r["index"])+",amount:"+str(r["amount"])+",daa_score:"+str(r["score"])+",coinbase:"+str(r["coinbase"]).lower()+",script_version:"+str(r["version"])+",script:"+arr(r["script"])+",covenant_id:"+(".None" if r["covenant"] is None else ".Some("+arr(r["covenant"])+")")+"}"
a=row(5,65535,1000000,1000,True,0,b"\x51")
b=row(6,4294967295,1234567,987654,False,7,bytes(range(256))+bytes(range(44)),bytes([91])*32)
c=row(7,0,99999,50,False,0,b"")
a2=dict(a,score=2000)
d=row(8,256,20,2000,False,3,b"synthetic")
rows=dict(a=a,b=b,c=c,a2=a2,d=d)
before=finalize([row_bytes(r) for r in (a,b,c)])
after=finalize([row_bytes(r) for r in (c,a2,d)])
assert after==finalize([row_bytes(r) for r in (a,b,c,a2,d)],[row_bytes(a),row_bytes(b)])
lines=["namespace kaspa.utxocommitment\n"]
def vecfun(name,b):lines.append(f"priv fn {name}()->Vec<u8> {{ {arr(b)} }}")
vecfun("empty_hash_fixture",expected_empty)
vecfun("negative_fixture",neg)
vecfun("serialize_fixture",expected_serial)
for i,(raw,one,cum) in enumerate(matches):
    vecfun(f"raw_{i}",nums(raw));vecfun(f"single_{i}",nums(one));vecfun(f"cumulative_{i}",nums(cum))
vecfun("raw_stream_fixture",stream(vectors[0]))
for name,r in rows.items():
    lines.append(f"priv fn row_{name}()->kaspa.utxostate.Record {{ {row_code(r)} }}")
    vecfun(f"bytes_{name}",row_bytes(r))
vecfun("before_root_fixture",before)
vecfun("after_root_fixture",after)
vecfun("field_max_fixture",(P-1).to_bytes(384,"little"))
vecfun("field_prime_fixture",P.to_bytes(384,"little"))
# Public independent arithmetic witnesses, using Python exact integers.
u=element(vectors[0]);v=element(vectors[1])
vecfun("field_u_fixture",u.to_bytes(384,"little"))
vecfun("field_v_fixture",v.to_bytes(384,"little"))
vecfun("field_product_fixture",(u*v%P).to_bytes(384,"little"))
vecfun("field_inverse_fixture",pow(u,-1,P).to_bytes(384,"little"))
(HERE/"fixtures.blood").write_text("\n".join(lines)+"\n")
(HERE/"fixtures.json").write_text(json.dumps(dict(
    upstream=[dict(data=nums(r).hex(),standalone=nums(s).hex(),cumulative=nums(c).hex()) for r,s,c in matches],
    empty=expected_empty.hex(),negative=neg.hex(),serialize=expected_serial.hex(),
    raw_chacha_stream=stream(vectors[0]).hex(),
    utxo_rows={k:row_bytes(v).hex() for k,v in rows.items()},
    root_before=before.hex(),root_after=after.hex(),u=u.to_bytes(384,"little").hex(),
    v=v.to_bytes(384,"little").hex(),product=(u*v%P).to_bytes(384,"little").hex(),
    inverse=pow(u,-1,P).to_bytes(384,"little").hex()),indent=2)+"\n")
print("verified all 6 upstream vector hashes, empty hash, negative multiset and serialized known answer")

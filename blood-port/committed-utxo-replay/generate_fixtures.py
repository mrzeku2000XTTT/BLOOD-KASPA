"""Independent public synthetic commitment oracle for prior accepted-state fixtures.
Reads only the generated artificial fixture JSON; no writes to prior packages,
no real UTXOs, signing, wallet keys, or network.
"""
import hashlib,json,struct
from pathlib import Path

HERE=Path(__file__).resolve().parent
fixtures={f["name"]:f for f in json.loads((HERE.parent/"accepted-tx-state"/"fixtures.json").read_text())}
P=(1<<3072)-1103717
U32=(1<<32)-1

def hash32(k,x):
    return hashlib.blake2b(x,digest_size=32,key=k).digest()

def chacha_block(seed,n):
    state=list(struct.unpack('<4I',b'expand 32-byte k'))+list(struct.unpack('<8I',seed))+[n,0,0,0]
    work=state.copy()
    def mix(ai,bi,ci,di):
        a,b,c,d=work[ai],work[bi],work[ci],work[di]
        def rot(x,r):return ((x<<r)|(x>>(32-r)))&U32
        a=(a+b)&U32;d=rot(d^a,16)
        c=(c+d)&U32;b=rot(b^c,12)
        a=(a+b)&U32;d=rot(d^a,8)
        c=(c+d)&U32;b=rot(b^c,7)
        work[ai],work[bi],work[ci],work[di]=a,b,c,d
    for _ in range(10):
        for col in range(4):mix(col,col+4,col+8,col+12)
        for col in range(4):mix(col,4+(col+1)%4,8+(col+2)%4,12+(col+3)%4)
    return struct.pack('<16I',*((a+b)&U32 for a,b in zip(state,work)))

def row(id,index,amount,daa,cb):
    return dict(id=bytes.fromhex(id) if isinstance(id,str) else id,index=index,amount=amount,daa=daa,cb=cb)
def preimage(r):return r["id"]+struct.pack('<IQQBHQ',r["index"],r["daa"],r["amount"],r["cb"],0,1)+b'\x51'
def factor(data):
    seed=hash32(b'MuHashElement',data)
    return int.from_bytes(b''.join(chacha_block(seed,n) for n in range(6)),'little')%P
def root(rows):
    x=1
    for r in rows:x=x*factor(preimage(r))%P
    return hash32(b'MuHashFinalize',x.to_bytes(384,'little'))
assert root([]).hex()=="544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0"
old=row(bytes([37])*32,256,1000000,1000,True)
other=row(bytes([38])*32,0,700000,900,False)
first=row(fixtures["a"]["id"],0,900000,2000,False)
last=row(fixtures["b"]["id"],0,800000,2000,False)
coinbase=row(fixtures["cb"]["id"],0,3000000,2000,True)
initial=[old,other]
new=[other,last,coinbase]
# Independent outpoint-map replay and equality, not just expected cardinality.
key=lambda r:(r["id"],r["index"])
state={key(r):r for r in initial}
for remove,add in (([],[coinbase]),([old],[first]),([first],[last])):
    for r in remove:assert state.pop(key(r))==r
    for r in add:
        assert key(r) not in state
        state[key(r)]=r
assert state=={key(r):r for r in new}
r0,r1=root(initial),root(new)
assert r0!=r1

def arr(b):return '['+','.join(map(str,b))+']'
def row_code(r):return f'kaspa.utxostate.Record {{tx_id:{arr(r["id"])},index:{r["index"]},amount:{r["amount"]},script_version:0,script:[81],daa_score:{r["daa"]},coinbase:{str(r["cb"]).lower()},covenant_id:.None}}'
out=["namespace kaspa.committedreplay\n"]
for label,r in [("old",old),("other",other),("first",first),("last",last),("coinbase",coinbase)]:
    out.append(f'priv fn row_{label}()->kaspa.utxostate.Record {{ {row_code(r)} }}')
for label,r in [("prior_root",r0),("next_root",r1),("empty_root",root([]))]:
    out.append(f'priv fn {label}()->Vec<u8> {{ {arr(r)} }}')
for name,ins in [("a",[old]),("b",[first]),("cb",[])]:
    f=fixtures[name]
    out.append(f'priv fn fixture_{name}()->kaspa.acceptedstate.Accepted {{ kaspa.acceptedstate.Accepted {{wire:{arr(bytes.fromhex(f["wire"]))},id:{arr(bytes.fromhex(f["id"]))},full_hash:{arr(bytes.fromhex(f["full"]))},inputs:[{",".join(row_code(r) for r in ins)}],fee:{f["fee"]}}} }}')
(HERE/"fixtures.blood").write_text("\n".join(out)+"\n")
(HERE/"fixtures.json").write_text(json.dumps(dict(
    old_root=r0.hex(),new_root=r1.hex(),old_entries=[preimage(r).hex() for r in initial],
    new_entries=[preimage(r).hex() for r in new],
    accepted=[fixtures[k] for k in ("cb","a","b")],
    total_fees=sum(fixtures[k]["fee"] for k in ("cb","a","b")),
    masses=[sum(fixtures[k][m] for k in ("cb","a","b")) for m in ("storage","compute","transient")]),indent=2)+"\n")
print("verified synthetic whole map and independently derived roots",r0.hex(),r1.hex())

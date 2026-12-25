"""Independent deterministic offline fixture byte packer (no real UTXOs/keys/network).
All spend parents are made-up repeated byte IDs or synthetic fixture outputs.
The Python one-chunk BLAKE3 reference from the preceding verified codec is
used only for public domain-key ID hashes; not for signatures.
"""
from pathlib import Path
import sys
import hashlib
import json

sys.dont_write_bytecode = True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"transaction-codec"/"fixtures"))
from blake3_fixture import keyed
C=10**12
DISABLED=1<<63

def var(n):
    out=bytearray()
    while n>=128:
        out.append((n&127)|128); n>>=7
    out.append(n)
    return bytes(out)
def field(i,n): return var(i<<3)+var(n)
def blob(i,b): return var((i<<3)|2)+var(len(b))+b
def le(n,w): return n.to_bytes(w,"little")
def vec(b): return le(len(b),8)+b
def arr(b): return "["+",".join(map(str,b))+"]"
def row(id,amount,score=1000,cb=False,index=0,script=b'\x51',covenant=None):
    return dict(id=id,index=index,amount=amount,score=score,cb=cb,script=script,covenant=covenant)
def row_code(r):
    c=".None" if r["covenant"] is None else ".Some("+arr(r["covenant"])+")"
    return "kaspa.utxostate.Record {tx_id:"+arr(r["id"])+", index:"+str(r["index"])+", amount:"+str(r["amount"])+", script_version:0, script:"+arr(r["script"])+", daa_score:"+str(r["score"])+", coinbase:"+str(r["cb"]).lower()+", covenant_id:"+c+"}"
def tx(name,ins=[],outs=[],version=0,seq=DISABLED,cb=False,budget=0,mass=None,comment=b""):
    sub=bytes([int(cb)])+bytes(19)
    # Independent direct integer KIP-0009 formula, with all output scripts
    # one byte and thus plurality one. No input or output is real funds.
    if mass is None:
        if cb:
            mass=0
        else:
            plurality=lambda r:(63+len(r["script"])+(32 if r["covenant"] else 0)+99)//100
            ip=sum(plurality(r) for r in ins)
            op=len(outs)
            ho=sum(C//o for o in outs)
            if op==1 or ip==1 or (op==2 and ip==2):
                deduct=sum(C*plurality(r)**2//r["amount"] for r in ins)
            else:
                deduct=ip*(C//max(1,sum(r["amount"] for r in ins)//ip))
            mass=max(0,ho-deduct)
    fee=0 if cb else max(0,sum(r["amount"] for r in ins)-sum(outs))
    wire=field(1,version) if version else b""
    for r in ins:
        pt=blob(1,blob(1,r["id"]))+(field(2,r["index"]) if r["index"] else b"")
        inp=blob(1,pt)+field(3,seq)+(field(4,budget) if budget else b"")
        wire+=blob(2,inp)
    for amount in outs:
        wire+=blob(3,field(1,amount)+blob(2,blob(1,b"\x51")))
    wire+=blob(5,blob(1,sub))
    if comment: wire+=blob(8,comment)
    if mass: wire+=field(9,mass)
    def pre(mode):
        full=mode==0
        b=le(version,2)+le(len(ins),8)
        for r in ins:
            b+=r["id"]+le(r["index"],4)+vec(b"")
            if full and version==0:b+=b"\0"
            b+=le(seq,8)
            if full and version==1:b+=le(budget,2)
        b+=le(len(outs),8)
        for amount in outs:
            b+=le(amount,8)+le(0,2)+vec(b"\x51")+(b"\0" if version else b"")
        b+=le(0,8)+sub+le(0,8)+vec(b"" if mode==2 else comment)
        if full and (version or mass): b+=le(mass,8)
        return b
    def digest(b,k):return hashlib.blake2b(b,key=k,digest_size=32).digest()
    full=digest(pre(0),b"TransactionHash")
    tid=digest(pre(1),b"TransactionID") if not version else keyed(keyed(comment,b"PayloadDigest")+keyed(pre(2),b"TransactionRest"),b"TransactionV1Id")
    size=94+(52+2*version)*len(ins)+19*len(outs)+len(comment)
    compute=0 if cb else size+30*len(outs)+100*budget*len(ins)
    transient=0 if cb else 4*size
    return dict(name=name,wire=wire,id=tid,full=full,inputs=ins,fee=fee,storage=mass,compute=compute,transient=transient)
old=row(bytes([37])*32,1000000,index=256,cb=True)
untouched=row(bytes([38])*32,700000,index=0,score=900)
a=tx("a",[old],[900000])
newa=row(a["id"],900000,score=2000)
b=tx("b",[newa],[800000],version=1,budget=2,comment=b"OFFLINE")
cb=tx("cb",[],[3000000],cb=True,comment=b"synthetic only")
seq_old=row(bytes([40])*32,1000000,score=1000)
seq=tx("seq",[seq_old],[900000],seq=31)
bad_mass=tx("bad_mass",[old],[900000],mass=a["storage"]+1)
overspend=tx("overspend",[old],[1000001],mass=0)
duplicate=tx("duplicate",[old,old],[900000],mass=0)
other_coinbase=tx("other_coinbase",[],[3000001],cb=True,comment=b"not accepted")
wide=row(bytes([41])*32,4000000,script=b"\x51"*70,covenant=bytes([77])*32)
narrow=row(bytes([42])*32,3000000)
multi=tx("multi",[wide,narrow],[700000,600000])
cases=[a,b,cb,seq,bad_mass,overspend,duplicate,other_coinbase,multi]
lines=["namespace kaspa.acceptedstate\n"]
for label,record in [("old_coinbase",old),("untouched",untouched),("a_output",newa),("sequence_input",seq_old),("wide_input",wide),("narrow_input",narrow)]:
    lines.append(f"priv fn {label}()->kaspa.utxostate.Record {{ {row_code(record)} }}")
for f in cases:
    inputs="["+",".join(row_code(r) for r in f["inputs"])+"]"
    lines.append(f'priv fn fixture_{f["name"]}()->Accepted {{ Accepted {{wire:{arr(f["wire"])},id:{arr(f["id"])},full_hash:{arr(f["full"])},inputs:{inputs},fee:{f["fee"]}}} }}')
    lines.append(f'priv fn mass_{f["name"]}()->[u64;3] {{ [{f["storage"]},{f["compute"]},{f["transient"]}] }}')
(HERE/"fixtures.blood").write_text("\n".join(lines)+"\n")
(HERE/"fixtures.json").write_text(json.dumps([dict(name=f["name"],wire=f["wire"].hex(),id=f["id"].hex(),full=f["full"].hex(),fee=f["fee"],storage=f["storage"],compute=f["compute"],transient=f["transient"]) for f in cases],indent=2)+"\n")
print(f"{len(cases)} synthetic independent canonical ID/full hash and mass fixtures")

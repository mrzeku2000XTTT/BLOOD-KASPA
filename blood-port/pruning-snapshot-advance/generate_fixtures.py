"""Independent artificial-only successor, MuHash and physical image fixtures."""
from pathlib import Path
import hashlib,json,struct,sys,runpy,zlib,shutil,subprocess
HERE=Path(__file__).resolve().parent;PORT=HERE.parent;ROOT=PORT.parent
def load(p): return json.loads((PORT/p/"fixtures.json").read_text())
base={k:bytes.fromhex(v) for k,v in load("pruning-snapshot-evidence").items()}
prior=load("pruning-point-ibd-coordinator")
utxo=load("utxo-commitment")
accepted={x["name"]:x for x in load("accepted-tx-state")}
# Reuse prior independent algorithm definitions only (no original writes).
ns={"__file__":str(PORT/"utxo-commitment/generate_fixtures.py")}
exec((PORT/"utxo-commitment/generate_fixtures.py").read_text().split("rust=RUST.read_text()")[0],ns)
muhash=ns["finalize"]
def H(b):return hashlib.sha256(b).digest()
def kh(k,b):return hashlib.blake2b(b,key=k,digest_size=32).digest()
def le(x,n):return x.to_bytes(n,"little")
def lp(b):return le(len(b),4)+b
def vec(b):return le(len(b),8)+b
def var(n):
    o=bytearray()
    while n>=128:o.append((n&127)|128);n>>=7
    o.append(n);return bytes(o)
def v(i,x):return var(i<<3)+var(x)
def blob(i,x):return var((i<<3)|2)+var(len(x))+x
def fh(i,x):return blob(i,blob(1,x))
def decode_row(r):
    data=bytes.fromhex(r);index,daa,amount,cb,version,n=struct.unpack("<IQQBHQ",data[32:63])
    return dict(id=data[:32],index=index,daa=daa,amount=amount,cb=bool(cb),version=version,script=data[63:63+n],cid=data[63+n:] or None)
def elem(r):return r["id"]+struct.pack("<IQQBHQ",r["index"],r["daa"],r["amount"],r["cb"],r["version"],len(r["script"]))+r["script"]+(r["cid"] or b"")
A,B,C=[decode_row(utxo["utxo_rows"][k]) for k in ("a","b","c")]
G,P,S,R=(base[x] for x in ("genesis_hash","pp_hash","sink_hash","root"))
assert muhash([elem(x) for x in (A,B,C)])==R
# Artificial OP_TRUE fixture input matching the exact synthetic outpoint A;
# no real keys/signing/funds or wallet interaction. v0 canonical intent.
amount=900000;fee=A["amount"]-amount;mass=max(0,10**12//amount-10**12//A["amount"])
seq=1<<63;sub=bytes(20);comment=b"post-pruning lab"
point=fh(1,A["id"])+v(2,A["index"])
wire=blob(2,blob(1,point)+v(3,seq))+blob(3,v(1,amount)+blob(2,blob(1,b"\x51")))+blob(5,blob(1,sub))+blob(8,comment)+v(9,mass)
def pre(full):
    return (le(0,2)+le(1,8)+A["id"]+le(A["index"],4)+vec(b"")+(b"\0" if full else b"")+le(seq,8)+le(1,8)+le(amount,8)+le(0,2)+vec(b"\x51")+le(0,8)+sub+le(0,8)+vec(comment)+(le(mass,8) if full else b""))
spend=dict(wire=wire,id=kh(b"TransactionID",pre(False)),full=kh(b"TransactionHash",pre(True)),fee=fee,inputs=[A])
cb={k:bytes.fromhex(accepted["other_coinbase"][k]) for k in ("wire","id","full")}
cb.update(fee=0,inputs=[])
other={k:bytes.fromhex(accepted["cb"][k]) for k in ("wire","id","full")}
D=1000002
new=lambda tx,amt,is_cb:dict(id=tx["id"],index=0,daa=D,amount=amt,cb=is_cb,version=0,script=b"\x51",cid=None)
# Predecessor coinbase is 3,000,001 from actual public synthetic wire.
assert cb["wire"].startswith(b"\x1a\x0a\x08\xc1\x8d\xb7\x01")
new_cb=new(cb,3000001,True);new_spend=new(spend,amount,False)
after=[B,C,new_cb,new_spend];new_root=muhash([elem(r) for r in after])
# Independent fixed synthetic header/body hash oracle; no nonce search.
old=sys.argv
try:
    src=PORT/"pow-validation/generate.py";sys.argv=[str(src),"--check"];oracle=runpy.run_path(str(src),run_name="fixed_adv_oracle")
finally:sys.argv=old
hb=oracle["header_bytes"];proof=oracle["pow_value"];decode=oracle["decode"]
BASE=1630000000000;bits=0x2100ffff
def make(parents,txs,root,score,work,daa,ts,prune,seqbyte):
    leaves=[tx["full"] for tx in txs]
    merkle=leaves[0] if len(leaves)==1 else kh(b"MerkleBranchHash",b"".join(leaves))
    seqroot=bytes([seqbyte])*32
    d=dict(version=2,parents=[dict(parentHashes=[x.hex() for x in parents])],hashMerkleRoot=merkle.hex(),acceptedIdMerkleRoot=seqroot.hex(),utxoCommitment=root.hex(),timestamp=ts,bits=bits,nonce=0,daaScore=daa,blueScore=score,blueWork=hex(work)[2:],pruningPoint=prune.hex())
    p,_=proof(kh(b"BlockHash",hb(d,True)),ts,0);assert int.from_bytes(p,"little")<=decode(bits)
    ident=kh(b"BlockHash",hb(d))
    wh=v(1,2)+fh(3,merkle)+fh(4,seqroot)+fh(5,root)+v(6,ts)+v(7,bits)+v(9,daa)+blob(10,work.to_bytes(24,"big").lstrip(bytes(1)))+blob(12,b"".join(fh(1,x) for x in parents)+v(2,1))+v(13,score)+fh(14,prune)
    body=blob(1,wh)+b"".join(blob(2,tx["wire"]) for tx in txs)
    return dict(id=ident,wire=body,header=wh,seq=seqroot,merkle=merkle)
side=make([G],[other,spend],bytes([77])*32,1,90,1000001,BASE+50,G,85)
target=make([P,side["id"]],[other],new_root,3,120,D,BASE+500,P,86)
wrong=make([P,side["id"]],[other],bytes([88])*32,3,120,D,BASE+500,P,87)
pp=bytes.fromhex(prior["fixed_synthetic_proofs"][0]["block"])
SID=side["id"];T=target["id"];anchor=base["bundle_digest"]
def marker(id,root):return anchor+id+root
def rows_meta(n,id,root):
    r=[(bytes([20])+le(0,8),P),(bytes([21])+P,le(0,8))]
    if n:r += [(bytes([20])+le(1,8),id),(bytes([21])+id,le(1,8))]
    return r+[(bytes([22]),le(n,8)),(bytes([28,1]),marker(id,root))]
def storage_key(r):return bytes([27])+r["id"]+r["index"].to_bytes(max(1,(r["index"].bit_length()+7)//8),"little")
def storage_value(r):return struct.pack("<QHQ",r["amount"],r["version"],len(r["script"]))+r["script"]+struct.pack("<QB",r["daa"],r["cb"])+(b"\1"+r["cid"] if r["cid"] else b"\0")
def image(rows,meta,rev):
    p=sorted([(storage_key(r),storage_value(r)) for r in rows]+meta)
    z=b"KBP10DB!"+b"\1"+le(rev,8)+le(len(p),4)+b"".join(struct.pack("<HI",len(k),len(v))+k+v for k,v in p)
    return z+le(zlib.crc32(z)&0xffffffff,4)
before=image([A,B,C],rows_meta(0,P,R),0);later=image(after,rows_meta(1,T,new_root),1)
# Complete exact external candidate context digest format.
def ls(rows):return le(len(rows),4)+b"".join(lp(x) for x in rows)
def indexes(rows):return le(len(rows),4)+b"".join(le(x,8) for x in rows)
def intent(t,target_root,spent=spend):
    txs=[cb,spent];sources=[pp,side["wire"]]
    out=b"KBADV001"+anchor+lp(t["wire"])+ls(sources)+le(len(txs),4)
    for tx in txs:
        out+=lp(tx["wire"])+lp(tx["id"])+lp(tx["full"])+le(tx["fee"],8)+le(len(tx["inputs"]),4)+b"".join(lp(elem(r)) for r in tx["inputs"])
    out+=bytes([1])+lp(t["id"])+lp(P)+lp(R)+lp(t["seq"])+lp(P)+ls([P,SID])+le(2,4)
    for s,o,tx in [(0,0,cb),(1,1,spent)]:
        out+=le(s,8)+le(o,8)+lp(tx["id"])+lp(tx["full"])
    graph=[(G,1,BASE-100),(P,100,BASE),(SID,90,BASE+50)]
    out+=le(len(graph),4)+b"".join(h+bytes([2])+le(work,24)+le(at,8) for h,work,at in graph)
    out+=indexes([0,0,1,2])+indexes([0,0])+le(D,8)+le(bits,4)+le(3,8)+le(120,24)[::-1]+le(2,8)+le(180,8)+le(0,4)+le(BASE+500,8)+lp(marker(t["id"],target_root))
    return H(out)
out={k:base[k] for k in ("genesis_hash","pp_hash","sink_hash","root","genesis_wire","pp_wire","sink_wire","base_digest","locator","binding","artifact","digest","bundle","bundle_digest","trace_digest")}
out.update(pp_block=pp,side_block=side["wire"],side_id=SID,target_block=target["wire"],target_id=T,target_seq=target["seq"],target_root=new_root,
 before_image=before,after_image=later,before_digest=H(before),after_digest=H(later),intent_digest=intent(target,new_root),
 spend_wire=spend["wire"],spend_id=spend["id"],spend_full=spend["full"],cb_wire=cb["wire"],cb_id=cb["id"],cb_full=cb["full"],
 wrong_block=wrong["wire"],wrong_id=wrong["id"],wrong_root=bytes([88])*32,wrong_seq=wrong["seq"],wrong_digest=intent(wrong,bytes([88])*32))
def arr(b):return "["+",".join(map(str,b))+"]"
def row(r):
    return "kaspa.utxostate.Record {tx_id:"+arr(r["id"])+",index:"+str(r["index"])+",amount:"+str(r["amount"])+",script_version:"+str(r["version"])+",script:"+arr(r["script"])+",daa_score:"+str(r["daa"])+",coinbase:"+str(r["cb"]).lower()+",covenant_id:"+(".Some("+arr(r["cid"])+")" if r["cid"] else ".None")+"}"
lines=["namespace kaspa.pruningadvance\n"]
for k,x in out.items():lines.append(f"priv fn f_{k}()->Vec<u8> {{ {arr(x)} }}")
for name,r in [("input",A),("keep_b",B),("keep_c",C),("new_cb",new_cb),("new_spend",new_spend)]:
    lines.append(f"priv fn row_{name}()->kaspa.utxostate.Record {{ {row(r)} }}")
(HERE/"fixtures.blood").write_text("\n".join(lines)+"\n")
(HERE/"fixtures.json").write_text(json.dumps({k:x.hex() for k,x in out.items()},indent=2)+"\n")
print("artificial predecessor root",R.hex(),"successor",new_root.hex(),"spend fee",fee,"mass",mass,"before/after physical images",len(before),len(later),"bytes")

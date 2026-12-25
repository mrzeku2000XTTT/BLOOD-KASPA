"""Independent native-index byte oracle from original public archive receipts."""
from pathlib import Path
import json,hashlib,struct,zlib,gzip
HERE=Path(__file__).resolve().parent;PORT=HERE.parent;ROOT=PORT.parent
ARCH=ROOT/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
def h(b):return hashlib.sha256(b).digest()
def le(x,n):return x.to_bytes(n,"little")
arc=ARCH.read_bytes()
arc_hash=h(arc)
assert arc_hash.hex()=="b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
cx=json.loads((PORT/"archive-context-windows/source-receipt.json").read_text())
tx=json.loads((PORT/"historical-transaction-replay-extended/source-receipt.json").read_text())["Custom450"]
ext=json.loads((PORT/"archive-ordinary-replay-extended/fixture-manifest.json").read_text())
source=[{k:bytes.fromhex(v) for k,v in a.items()} for a in cx["source_rows"][:221]]
frames=cx["frames"][:221]
genesis=source[0]["header_preimage"][18:50]
rows={int(k):v["rows"] for k,v in tx["seeds"].items()}
rows.update({int(k):v["rows"] for k,v in tx["steps"].items() if int(k)<=221})
assert sorted(rows)==list(range(211,222))
def rawkey(r):
    n=r["index"]
    return bytes.fromhex(r["id"])+le(n,max(1,(n.bit_length()+7)//8))
def val(r):
    s=bytes.fromhex(r["script"])
    return struct.pack("<QHQ",r["value"],r["version"],len(s))+s+struct.pack("<QB",r["daa"],r["coinbase"])+b"\0"
def merkle(raw):
    n=int.from_bytes(raw[2:10],"little");p=10
    for i in range(n):
        count=int.from_bytes(raw[p:p+8],"little");p+=8+32*count
    return raw[p:p+32]
def encode_block(i):
    s=source[i-1];f=frames[i-1]
    assert s["id"]==bytes.fromhex(f["id"])
    sp=f["window"]["selected"]
    return le(i,4)+le(sp,4)+s["id"]+bytes.fromhex(f["declared_utxo_root"])+bytes.fromhex(f["declared_sequence_root"])+merkle(s["header_preimage"])+h(s["header_preimage"])+h(s["body_wire"])+le(f["window"]["daa_score"],8)+le(f["blue_score"],8)+bytes.fromhex(f["blue_work"])+le(len(rows[i]) if i in rows else 65535,2)
blocks=[encode_block(i) for i in range(1,222)]
assert all(len(x)==242 for x in blocks)
rev=[s["id"]+le(i,4) for i,s in enumerate(source,1)]
rev.sort()
versions={}
for i,state in rows.items():
    for r in state:
        k,v=rawkey(r),val(r)
        bit=1<<(i-211)
        before=versions.get((k,v),0);assert not before&bit
        versions[(k,v)]=before|bit
outputs=[bytes([len(k)])+le(len(v),4)+le(m,2)+k+v for (k,v),m in sorted(versions.items())]
def pages(kind,items):
    out=[]
    for at in range(0,len(items),32):
        p=b"".join(items[at:at+32]);n=len(items[at:at+32])
        out.append(bytes([kind])+le(at//32,2)+le(n,2)+le(len(p),4)+h(p)+p)
    return out
bp,rp,op=pages(1,blocks),pages(2,rev),pages(3,outputs)
sd=h(b"KBASRC01"+b"".join(s["id"]+le(len(s["header_preimage"]),4)+s["header_preimage"]+le(len(s["body_wire"]),4)+s["body_wire"] for s in source))
cat=b"KBAIDX01"+bytes([1])+genesis+arc_hash+sd+le(221,4)+le(211,4)+le(11,4)+le(len(bp)+len(rp)+len(op),4)+b"".join(bp+rp+op)
catalog_digest=h(cat);cat+=catalog_digest
def chain(i):
    p=[]
    while i:
        p.append(i);i=frames[i-1]["window"]["selected"]
    return [0]+p[::-1]
def chain_hash(i):
    path=chain(i)
    return h(b"KBAPATH1"+le(len(path),4)+b"".join(genesis if r==0 else source[r-1]["id"] for r in path))
def state_root(r):return bytes.fromhex(frames[r-1]["declared_utxo_root"])
def state_seq(r):return bytes.fromhex(frames[r-1]["declared_sequence_root"])
def image(row,rev):
    i=source[row-1]["id"];root=state_root(row);seq=state_seq(row)
    marker=b"KBAMRK01"+catalog_digest+le(row,4)+chain_hash(row)+i+root+seq+le(len(rows[row]),2)
    top=le(len(chain(row))-1,8)
    p=sorted([(b"\x1b"+rawkey(r),val(r)) for r in rows[row]]+[(bytes([20])+top,i),(bytes([21])+i,top),(bytes([22]),top),(bytes([28,1]),marker)])
    raw=b"KBP10DB!"+bytes([1])+le(rev,8)+le(len(p),4)+b"".join(struct.pack("<HI",len(k),len(v))+k+v for k,v in p)
    return raw+le(zlib.crc32(raw)&0xffffffff,4)
tips=[211,212,214,216,217,219,220,221,214]
path_oracles=[]
for old,new in zip(tips,tips[1:]):
    a,b=chain(old),chain(new);n=0
    while n<min(len(a),len(b))and a[n]==b[n]:n+=1
    path_oracles.append(dict(old=old,new=new,common=a[n-1],removed=a[n:][::-1],added=b[n:]))
# Actual first ordinary validated input: present in row212 accepted-past
# state, removed in actual child214. No private key, signing, or broadcast.
diff=set(rawkey(r) for r in rows[212])-set(rawkey(r) for r in rows[214])
assert len(diff)==1
spent_key=diff.pop();spent=next(r for r in rows[212] if rawkey(r)==spent_key)
# Real same outpoint appears with distinct accepting DAA on sibling states.
group={}
for (k,v),mask in versions.items():group.setdefault(k,[]).append((v,mask))
key,alts=next((k,v) for k,v in sorted(group.items()) if len(v)>1)
r0=(alts[0][1]&-alts[0][1]).bit_length()-1+211
r1=(alts[1][1]&-alts[1][1]).bit_length()-1+211
parts=dict(catalogue_digest=catalog_digest,source_digest=sd,genesis=genesis,spent_key=spent_key,spent_value=val(spent),
    version_key=key,version_value0=alts[0][0],version_value1=alts[1][0])
for i,tip in enumerate(tips):
    parts[f"image_hash_{i}"]=h(image(tip,i))
    parts[f"path_hash_{i}"]=chain_hash(tip)
    parts[f"root_{i}"]=state_root(tip)
    parts[f"id_{i}"]=source[tip-1]["id"]
def arr(x):return "["+",".join(map(str,x))+"]"
lines=["namespace kaspa.archiveindex\n"]
for k,v in parts.items():lines.append(f"priv fn f_{k}()->Vec<u8>{{{arr(v)}}}")
# Independent real original block and reverse single records for VM page
# codecs, and exact actual two value versions.
for name,w in [("block_211",blocks[210]),("reverse_first",rev[0]),("output_page_first",op[0][41:])]:
    lines.append(f"priv fn f_{name}()->Vec<u8>{{{arr(w)}}}")
lines.append(f"priv fn expected_catalogue_bytes()->u64{{{len(cat)}}}")
lines.append(f"priv fn expected_versions()->u64{{{len(versions)}}}")
lines.append(f"priv fn expected_page_counts()->[u64;3]{{[{len(bp)},{len(rp)},{len(op)}]}}")
lines.append(f"priv fn version_rows()->[u64;2]{{[{r0},{r1}]}}")
lines.append("priv fn fixture_tips()->Vec<u64>{"+arr(tips)+"}")
lines.append("priv fn expected_paths()->Vec<ChainPath>{["+",".join(f'ChainPath {{common:{o["common"]},removed:{arr(o["removed"])},added:{arr(o["added"])}}}' for o in path_oracles)+"]}")
lines.append("priv fn expected_images()->Vec<Vec<u8>>{["+",".join(f"f_image_hash_{i}()" for i in range(len(tips)))+"]}")
lines.append("priv fn expected_path_digests()->Vec<Vec<u8>>{["+",".join(f"f_path_hash_{i}()" for i in range(len(tips)))+"]}")
lines.append("priv fn expected_roots()->Vec<Vec<u8>>{["+",".join(f"f_root_{i}()" for i in range(len(tips)))+"]}")
(HERE/"oracle.blood").write_text("\n".join(lines)+"\n")
(HERE/"index-receipt.json").write_text(json.dumps(dict(archive_sha=arc_hash.hex(),source_digest=sd.hex(),catalogue_digest=catalog_digest.hex(),catalogue_bytes=len(cat),
 page_counts=[len(bp),len(rp),len(op)],unique_versions=len(versions),total_checkpoint_occurrences=sum(map(len,rows.values())),
 actual_spent_row=spent,version_query={"key":key.hex(),"rows":[r0,r1],"masks":[alts[0][1],alts[1][1]]},tips=tips,paths=path_oracles,
 expected_images=[h(image(t,i)).hex() for i,t in enumerate(tips)]),indent=2)+"\n")
print("catalogue",len(cat),"bytes",len(versions),"deduplicated versions of",sum(map(len,rows.values())),"occurrences",catalog_digest.hex(),"pages",len(bp),len(rp),len(op))

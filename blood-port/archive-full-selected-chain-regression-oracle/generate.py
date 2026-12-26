#!/usr/bin/env python3
"""Independent fixture oracle for the generic sealed archived selected-chain pages.

Uses the prior independently tested historical indexed root reconstruction
and original public Custom450 archive, not PR2 source or proposed Blood page
implementation. No replay of current network, no key material, no native
commit, no execution of downloaded code.
"""
from pathlib import Path
import argparse, base64, gzip, hashlib, json, runpy, struct, sys, zlib

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
SOURCE = "b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
REFERENCE = "8017eb3319de0b7308272fb35085e3369c6118243207b2c16286664bc99b7bce"
FULL_SOURCE = "7c2cfe11b0f037d3f5e36990cfbef1ca6c81c2407a4967472ac43c4eb36f6905"
ROUTE = [692, 691, 695, 691, 692, 802]
TARGETS = sorted(set(ROUTE))
LAST = max(ROUTE)
FWD_PAGES, FWD_PER_PAGE, REV_PAGES = 40, 128, 64
MAP_PAGES = FWD_PAGES + REV_PAGES
HASH = lambda a: hashlib.sha256(a).digest()
LE = lambda n, width=8: int(n).to_bytes(width, "little")

# The meaningful baseline pins from independently reproduced PR2 test-only
# receipts, not a source dependency. They apply to unpaged maps; only the
# exact UTXO shard descriptors are directly identical in the generic design.
PR2 = {
    "manifest692": "d532b50dd3cb3e0af907c37df960559f5febeba9bd0b007349854cb127580982",
    "manifest691": "2ebb13b40052977b8d0c39ce9a2c8734442bfd696a5c9326a5fd835ec7f6b8b1",
    "manifest695": "fa3581e4d54bf30e6ead827c9b0f7a48afb7876b393a5e09b637abfda8bbe0e1",
    "forward695": "13acb9e975f4621a78d5b669a1f579d4644db50360fb3821b3f270d4cce4dbef",
    "reverse695": "ebcb5691bfab1997e86ddffaaf7b24bb31f67b560fa67d1a352e8e383ec8dd37",
    "extension": "f3208999e0297d7aa1e32eea35634dfa60b2f5c60ad3faa389afcb2a90591d95",
    "changed_shards": [19,22,26,28,30,42,44],
}
def sha(a): return HASH(a).hex()
def require_pin(path, pin):
    actual=sha(path.read_bytes())
    if actual!=pin: raise RuntimeError((str(path.name),actual,pin))
def crc(data): return LE(zlib.crc32(data)&0xffffffff,4)
def seal(data): return data+crc(data)
def encode_rows(rows):
    return b"".join(LE(len(k),2)+LE(len(v),4)+k+v for k,v in sorted(rows.items()))
def snapshot(rows, revision):
    return seal(b"KBP10DB!"+b"\x01"+LE(revision)+LE(len(rows),4)+encode_rows(rows))
def delta(before,after):
    return ({k:v for k,v in before.items() if after.get(k)!=v},
            {k:v for k,v in after.items() if before.get(k)!=v})
def image_and_object(before, after, rev, initial=False):
    # Revision is local to this page. An unchanged page reuses previous
    # object, not a regenerated empty frame at its same revision.
    oldrev=0 if initial else rev-1
    base=snapshot(before,oldrev); image=snapshot(after,rev)
    x=seal(b"KBPWAL01"+LE(oldrev)+crc(base[:-4]))
    if not initial:
        removes,adds=delta(before,after)
        body=(LE(oldrev)+LE(rev)+crc(base[:-4])+crc(image[:-4])+
              LE(len(removes),2)+LE(len(adds),2)+LE(len(image),4)+
              encode_rows(removes)+encode_rows(adds)+image)
        frame=seal(seal(b"FRM1"+LE(len(body),4))+body)
        x+=bytes(n for b in frame for n in (0xA0|(b>>4),0xA0|(b&15)))
    return image,b"KBBREDO1"+LE(len(base),4)+LE(len(x),4)+base+x
def page_set(old_rows, rows, previous=None):
    if previous is not None: assert len(old_rows)==len(rows)==len(previous)
    out=[]
    for slot,after in enumerate(rows):
        if previous is None:
            before=after; revision=0
            removed,added={},{}
            image,obj=image_and_object(before,after,revision,True); changed=True
        elif old_rows[slot]==after:
            pin={**previous[slot],"changed":False,"removes":0,"adds":0}
            out.append(pin); continue
        else:
            before=old_rows[slot];revision=previous[slot]["revision"]+1
            removed,added=delta(before,after)
            image,obj=image_and_object(before,after,revision);changed=True
        out.append({"slot":slot,"revision":revision,"count":len(after),
                    "object_sha256":sha(obj),"object_bytes":len(obj),
                    "image_sha256":sha(image),"image_bytes":len(image),
                    "changed":changed,"removes":len(removed),"adds":len(added)})
    return out
def map_rows(ids):
    fwd={b"\x14"+LE(i):h for i,h in enumerate(ids)}
    fwd[b"\x16"]=LE(len(ids)-1)
    rev={b"\x15"+h:LE(i) for i,h in enumerate(ids)}
    assert len(fwd)==len(ids)+1 and len(rev)==len(ids)
    return fwd,rev
def partition_maps(ids):
    pages=[{} for _ in range(MAP_PAGES)]
    for i,h in enumerate(ids):
        f=i//FWD_PER_PAGE; r=FWD_PAGES+(h[0]>>2)
        assert f<FWD_PAGES and r<MAP_PAGES
        pages[f][b"\x14"+LE(i)]=h
        pages[r][b"\x15"+h]=LE(i)
    pages[0][b"\x16"]=LE(len(ids)-1)
    return pages
def part_utxo(rows):
    groups=[{} for _ in range(64)]
    for r in rows:
        tid=r["id"]; script=r["script"]; index=r["index"]
        assert isinstance(tid,bytes) and len(tid)==32 and isinstance(script,bytes)
        width=max(1,(index.bit_length()+7)//8); k=b"\x1b"+tid+LE(index,width)
        v=(struct.pack("<QHQ",r["value"],r["version"],len(script))+script+
             struct.pack("<QB",r["daa"],int(r["coinbase"]))+b"\x00")
        group=groups[tid[0]>>2]; assert k not in group
        group[k]=v
    return groups
def manifest(revision,s,prev,entries):
    raw=(b"KBBIDX64"+LE(revision)+LE(s["row"])+bytes.fromhex(s["id"])+
         bytes.fromhex(s["root"])+bytes.fromhex(s["sequence"])+LE(s["count"])+prev+
         b"".join(LE(p["revision"])+LE(p["count"],2)+bytes.fromhex(p["object_sha256"])+
                  LE(p["object_bytes"],4) for p in entries))
    assert len(raw)==3104
    return raw+HASH(raw)
def chain_manifest(revision,s,utxo_manifest,state_digest,path_digest,previous,entries):
    # Independent KBCHMAP1 format contract; stable descriptor bytes and
    # digest bind typed state and chain. This is only a test oracle.
    raw=(b"KBCHMAP1"+LE(revision)+LE(s["row"])+bytes.fromhex(FULL_SOURCE)+utxo_manifest+
         state_digest+path_digest+previous+LE(len(s["selected_ids"])-1)+
         b"".join(LE(p["revision"])+LE(p["count"],2)+bytes.fromhex(p["object_sha256"])+
                  LE(p["object_bytes"],4) for p in entries))
    assert len(raw)==4976
    return raw+HASH(raw)
def chain_ops(before,after):
    i=0
    while i<min(len(before),len(after)) and before[i]==after[i]:i+=1
    removed=list(reversed(before[i:]));added=after[i:]
    ops=[]
    for n,h in enumerate(removed):ops.extend(({"kind":0,"index":len(before)-n-1,"id":h.hex()},
                                               {"kind":1,"index":len(before)-n-1,"id":h.hex()}))
    for n,h in enumerate(added):ops.extend(({"kind":2,"index":i+n,"id":h.hex()},
                                             {"kind":3,"index":i+n,"id":h.hex()}))
    if before!=after:ops.append({"kind":4,"index":len(after)-1,"id":""})
    return i-1,removed,added,ops
def reconstruct(reference):
    archive=reference/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
    oracle=PORT/"historical-indexed-state-replay/generate_vectors.py"
    require_pin(archive,SOURCE);require_pin(oracle,REFERENCE)
    with gzip.open(archive,"rt") as f:
        config=json.loads(next(f));blocks=[json.loads(next(f)) for _ in range(LAST+1)]
    assert config["skip_proof_of_work"] and config["blockrate"]["finality_depth"]==200
    src=runpy.run_path(str(oracle),run_name="archive_selected_regression")
    reconstruct=src["reconstruct"]
    env=reconstruct.__globals__
    env["SEEDS"]=set(TARGETS);env["CAPTURE"]=set(TARGETS);env["OWN"]=set(TARGETS)
    seeds,steps,own,stats=reconstruct(blocks)
    assert stats["all_root_matches"]==LAST+1
    ids=[bytes.fromhex(b["header"]["hash"]) for b in blocks]
    id_to_idx={h:i for i,h in enumerate(ids)}
    parents={i:max((id_to_idx[bytes.fromhex(z)] for z in b["header"]["parentsByLevel"][0]),
                   key=lambda p:(int(blocks[p]["header"]["blueWork"],16),ids[p]))
             for i,b in enumerate(blocks) if i}
    states={}
    for row in TARGETS:
        s=steps[row];h=blocks[row]["header"];chain=[row]
        while chain[-1]: chain.append(parents[chain[-1]])
        chain.reverse();chain_ids=[ids[i]for i in chain]
        assert len(seeds[row]["rows"])==len(s["rows"])==s["row_count"]
        assert seeds[row]["root"]==s["root"] and parents[row]==s["selected"]
        raw=sorted((src["rb"](r)for r in s["rows"]),key=lambda b:b[:36])
        state_digest=HASH(LE(len(raw))+b"".join(LE(len(x))+x for x in raw))
        path_digest=HASH(b"KBCHPATH"+LE(len(chain))+b"".join(LE(r)+h for r,h in zip(chain,chain_ids)))
        states[row]={"state_digest":state_digest.hex(),"path_digest":path_digest.hex(),"row":row,"id":h["hash"],"root":s["root"].hex(),
                     "sequence":h["acceptedIdMerkleRoot"],"selected":s["selected"],"count":s["row_count"],
                     "selected_rows":chain,"selected_ids":[i.hex()for i in chain_ids],
                     "rows":s["rows"],"fees":s["fees"],"accepted":s["accepted"]}
    assert states[691]["root"]==states[692]["root"] and states[691]["count"]==states[692]["count"]==1164
    assert states[695]["count"]==1172 and states[691]["selected"]==states[692]["selected"]==688 and states[695]["selected"]==691
    # Rebuild exact public body/header extension fixture from source, no PR file dependency.
    ext=b"KBNZR027"+LE(5,2)
    for row in range(691,696):
        block=blocks[row];he=src["hb"](block["header"]);tx=[src["full"](t)for t in block["transactions"]]
        ext+=LE(row,2)+LE(len(he),4)+he+LE(len(tx),2)+b"".join(LE(len(t),4)+t for t in tx)
    assert len(ext)==6144 and sha(ext)==PR2["extension"]
    return states,stats
def prove(reference):
    states,stats=reconstruct(reference)
    entries=[];prev_map=prev_utxo=prev_chain=prev_mappins=prev_utxopins=None;prev_man=bytes(32);prev_joint=bytes(32)
    previous_row=None
    for i,row in enumerate(ROUTE):
        s=states[row];ids=[bytes.fromhex(h)for h in s["selected_ids"]]
        maps=partition_maps(ids);utxo=part_utxo(s["rows"])
        map_page=page_set(prev_map,maps,prev_mappins)
        state_page=page_set(prev_utxo,utxo,prev_utxopins)
        m=manifest(i,s,prev_man,state_page);pin=sha(m)
        joint=chain_manifest(i,s,HASH(m),bytes.fromhex(s["state_digest"]),bytes.fromhex(s["path_digest"]),prev_joint,map_page)
        assert len(joint)==5008
        if i<3:assert pin==PR2[f"manifest{row}"]
        if prev_chain is None:
            ancestor=None;removed=[];added=ids;ops=[]
        else:
            ancestor,removed,added,ops=chain_ops(prev_chain,ids)
        e={"step":i,**{k:v for k,v in s.items() if k not in ("selected_rows","selected_ids","rows")},
           "previous_row":previous_row,"chain_len":len(ids),"common_index":ancestor,
           "removed_chain":[h.hex()for h in removed],"added_chain":[h.hex()for h in added],"operations":ops,
           "changed_map_pages":[p["slot"]for p in map_page if p["changed"]],
           "changed_utxo_pages":[p["slot"]for p in state_page if p["changed"]],
           "utxo_added":sum(p["adds"]for p in state_page),"utxo_removed":sum(p["removes"]for p in state_page),
           "utxo_manifest_sha256":pin,"utxo_manifest_previous":prev_man.hex(),
           "joint_generation":sha(joint),"joint_previous":prev_joint.hex(),"joint_manifest_bytes":len(joint),
           "map_pages":map_page,"utxo_pages":state_page}
        entries.append(e)
        prev_map,prev_utxo,prev_chain=maps,utxo,ids
        prev_mappins,prev_utxopins=map_page,state_page;prev_man=HASH(m);prev_joint=HASH(joint);previous_row=row
    assert entries[1]["changed_utxo_pages"]==[] and len(entries[1]["operations"])==5
    q=entries[2];assert q["changed_utxo_pages"]==PR2["changed_shards"]
    assert q["utxo_added"]==12 and q["utxo_removed"]==4 and [v["kind"]for v in q["operations"]]==[2,3,4]
    # Before-image/after-image unpaged map comparison to the independently
    # reproduced PR2 byte oracle; new page-level outputs have different shape.
    a,b=map_rows([bytes.fromhex(h)for h in states[691]["selected_ids"]]),map_rows([bytes.fromhex(h)for h in states[695]["selected_ids"]])
    for kind,x,y,ln in zip(("forward695","reverse695"),a,b,(33498,33393)):
        _,obj=image_and_object(x,y,2);assert sha(obj)==PR2[kind] and len(obj)==ln
    assert len(states[802]["selected_ids"])>256
    return {"scope":"Original Custom450 skip-PoW archive, independent fixture oracle; no current authority",
            "source_sha256":SOURCE,"full_source_sha256":FULL_SOURCE,"reference_sha256":REFERENCE,"root_reconstruction":stats,
            "route":ROUTE,"forward_pages":FWD_PAGES,"forward_indices_per_page":FWD_PER_PAGE,
            "reverse_pages":REV_PAGES,"page_encoding":"KBP10DB! / KBPWAL01 / KBBREDO1",
            "pr2_crosscheck":PR2,"selectchains":{str(r):{k:states[r][k] for k in ("selected_rows","selected_ids")}for r in TARGETS},
            "checkpoints":entries}
def packed_pages(items):
    out=b""
    for p in items:
        out+=(LE(p["revision"])+LE(p["count"])+LE(p["object_bytes"])+LE(p["image_bytes"])+
              bytes.fromhex(p["object_sha256"])+bytes.fromhex(p["image_sha256"])+
              bytes([int(p["changed"])])+LE(p["removes"])+LE(p["adds"]))
    return out
def hxstr(x):return 'hx(b"'+(x.hex() if isinstance(x,bytes)else x)+'")'
def blood(d):
    lines=['''// Generated independent public archive test data; never authority.
namespace kaspa.archive_selected_oracle
pub struct PagePin{
 pub slot:u64,pub revision:u64,pub count:u64,pub object_bytes:u64,pub image_bytes:u64,
 pub object_sha256:Vec<u8>,pub image_sha256:Vec<u8>,pub changed:bool,pub removes:u64,pub adds:u64
}
pub struct StatePin{
 pub step:u64,pub row:u64,pub selected:u64,pub id:Vec<u8>,pub root:Vec<u8>,pub sequence:Vec<u8>,
 pub count:u64,pub chain_len:u64,pub utxo_manifest_sha256:Vec<u8>,pub utxo_manifest_previous:Vec<u8>,
 pub joint_generation:Vec<u8>,pub joint_previous:Vec<u8>,pub state_digest:Vec<u8>,pub path_digest:Vec<u8>,
 pub changed_map_pages:Vec<u64>,pub changed_utxo_pages:Vec<u64>,pub utxo_added:u64,pub utxo_removed:u64
}
pub struct ChainOp{pub kind:u64,pub index:u64,pub id:Vec<u8>}
priv fn hx(x:[u8])->Vec<u8>{
 let a:Vec<u8>=[];for i in 0..x.len()/2{
  let h=x[2*i];let l=x[2*i+1];let hn=if h<58{h-48}else{h-87};let ln=if l<58{l-48}else{l-87};a.push((hn<<4)|ln)
 };move a
}
priv fn cp(x:[u8])->Vec<u8>{let a:Vec<u8>=[];a.push_bytes(x);move a}
priv fn get(x:[u8],n:u64)->u64{let a:u64=0;for i in 0..8{a=a|(x[n+i].to_u64()<<(8*i))};a}
pub fn route()->Vec<u64>{[692,691,695,691,692,802]}
pub fn source_sha256()->Vec<u8>{'''+hxstr(SOURCE)+'''}
priv fn unpack(x:[u8],n:u64)->Option<Vec<PagePin>>{
 if x.len()!=n*113{return .None}
 let a:Vec<PagePin>=[];for i in 0..n{let p=i*113;
  a.push(PagePin{slot:i,revision:get(x,p),count:get(x,p+8),object_bytes:get(x,p+16),image_bytes:get(x,p+24),
   object_sha256:cp(x[p+32..p+64]),image_sha256:cp(x[p+64..p+96]),changed:x[p+96]==1,removes:get(x,p+97),adds:get(x,p+105)})
 };.Some(move a)
}
''']
    for label,n in (("map",MAP_PAGES),("utxo",64)):
        lines.append(f'pub fn {label}_pins(step:u64)->Option<Vec<PagePin>>{{')
        for q in d["checkpoints"]:
            raw=packed_pages(q[label+"_pages"]);assert len(raw)==113*n
            lines.append(f' if step=={q["step"]}{{let raw:Vec<u8>=[]')
            for j in range(0,len(raw),4096):lines.append(f'  raw.push_bytes({hxstr(raw[j:j+4096])})')
            lines.append(f'  return unpack(raw,{n})}}')
        lines+=[' .None','}']
    lines.append('pub fn state_pin(step:u64)->Option<StatePin>{')
    for q in d["checkpoints"]:
        scalar=lambda k:f'{k}:{q[k]}'
        vec=lambda k:f'{k}:{str(q[k]).replace(" ","")}'
        digest=lambda k:f'{k}:{hxstr(q[k])}'
        fields=[scalar(k)for k in ("step","row","selected","count","chain_len","utxo_added","utxo_removed")]
        fields+=[digest(k)for k in ("id","root","sequence","utxo_manifest_sha256","utxo_manifest_previous","joint_generation","joint_previous","state_digest","path_digest")]
        fields+=[vec(k) for k in ("changed_map_pages","changed_utxo_pages")]
        lines.append(f' if step=={q["step"]}{{return .Some(StatePin{{'+','.join(fields)+'})}')
    lines+=[' .None','}']
    lines.append('pub fn chain_ops(step:u64)->Option<Vec<ChainOp>>{')
    for q in d["checkpoints"]:
        ops=[f'ChainOp{{kind:{v["kind"]},index:{v["index"]},id:{hxstr(v["id"])}}}'for v in q["operations"]]
        lines.append(f' if step=={q["step"]}{{return .Some(['+','.join(ops)+'])}')
    lines+=[' .None','}']
    lines.append('pub fn chain_ids(row:u64)->Option<Vec<Vec<u8>>>{')
    for row,chain in d["selectchains"].items():
        raw=b"".join(bytes.fromhex(h)for h in chain["selected_ids"])
        lines.append(f' if row=={row}{{let a:Vec<u8>=[]')
        for j in range(0,len(raw),4096):lines.append(f'  a.push_bytes({hxstr(raw[j:j+4096])})')
        lines.append('  let v:Vec<Vec<u8>>=[];for i in 0..a.len()/32{v.push(cp(a[32*i..32*i+32]))};return .Some(move v)}')
    lines+=[' .None','}', 'pub fn chain_rows(row:u64)->Option<Vec<u64>>{']
    for row,chain in d["selectchains"].items():
        lines.append(f' if row=={row}{{return .Some('+str(chain["selected_rows"]).replace(" ","")+')}')
    lines+=[' .None','}']
    return '\n'.join(lines)+'\n'
def main():
    p=argparse.ArgumentParser();p.add_argument("--reference",type=Path,default=PORT.parent);p.add_argument("--generate",action="store_true");a=p.parse_args()
    d=prove(a.reference);raw=(json.dumps(d,indent=2)+"\n").encode()
    compressed=gzip.compress(raw,compresslevel=9,mtime=0)
    encoded=base64.b64encode(compressed).decode()+"\n"
    files={"source-receipt.json.gz.b64":encoded,"expected.blood":blood(d),
           "receipt-pin.json":json.dumps({"format":"gzip-mtime0-base64-ascii-v1",
               "raw_bytes":len(raw),"raw_sha256":sha(raw),"gzip_bytes":len(compressed),
               "gzip_sha256":sha(compressed),"base64_bytes":len(encoded),
               "base64_sha256":sha(encoded.encode())},indent=2)+"\n"}
    # The uncompressed receipt is reviewable with base64/gzip, but is not
    # needed in the source package. No material state snapshot provided.
    assert len(encoded)<512*1024 and len(files["expected.blood"].encode())<512*1024
    for name,data in files.items():
        path=HERE/name
        if a.generate:path.write_text(data,encoding="utf-8")
        elif path.read_text(encoding="utf-8")!=data:raise RuntimeError(f"{name}: differs")
        print(name,sha(data.encode()),flush=True)
    for q in d["checkpoints"]:
        print(q["step"],q["row"],q["chain_len"],q["count"],"map changed",len(q["changed_map_pages"]),"utxo changed",len(q["changed_utxo_pages"]),"ops",len(q["operations"]),flush=True)
if __name__=="__main__":main()

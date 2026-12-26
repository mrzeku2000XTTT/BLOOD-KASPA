#!/usr/bin/env python3
"""Independent deterministic candidate checkpoint byte oracle.

No new consensus engine, real signing or current authority. Source data is
the audited prior actual public archive state, selected child proof and
canonical signed fixture candidates only.
"""
from pathlib import Path
import argparse,hashlib,json
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
HSH=lambda b:hashlib.sha256(b).digest()
LE=lambda n,w=8:int(n).to_bytes(w,'little')
HX=bytes.fromhex
PIN={
"archive-indexed-persistent-state/oracle.json":"d1c4bcf2b3017ce9fcc49e5ad8695177439f1a355f5e0be20f7469e6e5f2d391",
"historical-indexed-state-replay/source-receipt.json":"67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53",
"archive-mempool-lifecycle/fixture-receipt.json":"d2c5d2ec5e63e9d45e0ceaa75e7e8fb6a5aeb7850ef5e6431273ff92a8e096e1"}
POLICY=dict(non_standard=True,relay_fee=100000,ready_limit=1024,orphan_limit=500,byte_limit=8388608)
def pin(name):
 x=(P/name).read_bytes();assert sha(x)==PIN[name],name;return json.loads(x)
def history_pin(path,children,generations):
 out=b"KBAMHST1"+LE(len(path))
 for row in path:
  state=children[str(row)];g=next(z for z in generations if z["row"]==row)
  assert state["root"]==g["root"] and state["row_count"]==g["count"]
  out+=LE(row)+HX(g["id"])+HX(g["root"])+LE(g["count"])+LE(state["pov"])+LE(len(state["sources"]))
  for q in state["sources"]:
   out+=LE(q["row"])+HX(q["id"])+LE(len(q["accepted"]))+LE(len(q["declined"]))
   for t in q["accepted"]:
    out+=LE(t["row"])+LE(t["ordinal"])+HX(t["id"])+HX(t["full_hash"])+b"".join(LE(t[k])for k in ("fee","storage","compute","transient"))
   for t in q["declined"]:out+=LE(t["row"])+LE(t["ordinal"])+HX(t["id"])+HX(t["full_hash"])
 return HSH(out)
def arr(b):return "["+",".join(map(str,b))+"]"
def prove():
 state=pin("historical-indexed-state-replay/source-receipt.json")["actual_children"]
 generations=pin("archive-indexed-persistent-state/oracle.json")["generations"]
 lifecycle=pin("archive-mempool-lifecycle/fixture-receipt.json")
 candidates=lifecycle["original_source_records"][:4]
 states=[]
 for i,g in enumerate(generations):
  path=[4996,5000] if i%2 else [4996];h=history_pin(path,state,generations)
  raw=b"KBAMEM01"+LE(i)+LE(g["row"])+HX(g["id"])+HX(g["root"])+LE(g["count"])+HX(g["manifest"])+h
  raw+=bytes([int(POLICY["non_standard"])])+b"".join(LE(POLICY[k])for k in("relay_fee","ready_limit","orphan_limit","byte_limit"))
  assert len(raw)==193
  raw+=LE(len(candidates))
  for c in candidates:
   t=HX(c["raw_hex"]);assert sha(t)==c["raw_sha256"]
   raw+=HX(c["transaction_id"])+HX(c["full_hash"])+LE(len(t),4)+t
  raw+=HSH(raw)
  states.append(dict(step=i,row=g["row"],revision=i,root=g["root"],durable_generation=g["manifest"],observed_path=h.hex(),
     checkpoint_sha256=sha(raw),checkpoint_bytes=len(raw),checkpoint_hex=raw.hex(),tracked=4,
     ready=lifecycle["route"][i]["ready"],orphan=1,accepted_tracked=lifecycle["route"][i]["accepted_tracked"]))
 assert len(set(x["checkpoint_sha256"]for x in states))==4
 d=dict(scope="Canonical original candidate checkpoint oracle, historical-only, no cached pool authority",references=PIN,policy=POLICY,states=states)
 lines=["namespace kaspa.mempool_validation"]
 for k,typ,key in (("expected_pins","Vec<Vec<u8>>","checkpoint_sha256"),("expected_generations","Vec<Vec<u8>>","durable_generation"),("expected_paths","Vec<Vec<u8>>","observed_path"),("expected_roots","Vec<Vec<u8>>","root")):
  lines.append(f"priv fn {k}()->{typ}{{["+','.join(arr(HX(x[key]))for x in states)+"]}")
 lines.append("priv fn expected_sizes()->Vec<u64>{["+','.join(str(x["checkpoint_bytes"])for x in states)+"]}")
 lines.append("priv fn checkpoint_raws()->Vec<Vec<u8>>{["+','.join(arr(HX(x["raw_hex"]))for x in candidates)+"]}")
 lines.append("priv fn checkpoint_ids()->Vec<[u8;32]>{["+','.join(arr(HX(x["transaction_id"]))for x in candidates)+"]}")
 return d,'\n'.join(lines)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument("--write",action="store_true");a=p.parse_args();d,b=prove()
 for name,s in {"checkpoint-oracle.json":json.dumps(d,indent=2)+"\n","checkpoint_fixture.blood":b}.items():
  file=H/name
  if a.write:file.write_text(s)
  else:assert file.read_text()==s,name
  print(name,sha(s.encode()),flush=True)
 for s in d["states"]:print(s["step"],s["row"],s["checkpoint_bytes"],s["checkpoint_sha256"],flush=True)
if __name__=="__main__":main()

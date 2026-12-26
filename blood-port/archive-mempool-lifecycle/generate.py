#!/usr/bin/env python3
"""Independent public historical original transaction selection and route test.
No new signing; actual old archive candidate IDs and accepted source roster.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
SOURCE="b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
ORACLE="8017eb3319de0b7308272fb35085e3369c6118243207b2c16286664bc99b7bce"
RECEIPT="67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53"
def arr(b):return "["+",".join(map(str,b))+"]"
def pin(p,h):d=p.read_bytes();assert sha(d)==h,p;return d
def generate():
 archive=R/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
 pin(archive,SOURCE);o=P/"historical-indexed-state-replay/generate_vectors.py";pin(o,ORACLE)
 src=runpy.run_path(str(o),run_name="archive_mempool_lifecycle_reference")
 receipt=json.loads(pin(P/"historical-indexed-state-replay/source-receipt.json",RECEIPT))
 assert receipt["archive_sha256"]==SOURCE
 states={int(k):v for k,v in receipt["actual_children"].items()if int(k) in (4996,5000)}
 indexes={k:{(r["id"],r["index"]):r for r in s["rows"]}for k,s in states.items()}
 with gzip.open(archive,"rt") as f:
  config=json.loads(next(f));targets={1984,4994,4995,4996,5000};selected={}
  for i,line in enumerate(f):
   if i in targets:selected[i]=json.loads(line)
   if i==5000:break
 assert config["skip_proof_of_work"]
 records=[]
 for row in [4996,4995,5000,1984,4994]:
  t=selected[row]["transactions"][1];tid=src["tid"](t).hex();fullhash=src["txhash"](t).hex();raw=src["full"](t)
  p=t["inputs"][0]["previousOutpoint"];key=p["transactionId"],p["index"]
  avail={str(k):key in x for k,x in indexes.items()}
  accepted={str(k):any(q["id"]==tid for s in v["sources"]for q in s["accepted"])for k,v in states.items()}
  records.append(dict(source_row=row,ordinal=1,transaction_id=tid,full_hash=fullhash,raw_hex=raw.hex(),raw_sha256=sha(raw),
     input_ref=dict(id=key[0],index=key[1]),available=avail,accepted_in_local_child_interval=accepted))
 # Exact original state facts, not inferred historical mempool activity.
 a,c,b,o,prior=records
 assert a["available"]=={"4996":True,"5000":False} and c["available"]==a["available"]
 assert a["accepted_in_local_child_interval"]=={"4996":False,"5000":True} and c["accepted_in_local_child_interval"]==a["accepted_in_local_child_interval"]
 assert b["available"]=={"4996":True,"5000":True} and b["accepted_in_local_child_interval"]=={"4996":False,"5000":False}
 assert o["available"]=={"4996":False,"5000":False} and prior["accepted_in_local_child_interval"]["4996"]
 route=[]
 for step,row in enumerate([4996,5000,4996,5000]):
  forward=row==5000
  route.append(dict(step=step,row=row,root=states[row]["root"],utxo_count=states[row]["row_count"],
     observed_accepted=6 if forward else 4,ready=1 if forward else 3,orphan=1,accepted_tracked=2 if forward else 0,
     view=["AcceptedInObservedArchive" if forward else "ReadyFixture"]*2+["ReadyFixture","OrphanFixture"]))
 test=['''namespace kaspa.mempool_validation
priv fn expected_report(r:ArchiveMemReport,i:u64)->bool{
 let forward=i%2==1
 if !r.archive_only||r.current_admission||r.pool_persisted||r.revision!=i||r.row!=(if forward{5000}else{4996})||
 r.persisted_utxo_count!=(if forward{6820}else{6816})||r.observed_acceptance_intervals!=(if forward{2}else{1})||
 r.observed_accepted_count!=(if forward{6}else{4})||r.ready!=(if forward{1}else{3})||r.orphan!=1||r.accepted_tracked!=(if forward{2}else{0})||r.rejected_tracked!=0||
 r.tracked.len()!=4{return false}
 let roots:Vec<Vec<u8>>=['''+arr(bytes.fromhex(states[4996]["root"]))+','+arr(bytes.fromhex(states[5000]["root"]))+''']
 if r.root!=roots[i%2]{return false}
 let ids:Vec<[u8;32]>=['''+','.join(arr(bytes.fromhex(t["transaction_id"]))for t in records[:4])+''']
 let hashes:Vec<[u8;32]>=['''+','.join(arr(bytes.fromhex(t["full_hash"]))for t in records[:4])+''']
 for j in 0..4{
  let t=r.tracked[j];if t.id!=ids[j]||t.full_hash!=hashes[j]||t.refusal.is_some(){return false}
  if j==3{
   if t.stage!=TrackedState.OrphanFixture||t.fee.is_some()||t.mass.is_some()||t.missing.len()!=1{return false}
   if t.missing[0].id!='''+arr(bytes.fromhex(o["input_ref"]["id"]))+'''||t.missing[0].index!='''+str(o["input_ref"]["index"])+'''{return false}
  }else if forward&&j<2{
   if t.stage!=TrackedState.AcceptedInObservedArchive||t.fee.is_some()||t.missing.len()!=0||t.observed_archive_full!=.Some(hashes[j]){return false}
  }else{
   if t.stage!=TrackedState.ReadyFixture||t.fee!=.Some(1)||t.mass.is_none()||t.missing.len()!=0||t.observed_archive_full.is_some(){return false}
  }
 };true
}
test "native durable archive mempool lifecycle across actual forward reverse redo and cold state"{
 provide {std.sys.Host}{
  let dir=std.test.TempDir.new()?
  defer std.test.TempDir.close_quiet(move dir)
  let path=dir.join("archive")?
  let .Some(f)=kaspa.archive_indexed_disk.lifecycle_test_fixture() else{assert false;return}
  let .Ok(p)=kaspa.archive_indexed_disk.initial(f.w0) else{assert false;return}
  let .Ok(a)=kaspa.archive_indexed_disk.initialize(path,p,f.w0) else{assert false;return}
  let .Ok(s)=open_archive_mem(path,f.w0,f.old_proof,permissive_policy()) else{assert false;return}
  let raws:Vec<Vec<u8>>=['''+','.join(arr(bytes.fromhex(t["raw_hex"]))for t in records[:4])+''']
  let prior:Vec<u8>='''+arr(bytes.fromhex(prior["raw_hex"]))+'''
  assert observe_archive_mem(s,prior) is .Err(.Policy(.RejectAlreadyAccepted))
  for raw in raws{let .Ok(next)=observe_archive_mem(s,raw) else{assert false;return};s=move next}
  assert observe_archive_mem(s,raws[0]) is .Err(.DuplicateTracked)
  let .Ok(report)=inspect_archive_mem(s) else{assert false;return}
  assert expected_report(report,0)
  assert report.generation==kaspa.archive_indexed_disk.active_digest(a)
  let ws=[f.w0.clone(),f.w1.clone(),f.w0.clone(),f.w1.clone()]
  let bs=[f.old.clone(),f.next.clone(),f.old.clone(),f.next.clone()]
  for i in 1..4{
   let .Ok(q)=kaspa.archive_indexed_disk.prepare(a,ws[i-1],ws[i]) else{assert false;return}
   let .Ok(new)=kaspa.archive_indexed_disk.commit(path,q,ws[i-1],ws[i]) else{assert false;return}
   // The old session is stale immediately after a real disk head commit.
   assert inspect_archive_mem(s) is .Err(.StaleHead)
   assert observe_archive_mem(s,raws[0]) is .Err(.StaleHead)
   assert recheck_archive_mem(s,ws[i],bs[i],f.old_proof) is .Err(.WrongProof)
   let .Ok(next)=recheck_archive_mem(s,ws[i],bs[i],f.next_proof) else{assert false;return}
   let .Ok(r)=inspect_archive_mem(next) else{assert false;return}
   assert expected_report(r,i)&&r.generation==kaspa.archive_indexed_disk.active_digest(new)
   assert recheck_archive_mem(next,ws[i],bs[i],f.next_proof) is .Err(.StaleHead)
   a=move new;s=move next
  }
  // Cold root reopen reconstructs state but never falsely declares that
  // ephemeral tracked mempool items were persisted across process loss.
  let .Ok(cold)=open_archive_mem(path,f.w1,f.next_proof,permissive_policy()) else{assert false;return}
  let .Ok(pr)=inspect_archive_mem(cold) else{assert false;return}
  assert pr.row==5000&&pr.revision==3&&pr.generation==kaspa.archive_indexed_disk.active_digest(a)&&pr.tracked.len()==0&&pr.ready==0&&pr.orphan==0&&pr.observed_accepted_count==2&&!pr.current_admission&&!pr.pool_persisted
 }
}
''']
 return dict(scope="Original public Custom450 skip-PoW archive only, ready/orphan are counterfactual local observations",source_sha256=SOURCE,prior_oracle_sha256=ORACLE,prior_receipt_sha256=RECEIPT,
             original_source_records=records,route=route),''.join(test)
def main():
 p=argparse.ArgumentParser();p.add_argument("--write",action="store_true");a=p.parse_args();sys.dont_write_bytecode=True
 d,t=generate()
 for name,s in {"fixture-receipt.json":json.dumps(d,indent=2)+"\n","lifecycle_tests.blood":t}.items():
  path=H/name
  if a.write:path.write_text(s)
  else:assert path.read_text()==s,name
  print(name,sha(s.encode()),flush=True)
if __name__=="__main__":main()

#!/usr/bin/env python3
"""Independent original fixture take-all order and exact old body oracle."""
from pathlib import Path
import argparse,gzip,hashlib,json,runpy,copy,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
PIN={
"mining/src/mempool/model/frontier/selectors.rs":"edc109d0cf29561c30f984dc33ee67e35fbe5f83b17b9224e3e3e2efdc0e020e",
"mining/src/mempool/model/frontier.rs":"44c2487ee19f19db645770807762a25688e82d2cbc1a382a06eb4bd5d33878e6",
"mining/src/mempool/model/frontier/feerate_key.rs":"9fbfe3a284e0468117abc6a17034b3c42577fa9cfbb05e2caa2333a97f861a0d",
"consensus/src/processes/ghostdag/protocol.rs":"dbfd1297d2f10daa35b200ad1fe579acd7b9ecb93498f0e422c1dd0ac4e6a16a",
"consensus/src/processes/difficulty.rs":"06119bc7d5e818f7be3ab207f4df5f5407e7e879e0e62af2dbcbd6a166a80c0d",
"mining/src/block_template/builder.rs":"5e6f1f88323781cf8f3926b030f8f0bc4ac8d1a96fb17e8589f32ea58844f140",
"mining/src/block_template/policy.rs":"818521e01139e546f372ceb0ee20bc40567aa8e7ecbf876065d405ca356f2210",
"consensus/src/processes/coinbase.rs":"db3929a6754b5092fcad081a6cf8af5ab75af854f839ebecc538ae1bb33c0e14"}
SOURCE="b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
ORACLE="8017eb3319de0b7308272fb35085e3369c6118243207b2c16286664bc99b7bce"
RECEIPT="67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53"
LIFE="d2c5d2ec5e63e9d45e0ceaa75e7e8fb6a5aeb7850ef5e6431273ff92a8e096e1"
HX=bytes.fromhex
def arr(a):return "["+",".join(map(str,a))+"]"
def pin(p,h):d=p.read_bytes();assert sha(d)==h,p;return d
def prove():
 for n,h in PIN.items():pin(R/n,h)
 archive=R/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz";pin(archive,SOURCE)
 o=P/"historical-indexed-state-replay/generate_vectors.py";pin(o,ORACLE)
 src=runpy.run_path(str(o),run_name="offline_archive_small_frontier")
 original=json.loads(pin(P/"historical-indexed-state-replay/source-receipt.json",RECEIPT))["actual_children"]["5000"]
 life=json.loads(pin(P/"archive-mempool-lifecycle/fixture-receipt.json",LIFE))
 wanted={4995,4996,5000};blocks={}
 with gzip.open(archive,"rt") as f:
  c=json.loads(next(f))
  for i,line in enumerate(f):
   if i in wanted:blocks[i]=json.loads(line)
   if i==5000:break
 assert c["skip_proof_of_work"] and original["merges"]==[4996,4995]
 rate=[original["sources"][0]["accepted"][0],original["sources"][1]["accepted"][0],original["own"][0]]
 assert all(t["compute"]==1624 and t["transient"]==1056 and t["fee"]==1 and t["storage"]==0 for t in rate)
 # All equal weight/fee, reference final key ID descending best-first.
 ranked=sorted(rate,key=lambda t:bytes.fromhex(t["id"]),reverse=True)
 assert [x["row"]for x in ranked]==[4996,4995,5000]
 assert [x["transaction_id"]for x in life["original_source_records"][:3]]==[x["id"]for x in ranked]
 h=blocks[5000]["header"];parent=blocks[4996]["header"]
 assert h["blueScore"]-parent["blueScore"]==h["daaScore"]-parent["daaScore"]==2 and h["nonce"]==0
 rewards=[];scripts=[];source_ids=[];merge_fees=[]
 for i,row in enumerate([4996,4995]):
  b=blocks[row];q=original["sources"][i]
  assert q["row"]==row and q["id"]==b["header"]["hash"] and q["fees"]==1 and not q["declined"]
  cb=b["transactions"][0];payload=HX(cb["payload"]);sub=int.from_bytes(payload[8:16],"little")
  assert sub==44000000000 and int.from_bytes(payload[:8],"little")==b["header"]["blueScore"]
  n=payload[18];assert len(payload)==19+n
  scripts.append((payload[16:18]+payload[19:19+n]).hex());rewards.append(sub+q["fees"]);source_ids.append(q["id"]);merge_fees.append(q["fees"])
 cb=blocks[5000]["transactions"][0];body=blocks[5000]["transactions"]
 rebuilt=copy.deepcopy(cb)
 rebuilt["outputs"]=[dict(value=v,scriptPublicKey=sp,verboseData=None,covenant=None)for v,sp in zip(rewards,scripts)]
 original_cb=src["full"](cb);assert src["full"](rebuilt)==original_cb
 assert src["tid"](body[1]).hex()==ranked[-1]["id"] and src["txhash"](body[1]).hex()==ranked[-1]["full_hash"]
 assert len(body)==2
 leaves=[src["txhash"](rebuilt),src["txhash"](body[1])]
 merkle=src["body"]["merkle"](leaves).hex();assert merkle==h["hashMerkleRoot"]
 assert src["body"]["blake"](src["hb"](h),b"BlockHash").hex()==h["hash"]
 d=dict(scope="read-only original archive body comparison, no current template, no mining",reference_sha256=PIN,archive_sha256=SOURCE,prior_original_receipt_sha256=RECEIPT,prior_lifecycle_receipt_sha256=LIFE,
        selections=[dict(row=4996,ready_ids=[t["id"]for t in ranked],fees=3,compute=4872,transient=3168,storage=0,normalized=4872,orphan_excluded=1,accepted_excluded=0),
                    dict(row=5000,ready_ids=[ranked[-1]["id"]],fees=1,compute=1624,transient=1056,storage=0,normalized=1624,orphan_excluded=1,accepted_excluded=2)],
        original=dict(row=5000,id=h["hash"],merkle=merkle,original_coinbase_id=src["tid"](rebuilt).hex(),coinbase_full=leaves[0].hex(),reward_values=rewards,
                      source_ids=source_ids,source_fees=merge_fees,original_subsidy=44000000000,candidate_id=ranked[-1]["id"],candidate_fee=1,body_compute=1624,body_transient=1056,body_storage=0))
 return d
def blood(d):
 s=d["selections"];o=d["original"]
 return '''namespace kaspa.mempool_validation
priv fn check_selection(r:ArchiveSelectionReview,row:u64)->bool{
 if !r.archive_only||!r.small_frontier_take_all||r.current_job||r.lanes!=1||r.gas!=0||r.row!=row||r.orphan_excluded!=1{return false}
 if row==4996{
  let ids:Vec<[u8;32]>=['''+','.join(arr(HX(x))for x in s[0]["ready_ids"])+''']
  if r.ready!=3||r.items.len()!=3||r.fees!=3||r.normalized_mass!=4872||r.compute!=4872||r.transient!=3168||r.storage!=0||r.accepted_excluded!=0{return false}
  for i in 0..3{if r.items[i].id!=ids[i]||r.items[i].fee!=1||r.items[i].normalized!=1624{return false}}
  return true
 }
 row==5000&&r.ready==1&&r.items.len()==1&&r.items[0].id=='''+arr(HX(o["candidate_id"]))+'''&&r.fees==1&&r.normalized_mass==1624&&r.compute==1624&&r.transient==1056&&r.storage==0&&r.accepted_excluded==2
}
priv fn check_original_comparison(r:ArchiveBodyComparison)->bool{
 r.exact_original_body&&r.skip_pow_archive&&!r.current_template&&r.original_row==5000&&r.original_id=='''+arr(HX(o["id"]))+'''&&r.original_merkle=='''+arr(HX(o["merkle"]))+'''&&
 r.original_coinbase_id=='''+arr(HX(o["original_coinbase_id"]))+'''&&r.original_coinbase_full=='''+arr(HX(o["coinbase_full"]))+'''&&
 r.reward_values==[44000000001,44000000001]&&r.original_subsidy==44000000000&&r.source_ids==['''+','.join(arr(HX(x))for x in o["source_ids"])+''']&&r.source_fees==[1,1]&&
 r.candidate_ids==['''+arr(HX(o["candidate_id"]))+''']&&r.candidate_fees==[1]&&r.original_body_compute==1624&&r.original_body_transient==1056&&r.original_body_storage==0
}
test "native actual archived mempool small frontier selection and exact original5000 coinbase body compare"{
 provide {std.sys.Host}{
  let dir=std.test.TempDir.new()?
  defer std.test.TempDir.close_quiet(move dir)
  let path=dir.join("archive")?
  let .Some(f)=kaspa.archive_indexed_disk.lifecycle_test_fixture() else{assert false;return}
  let b=kaspa.archive_indexed_disk.template_test_sources()
  let .Ok(p)=kaspa.archive_indexed_disk.initial(f.w0) else{assert false;return}
  let .Ok(a)=kaspa.archive_indexed_disk.initialize(path,p,f.w0) else{assert false;return}
  let .Ok(s)=open_archive_mem(path,f.w0,f.old_proof,permissive_policy()) else{assert false;return}
  for raw in checkpoint_raws(){let .Ok(n)=observe_archive_mem(s,raw) else{assert false;return};s=move n}
  assert review_archive_take_all(s,0) is .Err(.Bounds)
  assert review_archive_take_all(s,4871) is .Err(.NeedWeightedSampling)
  let .Ok(plan)=review_archive_take_all(s,500000) else{assert false;return}
  assert check_selection(selection_review(plan),4996)
  let .Ok(exact)=review_archive_take_all(s,4872) else{assert false;return}
  assert check_selection(selection_review(exact),4996)
  assert compare_original_archive5000(s,plan,f.next_proof,b[2],[b[0].clone(),b[1].clone()]) is .Err(.Scope)
  let ws=[f.w0.clone(),f.w1.clone(),f.w0.clone(),f.w1.clone()]
  let bs=[f.old.clone(),f.next.clone(),f.old.clone(),f.next.clone()]
  for step in 1..4{
   let .Ok(q)=kaspa.archive_indexed_disk.prepare(a,ws[step-1],ws[step]) else{assert false;return}
   let .Ok(n)=kaspa.archive_indexed_disk.commit(path,q,ws[step-1],ws[step]) else{assert false;return}
   assert review_archive_take_all(s,500000) is .Err(.Lifecycle(.StaleHead))
   let .Ok(next)=recheck_archive_mem(s,ws[step],bs[step],f.next_proof) else{assert false;return}
   let .Ok(saved)=save_archive_mem_checkpoint(next) else{assert false;return}
   let proofs:Vec<kaspa.historical_indexed.ChildProof>=[f.old_proof.clone()]
   if step%2==1{proofs.push(f.next_proof.clone())}
   let .Ok(restored)=restore_archive_mem_checkpoint(path,ws[step],proofs,permissive_policy(),saved.digest) else{assert false;return}
   let .Ok(selected)=review_archive_take_all(restored,500000) else{assert false;return}
   assert check_selection(selection_review(selected),if step%2==1{5000}else{4996})
   assert compare_original_archive5000(restored,plan,f.next_proof,b[2],[b[0].clone(),b[1].clone()]) is .Err(.Stale)
   if step%2==1{
    assert review_archive_take_all(restored,1623) is .Err(.NeedWeightedSampling)
    let .Ok(m)=compare_original_archive5000(restored,selected,f.next_proof,b[2],[b[0].clone(),b[1].clone()]) else{assert false;return}
    assert check_original_comparison(m)
    assert compare_original_archive5000(restored,selected,f.old_proof,b[2],[b[0].clone(),b[1].clone()]) is .Err(.Context)
    assert compare_original_archive5000(restored,selected,f.next_proof,b[2],[b[1].clone(),b[0].clone()]) is .Err(.Scope)
    let altered=b[2].clone();altered.body[1][0]=altered.body[1][0]^1
    assert compare_original_archive5000(restored,selected,f.next_proof,altered,[b[0].clone(),b[1].clone()]) is .Err(.Body)
   }
   a=move n;s=move restored
  }
 }
}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument("--write",action="store_true");a=p.parse_args();sys.dont_write_bytecode=True;d=prove()
 for n,s in {"selection-oracle.json":json.dumps(d,indent=2)+"\n","selection_tests.blood":blood(d)}.items():
  path=H/n
  if a.write:path.write_text(s)
  else:assert path.read_text()==s,n
  print(n,sha(s.encode()),flush=True)
if __name__=="__main__":main()

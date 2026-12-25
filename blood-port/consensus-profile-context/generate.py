"""Pinned parameter dispatch + actual archive/real TN10 identity fixtures."""
from pathlib import Path
import argparse,ast,gzip,hashlib,json,re,struct
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PREV=HERE.parent/"genesis-prefix-seq-replay/generate.py"
env={"__file__":str(PREV)}
exec(compile(PREV.read_text().split('parts=["// Independent')[0],str(PREV),"exec"),env)
le,he,proof,lit=(env[k] for k in ("le","he","proof","lit"))
PIN=env["PIN"];params_src=(ROOT/"consensus/core/src/config/params.rs").read_text()
assert 'toccata_activation: Option' not in params_src and 'unknown field `toccata_activation`' in params_src
assert 'ForkActivation::new(110_165_000)' in params_src and 'ForkActivation::new(88_657_000)' in params_src
service=(ROOT/"consensus/src/consensus/services.rs").read_text()
assert "params.target_time_per_block()" in service and "params.bps_history()" in service
gen=json.loads((HERE.parent/"genesis-bootstrap/source-receipt.json").read_text())["fixtures"]
def defs(file,names,scope):
 t=ast.parse(file.read_text());d=[x for x in t.body if isinstance(x,ast.FunctionDef) and x.name in names]
 assert {x.name for x in d}==set(names)
 exec(compile(ast.Module(body=d,type_ignores=[]),str(file),"exec"),scope);return scope
dag=defs(HERE.parent/"ghostdag-bounded-archive/generate.py",{"oracle"},{})["oracle"]
def litb(v):return str(v).lower() if type(v) is bool else lit(v)
def src_code(id,raw):return "HeaderInput{id:"+lit(id)+",preimage:"+lit(raw)+"}"
def conv(v):
 if isinstance(v,bytes):return v.hex()
 if isinstance(v,dict):return {k:conv(x) for k,x in v.items()}
 if isinstance(v,list):return [conv(x) for x in v]
 return v
parts=["namespace kaspa.profile_context"];native=["namespace kaspa.profile_context"];pins=[];receipts={}
def fn(name,typ,body):parts.append(f"fn {name}()->{typ} {{ {body} }}")
def test(name,lines,full=False): (native if full else parts).append('test "'+name+'" {\n'+"\n".join("    "+x for x in lines)+"\n}")
cases=[("custom6","ArchiveCustomPruning","goref_custom_pruning_depth",6,False),
       ("custom40","ArchiveCustomPruning","goref_custom_pruning_depth",40,True),
       ("goref6","ArchiveGoReference","goref-1060-tx-265-blocks",6,False),
       ("goref13","ArchiveGoReference","goref-notx-5000-blocks",13,True)]
for name,profile,dirname,n,full in cases:
 p=ROOT/"testing/integration/testdata/dags_for_json_tests"/dirname/"blocks.json.gz"
 with gzip.open(p,"rt") as f:
  conf=json.loads(next(f));rows=[json.loads(next(f)) for _ in range(n+1)]
 H=[d["header"] for d in rows];ids=[he(h["hash"]) for h in H];raw=[env["hbytes"](h) for h in H]
 assert all(env["b2"](b,b"BlockHash")==i for b,i in zip(raw,ids))
 known={i:j for j,i in enumerate(ids)};ps=[[]]+[[known[he(x)] for x in h["parentsByLevel"][0]] for h in H[1:]]
 past=[{0}]
 for i,x in enumerate(ps[1:],1):past.append({i}.union(*(past[q] for q in x)))
 measured=[254];proofs=[None]
 for h in H[1:]:
  v,passed,lv=proof(h);assert not passed;measured.append(lv);proofs.append(v)
 # Derive parent levels from prior actual fixed proof levels and complete
 # ancestry independently, comparing sets exactly.
 expected_levels=[[]]
 for i in range(1,n+1):
  all_levels=[ps[i]]
  for lv in range(1,255):
   cand=set()
   for q in ps[i]:
    if measured[q]>=lv:cand.add(q)
    elif lv>=len(H[q]["parentsByLevel"]):cand.add(0)
    else:cand.update(known[he(x)] for x in H[q]["parentsByLevel"][lv])
   retained=sorted(x for x in cand if not any(x!=y and x in past[y] for y in cand))
   if retained==[0]:break
   all_levels.append(retained)
  assert all_levels[1:]==[sorted(known[he(x)] for x in l) for l in H[i]["parentsByLevel"][1:]]
  expected_levels.append(all_levels)
 decode=env["pe"]["decode"]
 own=[(1<<256)//(decode(h["bits"])+1) for h in H]
 col=dag(ids,own,ps,conf["blockrate"]["ghostdag_k"])
 assert all(c[3]==h["blueScore"] and c[4]==int(h["blueWork"],16) for c,h in zip(col,H))
 # Numeric oracle: current exact custom profile, no historical interpolation.
 dcap=conf["difficulty_window_size"];dmin=conf["min_difficulty_window_size"];pca=conf["past_median_time_window_size"]
 key=lambda j:(col[j][4],ids[j])
 W=[dict(selected=len(H),daa=0,dw=[],pw=[],pmt=H[0]["timestamp"],bits=H[0]["bits"])]
 for i in range(1,len(H)):
  sp,blues,red,score,cw=col[i];desc=[sp]+sorted(blues[1:]+red,key=key,reverse=True)
  eligible=[j for j in desc if j and H[j]["blueScore"]>=max(score-dcap*2,0)]
  daa=H[sp]["daaScore"]+len(eligible);assert daa==H[i]["daaScore"]
  dw=sorted(W[sp]["dw"]+[j for k,j in enumerate(eligible,1) if (H[sp]["daaScore"]+k)%2==0],key=key)[-dcap:]
  pw=sorted(W[sp]["pw"]+[j for k,j in enumerate(eligible,1) if (H[sp]["daaScore"]+k)%10==0],key=key)[-pca:]
  ts=sorted(H[j]["timestamp"] for j in pw);cnt=min(11,len(ts));end=(len(ts)+cnt+1)//2
  med=(sum(ts[end-cnt:end])+cnt//2)//cnt if cnt else H[sp]["timestamp"]
  assert H[i]["timestamp"]>med
  b=H[sp]["bits"]
  if len(dw)>=dmin:
   rem=min(dw,key=lambda j:(H[j]["timestamp"],key(j)));ct=len(dw)-1
   avg=sum(decode(H[j]["bits"]) for j in dw if j!=rem)//ct
   dur=max(max(H[j]["timestamp"] for j in dw)-H[rem]["timestamp"],1)
   target=min((1<<255)-1,avg*dur//(ct*2000));size=(target.bit_length()+7)//8
   man=target<<(8*(3-size)) if size<=3 else target>>(8*(size-3))
   if man>0x7fffff:man>>=8;size+=1
   b=(size<<24)|man
  assert b==H[i]["bits"]
  W.append(dict(selected=sp,daa=daa,dw=dw,pw=pw,pmt=med,bits=b))
 pin=hashlib.sha256(b"KBARCH01"+bytes([1 if profile=="ArchiveCustomPruning" else 2])+le(len(H))+b"".join(i+le(len(b))+b for i,b in zip(ids,raw))).digest()
 pins.append((profile,len(H),pin))
 fn(name,"Vec<HeaderInput>","["+",".join(src_code(i,b) for i,b in zip(ids,raw))+"]")
 fn(name+"_pin","Vec<u8>",lit(pin))
 clock=max(h["timestamp"] for h in H)+1000
 lines=[f"let .Ok(a)=bind_known_archive(.{profile},{name}(),{name}_pin(),{clock}) else {{assert false;return}}",
        f"assert archive_count(a)=={len(H)} && archive_pin(a)=={name}_pin()"]
 for i in range(len(H)):
  w=W[i]
  lines+=[f"let .Some(r)=archive_report(a,{i},.PostToccataOrderRequested) else {{assert false;return}}",
          f"assert r.numeric.own_record.id=={lit(ids[i])} && r.numeric.selected_parent=={w['selected']}",
          f"assert r.numeric.own_record.daa_score=={w['daa']} && r.numeric.numeric_target.bits=={w['bits']} && r.numeric.past_median_time=={w['pmt']}",
          f"assert r.numeric.difficulty_window=={lit(w['dw'][::-1])} && r.numeric.median_window=={lit(w['pw'][::-1])}",
          f"assert r.parent_levels.derived_parent_rows_by_level=={lit(expected_levels[i])} && r.parent_levels.exact_level_sets_match",
          f"assert r.parent_levels.measured_level=={measured[i]} && !r.live_admission_allowed && !r.chain_qualification_proven"]
  if i:
   lines+=[f"let .Some(proof)=r.fixed_proof else {{assert false;return}}",
           f"assert proof.pow_le=={lit(proofs[i])} && !proof.meets_declared_target",
           f"assert r.order_check is .{'FirstParentOrderOnlyPass' if ps[i][0]==w['selected'] else 'FirstParentOrderMismatch'}"]
  else:lines+=["assert r.fixed_proof is .None && r.order_check is .NotApplicable"]
 test(f"{name} original archive typed profile numeric and exact higher parents",lines,full)
 receipts[name]=dict(corpus=dirname,archive_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),source_rows=n,policy=conf,pin=pin,levels=expected_levels,proof_levels=measured,
     proofs=[None if v is None else v.hex() for v in proofs],numeric=W)
 if name=="custom6":
  fn("custom6_levels","Vec<u64>",lit(measured))
  test("wrong independently provided level claim fails exact indirect sets",[
      "let lv=custom6_levels()","lv[1]=0",
      "assert check_complete_parent_levels(.ArchiveCustomPruning,custom6(),lv) is .Err(.ParentLevelMismatch)"])
  test("same archive commitment cannot switch profiles",[
      f"assert bind_known_archive(.ArchiveGoReference,custom6(),custom6_pin(),{clock}) is .Err(.UnknownArchivePin)"])
  test("wrong pin cannot authorize archive",[
      "let pin=custom6_pin()","pin[0]=pin[0]^1u8",
      f"assert bind_known_archive(.ArchiveCustomPruning,custom6(),pin,{clock}) is .Err(.UnknownArchivePin)"])
 print(name,n,"pin",pin.hex(),flush=True)
# All four configured genesis anchors, including mainnet checkpoint.
for name,g in gen.items():
 fn("genesis_"+name,"HeaderInput",src_code(he(g["genesis_hash"]),he(g["header_preimage"])))
 hist="CheckpointImportRequired" if g["genesis_daa_score"] else "ConfiguredGenesisOnly"
 test(name+" exact configured genesis not ordinary version2",[
     f"let .Ok(x)=inspect_header(.{name},genesis_{name}(),0) else {{assert false;return}}",
     "assert x.version_class is .GenesisAnchor && x.isolation is .None",
     f"assert x.declared_daa=={g['genesis_daa_score']} && x.history is .{hist}",
     "assert !x.daa_pmt_context_checked && !x.exact_indirect_parents_checked && !x.live_admission_allowed"])
# Actual complete TN10 getBlocks public data. Per-hash projection is
# specifically incomplete; never use its provided identity as genuine.
bp=HERE.parent/"live-header-fixtures/fixtures/tn10-getblocks.json";rest_path=HERE.parent/"live-header-fixtures/fixtures/tn10-headers.json"
rest=defs(HERE.parent/"pow-validation/generate.py",{"header_bytes"},{"le":lambda n,w: int(n).to_bytes(w,"little"),"binary":he})["header_bytes"]
B=json.load(open(bp))["capture"]["response"]["blocks"];tn=[]
for j,b in enumerate(B):
 h=b["header"];id=he(b["verboseData"]["hash"]);raw=rest(h)
 assert env["b2"](raw,b"BlockHash")==id
 pre=env["b2"](rest(h,True),b"BlockHash")
 v,it=env["pe"]["pow_value"](pre,int(h["timestamp"]),int(h["nonce"]))
 assert int.from_bytes(v,"little")<=env["pe"]["decode"](h["bits"])
 lv=max(250-int.from_bytes(v,"little").bit_length(),0)
 fn("tn"+str(j),"HeaderInput",src_code(id,raw))
 clock=int(h["timestamp"])+1000
 test(f"real complete TN10 header {j} isolated proof but genuine predecessor history absent",[
    f"let .Ok(x)=inspect_header(.Testnet10,tn{j}(),{clock}) else {{assert false;return}}",
    "assert x.policy.rate_era is .PostCrescendoHistory && x.version_class is .CurrentVersion2",
    f"assert x.declared_daa=={h['daaScore']} && x.proof_valid==.Some(true) && x.measured_level==.Some({lv}u64)",
    f"assert x.evaluated_pow==.Some({lit(v)}) && x.history is .CurrentPredecessorHistoryMissing",
    "assert !x.exact_indirect_parents_checked && !x.daa_pmt_context_checked && !x.live_admission_allowed",
    "assert !x.policy.configurable_toccata_activation && x.policy.window_rules.difficulty_interval==40 && x.policy.historical_bps==10"])
 tn.append(dict(id=id.hex(),raw=raw.hex(),proof=v.hex(),proof_level=lv,daa=int(h["daaScore"]),parent_count=len(h["parents"][0]["parentHashes"])))
e=json.load(open(rest_path))["blocks"][0]["response"];h=e["header"];id=he(e["verboseData"]["hash"]);raw=rest(h);assert env["b2"](raw,b"BlockHash")!=id
fn("incomplete_projection","HeaderInput",src_code(id,raw))
test("incomplete per-hash TN10 projection fails identity",["assert inspect_header(.Testnet10,incomplete_projection(),0) is .Err(.IdentityMismatch)"])
test("TN10 real bundle cannot synthesize a configured genesis and parent levels",["assert check_complete_parent_levels(.Testnet10,[tn0(),tn1()],[250,0]) is .Err(.MissingHistory)"])
# Boundary source test: exact default parameters and historical BPS
# vs invariant current service; no inferred independent Toccata threshold.
for profile,act in [("Mainnet",110165000),("Testnet10",88657000)]:
 for ii,d in enumerate([act-1,act,act+1]):
  expected=1 if d<act else 10
  test(f"{profile} typed boundary score {d}",[
      f"let p=policy(.{profile},{d})",
      f"assert p.crescendo_activation=={act} && p.historical_bps=={expected} && p.current_service_bps==10",
      f"assert p.rate_era is .{'PreCrescendoHistory' if d<act else 'PostCrescendoHistory'}",
      f"assert p.crescendo_active=={litb(d>=act)} && !p.configurable_toccata_activation",
      "assert p.release_header_version==2 && p.legacy_tx_version==0 && p.toccata_tx_version==1",
      "assert p.window_rules.difficulty_capacity==661 && p.window_rules.difficulty_interval==40 && p.window_rules.pmt_interval==100",
      "assert p.window_rules.difficulty_min==150 && p.window_rules.target_time_ms==100 && p.window_rules.pmt_capacity==27"])
for profile in ["Devnet","Simnet"]:
 test(profile+" always active current service",[
     f"let p=policy(.{profile},0)","assert p.rate_era is .AlwaysActiveDefault && p.crescendo_active && p.current_service_bps==10 && p.historical_bps==10",
     f"assert p.parameters.skip_proof_of_work=={litb(profile=='Simnet')} && p.parameters.max_block_level==250",
     "assert !p.configurable_toccata_activation"])
# Verify exact full publicly supplied archive override config comparison.
for profile,rec in [("ArchiveCustomPruning",receipts["custom6"]),("ArchiveGoReference",receipts["goref6"])]:
 c=rec["policy"];ls=[f"let x=policy(.{profile},212)","let p=x.parameters",
     "assert x.rate_era is .ArchiveAlwaysActiveOverride && x.crescendo_active && x.historical_bps==1 && x.current_service_bps==1 && !x.configurable_toccata_activation"]
 for k,v in c.items():
  if k=="blockrate":
   for a,z in v.items():ls.append(f"assert p.blockrate.{a}=={z}")
  elif k=="block_mass_limits":
   for a,z in v.items():ls.append(f"assert p.block_limits.{a}=={z}")
  elif k=="block_lane_limits":
   for a,z in v.items():ls.append(f"assert p.block_limits.{a}=={z}")
  elif k=="crescendo_activation":ls.append(f"assert p.crescendo_activation.daa_score=={v}")
  else:ls.append(f"assert p.{k}=={litb(v)}")
 test(profile+" public exact override fields",ls)
# Actual legacy v0 ordinary and v1 coinbase version/shape from public
# custom source row212. This is read-only shape evidence, no script/funds.
archive_p=ROOT/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
with gzip.open(archive_p,"rt") as f:
 next(f);first_rows=[json.loads(next(f)) for _ in range(213)]
def tx_code(t):
 inputs=[];outputs=[]
 for i in t["inputs"]:
  o=i["previousOutpoint"];commit=(".Sigops("+str(i["sigOpCount"] or 0)+")") if t["version"]==0 else (".Budget("+str(i["computeBudget"] or 0)+")")
  inputs.append("kaspa.validation.Input{transaction_id:"+lit(he(o["transactionId"]))+",index:"+str(o["index"])+",signature_script:"+lit(he(i["signatureScript"] or ""))+",sequence:"+str(i["sequence"] or 0)+",commit:"+commit+"}")
 for o in t["outputs"]:
  assert o.get("covenant") is None;sp=he(o["scriptPublicKey"])
  outputs.append("kaspa.validation.Output{value:"+str(o["value"])+",script_version:"+str(int.from_bytes(sp[:2],"little"))+",script:"+lit(sp[2:])+",covenant:.None}")
 return "kaspa.validation.Tx{version:"+str(t["version"])+",inputs:["+','.join(inputs)+"],outputs:["+','.join(outputs)+"],lock_time:"+str(t["lockTime"])+",subnet:"+lit(he(t["subnetworkId"]))+",gas:"+str(t["gas"])+",payload:"+lit(he(t["payload"]))+",storage_mass:"+str(t["storageMass"])+"}"
fn("original_coinbase_early","kaspa.validation.Tx",tx_code(first_rows[1]["transactions"][0]))
fn("original_ordinary_212","kaspa.validation.Tx",tx_code(first_rows[212]["transactions"][1]))
fn("original_coinbase_212","kaspa.validation.Tx",tx_code(first_rows[212]["transactions"][0]))
test("actual archive v1 coinbase at DAA0 and later v0 ordinary are versioned shape only",[
    "let a=check_tx_shape(.ArchiveCustomPruning,0,original_coinbase_early())",
    "assert a.scope is .ExplicitArchiveOverrideOnly && a.version is .CodedToccataV1 && a.outcome is .Ok(_)",
    "assert !a.accepted_transaction && !a.independent_toccata_activation_proven",
    "let b=check_tx_shape(.ArchiveCustomPruning,210,original_ordinary_212())",
    "assert b.version is .LegacyV0 && b.outcome is .Ok(_) && !b.accepted_transaction",
    "let c=check_tx_shape(.Testnet10,88656999,original_coinbase_early())",
    "assert c.scope is .LegacyHistoricalContextUnavailable && c.version is .CodedToccataV1 && c.outcome is .Ok(_) && !c.accepted_transaction"])
test("custom K payout cap vs ordinary release/GoReference is not inferred from DAA",[
    "let tx=original_coinbase_212()","let o=tx.outputs[0].clone()",
    "while tx.outputs.len()<23 {tx.outputs.push(o.clone())}",
    "let a=check_tx_shape(.ArchiveCustomPruning,210,tx)",
    "assert a.outcome is .Err(.CoinbaseTooManyOutputs(23,22))",
    "let b=check_tx_shape(.ArchiveGoReference,210,tx)",
    "assert b.outcome is .Ok(_) && !b.accepted_transaction"])
test("version and commit/lane shape diagnostic only, no historical activation invented",[
    "let t=original_ordinary_212()","t.gas=1",
    "assert check_tx_shape(.ArchiveCustomPruning,210,t).outcome is .Err(.GasBeforeToccata)",
    "t.gas=0;t.version=1",
    "assert check_tx_shape(.ArchiveCustomPruning,210,t).outcome is .Err(.SigopCountInV1(_,_))",
    "t.inputs[0].commit=.Budget(1);t.gas=1",
    "assert check_tx_shape(.ArchiveCustomPruning,210,t).outcome is .Err(.GasOnSystemSubnet)",
    "t.subnet[1]=1",
    "let a=check_tx_shape(.ArchiveCustomPruning,210,t)",
    "assert a.outcome is .Ok(_) && !a.accepted_transaction && !a.independent_toccata_activation_proven"])
test("legacy non-genesis version authentic hash still rejected under pinned current release",[
    "let s=tn0()","let .Some(h)=kaspa.header.parse_preimage(s.preimage) else {assert false;return}",
    "h.version=1;h.daa_score=88656999",
    "let .Some(raw)=kaspa.header.preimage(h) else {assert false;return}",
    "let .Some(id)=kaspa.hash.header_hash(h) else {assert false;return}",
    "let .Ok(x)=inspect_header(.Testnet10,HeaderInput{id:id,preimage:raw},1840000000000) else {assert false;return}",
    "assert x.version_class is .HistoricalVersionOnly && x.policy.rate_era is .PreCrescendoHistory",
    "assert x.isolation==.Some(.Rejected(.WrongBlockVersion(1,2)))",
    "assert x.history is .LegacyRulesUnavailable && x.proof_valid is .None && !x.live_admission_allowed"])
ident="namespace kaspa.profile_context\n\nfn known_original_pin(p:Profile,n:u64,id:[u8])->bool {\n"+"\n".join(f"    if p is .{p} && n=={n} && id=={lit(pin)} {{return true}}" for p,n,pin in pins)+"\n    false\n}\n"
receipt=dict(pin=PIN,default_params_source_sha=hashlib.sha256(params_src.encode()).hexdigest(),services_source_sha=hashlib.sha256(service.encode()).hexdigest(),
    archive=conv(receipts),actual_TN10_source_sha=hashlib.sha256(bp.read_bytes()).hexdigest(),actual_TN10=tn,
    incomplete_projection_source_sha=hashlib.sha256(rest_path.read_bytes()).hexdigest(),
    actual_archive_tx_shape_source=dict(corpus_sha256=hashlib.sha256(archive_p.read_bytes()).hexdigest(),
        early_coinbase_header=first_rows[1]["header"]["hash"],early_coinbase_daa=first_rows[1]["header"]["daaScore"],
        early_coinbase_version=first_rows[1]["transactions"][0]["version"],
        ordinary_source_header=first_rows[212]["header"]["hash"],ordinary_source_daa=first_rows[212]["header"]["daaScore"],
        ordinary_source_version=first_rows[212]["transactions"][1]["version"],scope="structural current version/limit checks only, no authorization or historical activation"),
    sources_sha256={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in [
        "consensus/core/src/config/params.rs","consensus/src/consensus/services.rs",
        "consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs",
        "consensus/src/pipeline/header_processor/post_pow_validation.rs",
        "consensus/src/pipeline/virtual_processor/utxo_validation.rs",
        "consensus/src/processes/parents_builder.rs","consensus/src/processes/window.rs",
        "consensus/src/processes/difficulty.rs","consensus/src/processes/past_median_time.rs",
        "consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs",
        "consensus/core/src/header.rs"]},
    scope="isolated actual TN10 proof only; no genuine predecessor/current history; exact independently pinned skip-PoW archive context/higher levels; historical/versioned dispatch only")
outputs={"known_pins.blood":ident,"profile_tests.blood":"\n\n".join(parts)+"\n","native_full_tests.blood":"\n\n".join(native)+"\n","source-receipt.json":json.dumps(receipt,indent=2,sort_keys=True)+"\n"}
a=argparse.ArgumentParser();a.add_argument("--check",action="store_true");opt=a.parse_args()
for f,s in outputs.items():
 if opt.check:assert (HERE/f).read_text()==s,f
 else:(HERE/f).write_text(s)

#!/usr/bin/env python3
"""Independently compare a completed BK003 local native run against exact digest reference.
Only caller-supplied synthetic fixture outputs and pinned binary paths are accessed.
Raw archived frame bytes are hashed in memory, never printed, written, or returned.
This does not execute native binaries, connect sockets, modify state or contact providers.
"""
import argparse, hashlib, json, re, struct
from pathlib import Path
from collections import defaultdict

def must(ok,msg):
    if not ok: raise ValueError(msg)
def h(x): return hashlib.sha256(x).hexdigest()
def filehash(p):
    q=hashlib.sha256()
    with p.open("rb") as f:
        for x in iter(lambda:f.read(65536),b""):q.update(x)
    return q.hexdigest()
def j(p):return json.loads(p.read_bytes())
def packed(frames):
    return h(b"KBAWHSM1"+struct.pack("<I",len(frames))+b"".join(
       bytes([d=="recv"])+struct.pack("<I",len(raw))+raw for d,raw in frames))
def digest_events(log):
    out=[]
    for line in log:
        if line.startswith("EVENT "):
            _,d,x=line.split(" ",2)
            must(d in ("send","recv"),"invalid event direction")
            b=bytes.fromhex(x)
            out.append((d,h(b),len(b)))
    return out
def expected_events(ref):
    return [(e["direction"],e["wire_sha256"],e["wire_bytes"]) for e in ref]
def projected_content(events):
    return [{k:v for k,v in e.items() if k not in ("wire_hex","count")} for e in events]
def parse_fields(line,prefix):
    must(line.startswith(prefix),"missing marker")
    return dict(x.split("=",1) for x in line[len(prefix):].split(" PID ",1)[0].split())
def one(lines,prefix):
    x=[l for l in lines if l.startswith(prefix)]
    must(len(x)==1,"expected exactly one "+prefix)
    return x[0]
def stage_verify(build,native,pins):
    must(build["source_delta"]==pins,"native manifest did not build audited source")
    for name,b in build["build_results"].items():
        p=native/"bin"/name
        must(p.stat().st_size==b["bytes"] and filehash(p)==b["sha256"],"native executable mismatch")
    must(set(build["build_results"])=={"producer","server","requester","negative"},"build roster mismatch")
    out={}
    for stage, rec in build["staged_source_evidence"].items():
        manifest=native/(stage+"-candidate.json");rows=j(manifest)
        must(filehash(manifest)==rec["manifest_sha256"] and len(rows)==rec["source_count"],
             "staged manifest hash/count mismatch")
        for name,expected in rows.items():
            must(filehash(native/stage/name)==expected,"staged source changed")
        out[stage]=len(rows)
    return out

def audit(reference,qa,run,native,pins_file):
    ref=j(reference);rpath=qa/"ACTUAL-RECEIVED-NEGOTIATION.json";actual=j(rpath)
    cap_path=qa/"ACTUAL-RAW-LOCAL.json";cap=j(cap_path)
    must(filehash(cap_path)==actual["actual_on_demand_capture_sha256"],"capture digest mismatch")
    must(ref["status"]=="SOURCE_DERIVED_UNEXECUTED","reference provenance")
    build_path=native/"NATIVE-BUILD-VERIFICATION.json";build=j(build_path)
    stage_count=stage_verify(build,native,j(pins_file))
    mapkeys={"producer":"producer_binary_sha256","server":"reader_binary_sha256",
             "requester":"requester_binary_sha256","negative":"negative_binary_sha256"}
    for name,key in mapkeys.items():
        must(actual[key]==build["build_results"][name]["sha256"],"actual native build receipt mismatch")
    must(build["Blood_repository_main"]==ref["base_commit"],"source base mismatch")
    prior=ref["prior_provider_expected"]
    must(actual["historical_only"] is True and actual["public_network"] is False and
         actual["current_admission"] is False and actual["current_state_write"] is False and
         cap["current_admission"] is False,"authority boundary changed")
    must(actual["actual_upstream_events"]==459 and actual["actual_upstream_producer_requests_match"] is True
         and actual["original_actual_peer_pack_sha256"]==prior["upstream_peer_pack_sha256"],"upstream source identity")
    s=actual["archival_state"]
    must(s["verifiedArchiveOnly"] is True and s["currentAdmissionAllowed"] is False and s["activeCurrentStateWriteAllowed"] is False
         and s["gdConsensusStatusIssued"] is False and actual["contextual_depth"]["actualValidStatus"] is False
         and actual["contextual_depth"]["currentAdmissionAllowed"] is False and
         actual["archive_virtual"]["actualRuntimeVirtualStatus"] is False and
         actual["archive_virtual"]["currentAdmissionAllowed"] is False,"current authority marker")
    must(s["proofGeneration"]==prior["proof_generation"] and s["state"]["digest"]==prior["state_generation"]
         and s["state"]["root"]==prior["state_root"] and
         actual["contextual_depth"]["rangeDepthPin"]==prior["depth_pin"],"original archive generation mismatch")
    iso=actual["isolation"]
    must(iso["outer_namespace"]!=iso["inner_namespace"] and iso["interfaces"]==iso["ipv6_interfaces"]==["lo"]
         and len(iso["ipv4_routes"].strip().splitlines())==1 and iso["bind_verified"] is True
         and iso["reverified_after_children"] is True and iso["pid_namespace_init"]==1,
         "isolated runtime receipt mismatch")
    provider=actual["native_receiver_state_reader_pid"];producer=actual["upstream_producer_pid"]
    must(provider!=producer,"producer/provider process identity")
    for role in ["consumer","producer"]:
        must((run/role/"stderr").read_bytes()==b"","native role stderr")
    log=(run/"consumer"/"stdout").read_text().splitlines()
    prod=(run/"producer"/"stdout").read_text().splitlines()
    prior_wire=[]
    for line in log:
        if line.startswith("EVENT "):
            _,d,x=line.split(" ",2);prior_wire.append((d,bytes.fromhex(x)))
    must(len(prior_wire)==459 and packed(prior_wire)==prior["upstream_peer_pack_sha256"],"actual original frame pack")
    observed_prod=[bytes.fromhex(l.split(" ",3)[3]) for l in prod if l.startswith("ACTUAL REQUEST ")]
    must(observed_prod==[b for d,b in prior_wire if d=="send"],"producer receipts vs actual upstream")
    must(f"ARCHIVE PEER READER CLOSED PID {provider} archivalOnly=true currentAdmission=false" in log,
         "provider did not report terminal clean scope")
    ready,closed,refused,accepted={}, {}, {}, {}
    req=defaultdict(list);res=defaultdict(list)
    marker_order=[]
    for pos,l in enumerate(log):
        m=re.fullmatch(r"ARCHIVE PEER TRANSPORT ACCEPT (\d+) active=(1|2)",l)
        if m:
            k,n=map(int,m.groups());must(k not in accepted,"duplicate accept")
            accepted[k]=(pos,n);marker_order.append({"connection":k,"kind":"ACCEPT","active":n});continue
        m=re.fullmatch(r"ARCHIVE PEER SESSION READY (\d+) reader=(17|18) protocol=(10|11)",l)
        if m:
            k,i,p=map(int,m.groups());must(k not in ready,"duplicate readiness")
            ready[k]=(pos,i,p);marker_order.append({"connection":k,"kind":"READY","reader":i,"protocol":p});continue
        m=re.fullmatch(r"ARCHIVE PEER READER REFUSED (\d+) archivalFrames=0",l)
        if m:
            k=int(m[1]);must(k not in refused,"duplicate refusal")
            refused[k]=pos;marker_order.append({"connection":k,"kind":"REFUSED","archive_frames":0});continue
        m=re.fullmatch(r"ARCHIVE PEER READER CONNECTION (\d+) CLOSED PID (\d+) pong=true rejected=false idle=true requests=(\d+) responses=(\d+) reader=(17|18)",l)
        if m:
            k,p,nq,ns,i=map(int,m.groups());must(k not in closed and p==provider,"wrong terminal provider")
            closed[k]=(pos,nq,ns,i);marker_order.append({"connection":k,"kind":"CLOSED","requests":nq,"responses":ns,"reader":i});continue
        m=re.fullmatch(r"READ (REQUEST|RESPONSE) (\d+) (\d+) ([0-9a-f]+)",l)
        if m:
            side,k,i,x=m.groups();k=int(k);i=int(i);v=bytes.fromhex(x)
            dst=req if side=="REQUEST" else res
            must(i==len(dst[k]),"provider frame index mismatch")
            dst[k].append((h(v),len(v)));continue
    must(set(accepted)==set(range(13)) and max(n for _,n in accepted.values())==2,"actual bounded accepts")
    must(set(refused)=={0,1,2,3,6,9,10} and set(ready)==set(closed)=={4,5,7,8,11,12},
         "unexpected observed case roster")
    roster={"p0":(0,17,0),"p9":(1,17,9),"p12":(2,17,12),"wrong-network":(3,17,10),
            "wrong-id":(6,19,10),"wrong-agent":(9,17,10),"duplicate":(10,17,11)}
    full={"reverse-v11":(17,11),"reverse-v10":(17,10),"reader18-v10":(18,10),
          "reader18-v11":(18,11),"pair-v11-r17":(17,11),"pair-v10-r18":(18,10)}
    captured={x["case"]:x for x in cap["cases"]};cases=actual["cases"]
    must(len(cases)==len(captured)==13 and {row["case"] for row in cases}==set(roster)|set(full),
         "receipt/capture scope mismatch")
    must(len({row["provider_index"] for row in cases})==13 and len({row["local_pid"] for row in cases})==13 and
         not ({provider,producer}&{row["local_pid"] for row in cases}),"separate requester processes")
    expected=ref["positive_expected"];ev=expected["events"];wanted=expected_events(ev)
    er=[(a[1],a[2]) for a in wanted if a[0]=="send"];es=[(a[1],a[2]) for a in wanted if a[0]=="recv"]
    out=[];frame_count=0;request_count=0;response_count=0
    want_projection=projected_content(ev)
    for row in cases:
        tag=row["case"];k=row["provider_index"];cc=captured[tag]
        must(all(cc[n]==v for n,v in row.items()),"captured case aggregate mismatch")
        home=run/("bk003-"+tag)
        must((home/"stderr").read_bytes()==b"","unexpected requester stderr")
        lines=(home/"stdout").read_text().splitlines()
        got=cc["events"]
        must(row["proof_files_unchanged"]==8 and row["state_files_unchanged"]==35,"per-case retained file claim")
        if tag in full:
            i,p=full[tag];must(ready[k][1:]==(i,p) and closed[k][1:]==(26,120,i)
                               and accepted[k][0]<ready[k][0]<closed[k][0],
                               "per-case ready then close")
            must(row["candidate_only"] is True and row["refused_before_archive"] is False and
                 (row["reader_identity"],row["reader_protocol"])==(i,p),"positive row identity")
            must(digest_events(lines)==wanted and projected_content(got)==want_projection
                 and len(got)==146 and row["archive_frames"]==146,"requester exact original digests")
            for frame in got:
                raw=bytes.fromhex(frame["wire_hex"])
                must(h(raw)==frame["wire_sha256"] and len(raw)==frame["wire_bytes"],"capture digest integrity")
            must(req[k]==er and res[k]==es,"independent provider digests did not match requester/archive reference")
            must(f"DYNAMIC HANDSHAKE {p} matched_pong=true PID {row['local_pid']}" in lines and
                 f"DYNAMIC HANDSHAKE protocol={p} localArchiveOnly=true reader={i}" in lines,"actual handshake absent")
            pfx=parse_fields(one(lines,"LOCAL PREFIX "),"LOCAL PREFIX ")
            must(pfx["source"]==expected["local_prefix_source_sha256"] and pfx["count"]=="212"
                 and pfx["archivalOnly"]=="true" and pfx["currentAdmission"]=="false"
                 and filehash(home/"local-prefix.bin")==expected["local_prefix_source_sha256"],"original local prefix")
            loc=parse_fields(one(lines,"DYNAMIC LOCATOR "),"DYNAMIC LOCATOR ")
            must(loc=={"source":expected["locator"]["source_pin"],"restarts":"0","zooms":"4",
                       "currentAuthority":"false","transmitHeadersAllowed":"false"},"locator authority/result")
            acq=parse_fields(one(lines,"DYNAMIC ACQUIRED "),"DYNAMIC ACQUIRED ")
            must(acq=={**{k:str(v) for k,v in expected["acquisition"].items()},
                      "currentAdmission":"false","archiveStateApplied":"false"},"acquisition exact reference")
            out.append({"case":tag,"connection":k,"outcome":"FULL_ARCHIVE_CANDIDATE","reader":i,"protocol":p,
                        "request_frames":26,"response_frames":120,"header_count":112,"body_count":108,
                        "reference_event_digests_sha256":h(json.dumps(want_projection,sort_keys=True,separators=(",",":")).encode())})
            frame_count+=146;request_count+=26;response_count+=120
        else:
            n,i,p=roster[tag]
            must(k==n and not req[k] and not res[k] and got==[] and row["archive_frames"]==0 and
                 row["candidate_only"] is False and row["refused_before_archive"] is True and accepted[k][0]<refused[k],
                 "negative produced archive frames or fake refusal")
            must(lines==[f"NEGATIVE VERSION REFUSED mode={tag} code=3 archivalFrames=0"],"actual InvalidArgument refusal absent")
            out.append({"case":tag,"connection":k,"outcome":"REFUSE_BEFORE_ARCHIVE",
                        "tested_reader":i,"tested_version":p,"wire_refusal_code":3,"request_frames":0,"response_frames":0})
    must((frame_count,request_count,response_count)==(876,156,720),"aggregate archive frame count")
    a,b=ready[11][0],ready[12][0]
    must(max(a,b)<min(closed[11][0],closed[12][0]) and
         {(ready[k][1],ready[k][2]) for k in [11,12]}=={(17,11),(18,10)} and actual["overlapping_readers"] is True,
         "no observed distinct contemporaneous READY pair")
    must(actual["proof_hashes"]==prior["proof_files"] and actual["state_hashes"]==prior["state_files"],
         "retained archive receipt hashes differ from original")
    matrix={("proof-"+k):v for k,v in prior["proof_files"].items()}
    matrix.update({("state-"+k):v for k,v in prior["state_files"].items()})
    dur=run/"durable"
    must(set(x.name for x in dur.iterdir())==set(matrix) and len(matrix)==43,"unexpected durable files")
    for name,expected_hash in matrix.items():
        must(filehash(dur/name)==expected_hash,"final immutable archive file digest mismatch")
    return {"result":"PASS","scope":"Independent actual result/digest/source audit, no additional socket execution",
      "reference_sha256":filehash(reference),"actual_receipt_sha256":filehash(rpath),
      "actual_capture_sha256":filehash(cap_path),"native_build_receipt_sha256":filehash(build_path),
      "native_binaries":build["build_results"],"stage_source_hashes_checked":stage_count,
      "positive_cases":6,"negative_cases":7,"archive_application_frames":876,"request_frames":156,"response_frames":720,
      "provider_and_requester_frames_exact_to_original":True,"observed_upstream_frames":459,
      "final_provider_files_exact_original":43,"per_case_retained_before_after_receipts_checked":True,
      "actual_distinct_ready_overlap":True,"marker_order":marker_order,"case_digest_projection":out,
      "fixture_schedule_difference":"Reference case order/identity assignments were proposed. Actual tests interleave early negative cases, reverse v11 then v10 on reader17, reconnect reader18 v10 then v11, and overlap reader17 v11 with reader18 v10. Duplicate version test is 10 then 11, before Ready. REFUSED is atomic terminal, not a second synthesized CLOSED marker. No additional proposed order is claimed.",
      "historical_only":True,"public_network":False,"current_admission":False,"current_state_write":False,
      "archive_state_applied":False,"full_live_sync":False,"duplicate_protocol_test_credit":0}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ["reference","qa","run","native","pins"]:p.add_argument("--"+n,type=Path,required=True)
    q=p.parse_args()
    print(json.dumps(audit(q.reference,q.qa,q.run,q.native,q.pins),indent=2))

#!/usr/bin/env python3
"""Check QA's published digest-only projection against the private synthetic local observation.
No process starts, socket connections, raw output, or file changes.
"""
import argparse,hashlib,json
from pathlib import Path

def calc(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,label):
    if not ok:raise ValueError(label)
def review(d,ref_path):
    p=d/"ACTUAL-DIGEST-ONLY.json";safe=json.loads(p.read_bytes())
    ref=json.loads(ref_path.read_bytes())
    actual=json.loads((d/"ACTUAL-RECEIVED-NEGOTIATION.json").read_bytes())
    c=json.loads((d/"ACTUAL-RAW-LOCAL.json").read_bytes())
    exp=[{k:v for k,v in e.items() if k!="count"} for e in ref["positive_expected"]["events"]]
    r={x["case"]:x for x in c["cases"]};a={x["case"]:x for x in actual["cases"]}
    need(safe["actualAggregateSha256"]==calc(d/"ACTUAL-RECEIVED-NEGOTIATION.json"),"aggregate identity")
    need(safe["unpublishedPrivateCaptureSha256"]==calc(d/"ACTUAL-RAW-LOCAL.json"),"capture identity")
    need(len(safe["cases"])==len(r)==len(a)==13 and len({x["case"] for x in safe["cases"]})==13,
         "unique case roster")
    count=0
    for row in safe["cases"]:
        tag=row["case"];actualrow=a[tag]
        need(all(actualrow[k]==v for k,v in row.items() if k!="event_digests"),"case metadata differs")
        exact=[{k:v for k,v in e.items() if k!="wire_hex"} for e in r[tag]["events"]]
        need(row["event_digests"]==exact==(exp if row["candidate_only"] else []),"event digests differ")
        count+=len(exact)
    need(count==876,"event total")
    need(safe["currentAdmission"] is safe["currentStateWrite"] is safe["publicNetwork"] is False and safe["historicalOnly"] is True,
         "authority boundary")
    text=p.read_text()
    for marker in ['"wire_hex"',"/workspace/","/home/","local_pid","native_receiver_state_reader_pid"]:
        need(marker not in text,"raw or local/private field present")
    return {"result":"PASS","qa_digest_only_sha256":calc(p),"reference_sha256":calc(ref_path),
            "all_13_case_metadata_exact":True,"all_876_event_digest_records_exact_to_capture_and_reference":True,
            "no_raw_wire_or_private_path_or_process_identifiers":True,"duplicate_protocol_test_credit":0}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--qa",required=True,type=Path);p.add_argument("--reference",required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(review(a.qa,a.reference),indent=2))

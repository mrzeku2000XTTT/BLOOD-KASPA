#!/usr/bin/env python3
"""Use the unchanged isolated native transport/physical oracle harness;
one added assertion of the same-process mandatory contextual receipt."""
from pathlib import Path
import argparse,hashlib,json,os,sys
H=Path(__file__).resolve().parent;P=H.parent;L=P/'archive-live-ibd-state-loopback'
sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
p=L/'verify_live.py';assert sha(p.read_bytes())=='bb28979f6d6f1d8e8ef8a92bf49497c25d29160dada1ebda468b1f385166b359'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('  report=None;proof_hashes={};state_hashes={}', '  report=None;depth_report=None;proof_hashes={};state_hashes={}')
needle='   proof_hashes=exact_disk(pp,physical_proof);state_hashes=exact_disk(sp,physical_state)'
replace(needle,'''   depth_lines=[l[len('LIVE DEPTH '):]for l in cl if l.startswith('LIVE DEPTH {')];assert len(depth_lines)==1
   depth_report=json.loads(depth_lines[0]);assert depth_report==expected_depth,(depth_report,expected_depth)
   assert cl.index('LIVE DEPTH '+depth_lines[0])<cl.index('LIVE STATE '+lines[0])
'''+needle)
replace('archival_state=report,elapsed_seconds=', 'archival_state=report,contextual_depth=depth_report,elapsed_seconds=')
# Functions from the original independently verified harness retain their
# original location and all exact schema/PID/network/physical checks.
g={'__name__':'depth_checked_original_harness','__file__':str(p)}
exec(compile(s,str(p),'exec'),g)
def main():
 a=argparse.ArgumentParser()
 for k in ('server','client','inputs','run-root','receipt'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
 iso=g['iso'];isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 core=json.loads((H/'source-receipt.json').read_text())
 REC=P/'archive-one-stream-checkpoint-recovery';C=P/'archive-complete-ibd-loopback'
 d,whole,proof,states,*_=g['independent'].build(C/'ACTUAL-COMPLETE-IBD.json')
 assert json.loads((REC/'oracle.json').read_text())==d and len(proof)==8 and len(states[1])==35
 j=json.loads((C/'FIXTURES.json').read_text())
 for n,k in [('archive.bin','source_pin'),('plan.bin','trust_plan_pin'),('local-complement.bin','local_pin')]:assert sha((o.inputs/n).read_bytes())==d[k]
 expected=dict(d['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:d['state_generations'][1][k]for k in g['STATE_KEYS']}})
 identity=sha(b'KBLDEP01'+bytes.fromhex(expected['identity'])+bytes.fromhex('1b36b3e3dcb772ef16afc367994d90261180fdcdd17041b73b3102a8d72c8249')+bytes.fromhex(core['digest']))
 g['expected_depth']=dict(scope='archive skip-PoW retained context only',identity=identity,rangeDepthPin=core['digest'],originalContextPin=core['original_context'],point=206,high=320,received=115,trustedOverlap=6,newContextRows=109,selectedPathLength=42,selectedExcludesPoint=5,originMerge=109,originFinality=109,actualDagFutureSelectedMiss212=True,actualSelectedPath206To320=True,historicalOriginalSupplement=True,proofAndBodyStateBoundBeforeWrite=True,actualValidStatus=False,currentAdmissionAllowed=False)
 # No significant incoming response is embedded in either executable or
 # any consumer-local fixture. Match every actual raw envelope independently
 # against the exact prior original wire and source.
 prior=json.loads((C/'ACTUAL-COMPLETE-IBD.json').read_text())
 remote=[bytes.fromhex(x['wire_hex'])for x in prior['events']if x['direction']=='recv'and x['field']in (25,51,57,66)]
 excluded=[o.server.read_bytes(),o.client.read_bytes()]+[(o.inputs/n).read_bytes()for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')]
 assert len(remote)==169 and all(x not in y and x.hex().encode() not in y for x in remote for y in excluded)
 o.run_root.mkdir();store=o.run_root/'durable';store.mkdir()
 result=g['case'](o,j,'full',check,expected,proof,states[1],whole,(store/'proof',store/'state'))
 # All actual bytes retained in scratch, checked exact source. Published
 # compact receipt references existing frozen identical raw event artifact.
 events=result.pop('events');assert events==prior['events']
 (o.run_root/'actual-events.json').write_text(json.dumps(events,indent=2)+'\n')
 result['actual_exact_event_vector_sha256']=sha((o.run_root/'actual-events.json').read_bytes())
 result['prior_actual_raw_capture_sha256']=sha((C/'ACTUAL-COMPLETE-IBD.json').read_bytes())
 result['compared_raw_response_absence']=len(remote)
 result['producer_binary_sha256']=sha(o.server.read_bytes());result['consumer_binary_sha256']=sha(o.client.read_bytes())
 check();isolation['pid_namespace_init']=1;isolation['reverified_after_children']=True
 result['isolation']=isolation;result['public_network']=False;result['source_receipt_sha256']=sha((H/'source-receipt.json').read_bytes())
 o.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('ACTUAL SAME-RUNNING DEPTH GATE PASS',identity,result['actual_events'],result['proof_files'],result['state_files'],flush=True)
if __name__=='__main__':main()

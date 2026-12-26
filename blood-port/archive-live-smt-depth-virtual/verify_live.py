#!/usr/bin/env python3
"""Independently check both added gate markers inside the actual SMT client."""
from pathlib import Path
import argparse,hashlib,json,os,sys
H=Path(__file__).resolve().parent;P=H.parent;L=P/'archive-live-smt-ibd-state-loopback'
sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
p=L/'verify_live.py';assert sha(p.read_bytes())=='ad687049bffda6125ae0c333482aa04b38094cd295e546a1ed1d2ee0dc9df324'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('  report=None;proof_hashes={};state_hashes={};packed_pin=None','  report=None;depth_report=None;virtual_report=None;proof_hashes={};state_hashes={};packed_pin=None')
needle='   proof_hashes=exact_disk(pp,physical_proof);state_hashes=exact_disk(sp,physical_state)'
replace(needle,'''   depth_lines=[l[len('LIVE DEPTH '):]for l in cl if l.startswith('LIVE DEPTH {')];assert len(depth_lines)==1
   virtual_lines=[l[len('LIVE VIRTUAL '):]for l in cl if l.startswith('LIVE VIRTUAL {')];assert len(virtual_lines)==1
   depth_report=json.loads(depth_lines[0]);virtual_report=json.loads(virtual_lines[0])
   assert depth_report==expected_depth,(depth_report,expected_depth)
   assert virtual_report==expected_virtual,(virtual_report,expected_virtual)
   assert cl.index('LIVE DEPTH '+depth_lines[0])<cl.index('LIVE VIRTUAL '+virtual_lines[0])<cl.index('LIVE STATE '+lines[0])
'''+needle)
replace('archival_state=report,elapsed_seconds=','archival_state=report,contextual_depth=depth_report,archive_virtual=virtual_report,elapsed_seconds=')
g={'__name__':'smt_depth_virtual_original_harness','__file__':str(p)}
exec(compile(s,str(p),'exec'),g)
def main():
 a=argparse.ArgumentParser()
 for k in ('server','client','inputs','run-root','receipt'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
 iso=g['iso'];isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 C=P/'archive-complete-ibd-loopback';REC=P/'archive-one-stream-checkpoint-recovery'
 DEP=P/'archive-live-contextual-depth';core=json.loads((DEP/'source-receipt.json').read_text())
 virtual=json.loads((H/'virtual-source-receipt.json').read_text())
 d,whole,proof,states,*_=g['independent'].build(C/'ACTUAL-COMPLETE-IBD.json')
 assert json.loads((REC/'oracle.json').read_text())==d and len(proof)==8 and len(states[1])==35
 j=json.loads((L/'FIXTURES.json').read_text())
 for n,k in [('archive.bin','source_pin'),('plan.bin','trust_plan_pin'),('local-complement.bin','local_pin')]:assert sha((o.inputs/n).read_bytes())==d[k]
 expected=dict(d['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:d['state_generations'][1][k]for k in g['STATE_KEYS']}})
 depth_identity=sha(b'KBLDEP01'+bytes.fromhex(expected['identity'])+bytes.fromhex('1b36b3e3dcb772ef16afc367994d90261180fdcdd17041b73b3102a8d72c8249')+bytes.fromhex(core['digest']))
 g['expected_depth']=dict(scope='archive skip-PoW retained context only',identity=depth_identity,rangeDepthPin=core['digest'],originalContextPin=core['original_context'],point=206,high=320,received=115,trustedOverlap=6,newContextRows=109,selectedPathLength=42,selectedExcludesPoint=5,originMerge=109,originFinality=109,actualDagFutureSelectedMiss212=True,actualSelectedPath206To320=True,historicalOriginalSupplement=True,proofAndBodyStateBoundBeforeWrite=True,actualValidStatus=False,currentAdmissionAllowed=False)
 f=virtual['forward_diff']['digest'];r=virtual['reverse_diff']['digest']
 vir_identity=sha(b'KBVJOIN1'+b''.join(bytes.fromhex(x)for x in (expected['identity'],core['digest'],virtual['digest'],f,r)))
 g['expected_virtual']=dict(scope='archival reference sink path only',identity=vir_identity,virtualPin=virtual['digest'],prefixes=110,selectedSinkChanges=79,sameSink=31,reorgs=54,finalityFallbacks=5,filteredTips=4,localComplementSinks=1,finalityPoint=206,finalSink=320,largeForkCommon=241,largeForkRemoved=5,largeForkAdded=5,stateRemove=26,stateAdd=29,forwardDiff=f,reverseDiff=r,rootBoundArchiveStates=True,actualRuntimeVirtualStatus=False,currentAdmissionAllowed=False)
 prior=json.loads((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_text())
 assert sha((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes())=='55fd30c3c52613ab2cdca5b0e55dea471b7abcc4e22fb3d4bbcb3448a84ff580'
 remote=[bytes.fromhex(x['wire_hex'])for x in prior['events']if x['direction']=='recv'and x['field']in (25,51,57,60,61,66)]
 excluded=[o.server.read_bytes(),o.client.read_bytes()]+[(o.inputs/n).read_bytes()for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')]
 assert len(remote)==171 and all(x not in y and x.hex().encode() not in y for x in remote for y in excluded)
 o.run_root.mkdir();st=o.run_root/'durable';st.mkdir()
 result=g['case'](o,j,'full',check,expected,proof,states[1],whole,(st/'proof',st/'state'))
 events=result.pop('events');assert events==prior['events']
 (o.run_root/'actual-events.json').write_text(json.dumps(events,indent=2)+'\n')
 result['actual_exact_event_vector_sha256']=sha((o.run_root/'actual-events.json').read_bytes())
 result['prior_actual_augmented_capture_sha256']=sha((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes())
 result['producer_binary_sha256']=sha(o.server.read_bytes());result['consumer_binary_sha256']=sha(o.client.read_bytes())
 result['compared_raw_response_absence']=len(remote);result['public_network']=False
 result['virtual_source_receipt_sha256']=sha((H/'virtual-source-receipt.json').read_bytes())
 result['depth_source_receipt_sha256']=sha((DEP/'source-receipt.json').read_bytes())
 # Independent receipt joining the actual measured same-PID gate outputs,
 # not a claimed consensus digest or additional native state commitment.
 result['independent_combined_receipt']=sha(b'KBSMDV01'+b''.join(bytes.fromhex(x)for x in (j['pins']['whole_pin'],j['pins']['smt_root_pin'],depth_identity,vir_identity)))
 check();isolation['pid_namespace_init']=1;isolation['reverified_after_children']=True;result['isolation']=isolation
 o.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('SAME-RUN SMT+DEPTH+VIRTUAL NATIVE PASS',result['independent_combined_receipt'],result['actual_events'],result['proof_files'],result['state_files'],flush=True)
if __name__=='__main__':main()

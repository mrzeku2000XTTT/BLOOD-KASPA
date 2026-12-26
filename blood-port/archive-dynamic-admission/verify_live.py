#!/usr/bin/env python3
"""Actual same-running archive sender + dynamic post-receive archive gate.
Use exact prior native producer/server, new actual receiver after opaque
Acquired. The independent original row319 companion is separate read-only."""
from pathlib import Path
import runpy,hashlib,sys
H=Path(__file__).resolve().parent;P=H.parent;D=P/'archive-live-dynamic-receiver';sys.dont_write_bytecode=True
s=runpy.run_path(str(D/'verify_live.py'),run_name='prior_dynamic_harness')['s']
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
# Preserve D=prior frozen dynamic source for its expected request/response
# fixture; A points to only the new gate's independent original source pins.
replace("a.add_argument('--outer-namespace',required=True);o=a.parse_args()","a.add_argument('--outer-namespace',required=True);a.add_argument('--supplement',required=True,type=Path);o=a.parse_args()")
replace(";j=json.loads((D/'FIXTURES.json').read_text());assert j['local_count']==211",";j=json.loads((D/'FIXTURES.json').read_text());assert j['local_count']==211;ad=json.loads((D.parent/'archive-dynamic-admission/FIXTURES.json').read_text());assert sha(o.supplement.read_bytes())==ad['supplement_sha256'];previous=json.loads((D/'ACTUAL-DYNAMIC.json').read_text())")
replace("subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)","decoded=subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw);assert subprocess.check_output([pro,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=decoded)==raw")
replace("  result=[];all_actual=[];loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==j['source_sha']",'''  result=[];all_actual=[];loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==j['source_sha']
  absent=0;consumer_inputs=[o.requester.read_bytes(),loc.read_bytes(),o.supplement.read_bytes()]
  for z in j['cases'][0]['events']:
   if z['direction']!='recv' or z['field'] not in (2,41,5,54) or z['wire_bytes']<=32:continue
   raw=bytes.fromhex(z['wire_hex']);_,_,_,body=envelope(raw)
   assert all(raw not in b and raw.hex().encode()not in b and body not in b for b in consumer_inputs),(z['field'],z['wire_sha256']);absent+=1
  assert absent>=108''')
replace("str(home/'local-prefix.bin'),name],cwd=home","str(home/'local-prefix.bin'),name,str(o.supplement.resolve())],cwd=home")
replace('stdout,err=q.communicate(timeout=120)','stdout,err=q.communicate(timeout=240)')
replace("   else:assert f'DYNAMIC REFUSED mode={name} candidate=false currentAdmission=false PID {q.pid}'in ls and not any(l.startswith('DYNAMIC ACQUIRED ')for l in ls)","   else:assert f'DYNAMIC REFUSED mode={name} candidate=false currentAdmission=false PID {q.pid}'in ls and not any(l.startswith('DYNAMIC ACQUIRED ')or l.startswith('DYNAMIC ARCHIVE STATE ')for l in ls)")
replace("    assert f'DYNAMIC ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {q.pid}'in ls,(ls[-3:],tokens)",'''    acquisition=f'DYNAMIC ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {q.pid}'
    assert acquisition in ls,(ls[-3:],tokens)
    gate='DYNAMIC STATE GATE missingComplement=refused mutatedComplement=refused currentAdmission=false';assert gate in ls
    x=ad['checkpoints'];dr=ad['expected_diff'];ar=f'DYNAMIC ARCHIVE STATE identity={ad["identity"]} local={ad["local_prefix_pin"]} complement={ad["supplement_sha256"]} pointRoot={ad["point"]["root"]} localRoot={x["211"]["root"]} highRoot={x["320"]["root"]} highSequence={x["320"]["sequence"]} highCheckpoint={x["320"]["pin"]} diff={dr["digest"]} localCount=203 highCount=422 remoteBodies=108 localPrefixBodies=211 localExtraBodies=1 localExtraRow=319 localExtraInHighPast=false originalOrdinary=109 removed=11 added=230 selectedSteps=40 archiveOnly=true trustedPruningAdoption=false currentAdmission=false activeCurrentWrite=false'
    assert ar in ls,(ls[-4:],ar);assert ls.index(acquisition)<ls.index(gate)<ls.index(ar)''')
replace("   assert sr==req and ss==res\n   assert exact_disk", "   assert sr==req and ss==res and act==previous['cases'][k]['events']\n   assert exact_disk")
replace("candidate_only=name=='full',receiver_refused=name!='full'","candidate_only=False,archival_state_verified=name=='full',receiver_refused=name!='full',missing_and_mutated_local_complement_refused=name=='full'")
replace("assert result[0]['candidate_only'] and all(x['receiver_refused']for x in result[1:])","assert result[0]['archival_state_verified'] and all(x['receiver_refused']for x in result[1:])")
replace("all43 sender files unchanged; receiver historical evidence only","all43 sender files unchanged; receiver complete original archival proof only")
replace("scope='Actual isolated dynamic native locator intersection/ancestry acquisition from same-running verified archive peer; local prefix replay only; structural historical candidate, no current or archive state apply'","scope='Actual isolated dynamic native locator/108 remote original blocks then full verified archival state; local prefix211 + independent local-only row319 after acquisition; no current or durable state write'")
# Preserve sender fields and exact prior observed capture, add new archived
# evidence fields and explicit scope flags. No generation of fake wire.
replace("archive_state_applied=False);o.capture.write_text","archive_state_applied=False,archival_state_verified=True,archive_checkpoint_identity=ad['identity'],local_complement_sha256=ad['supplement_sha256'],local_only_row=319,remote_body_rows=108);o.capture.write_text")
replace("archive_state_applied=False,proof_hashes=ph","archive_state_applied=False,archival_state_verified=True,actual_dynamic_reference_capture_sha256=sha((D/'ACTUAL-DYNAMIC.json').read_bytes()),archive_checkpoint=ad,remote_response_absence_count=absent,local_complement_checked_only_after_actual_exchange=True,proof_hashes=ph")
g={'__name__':'dynamic_archive_admission_harness','__file__':str(D/'verify_live.py')};exec(compile(s,str(D/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()

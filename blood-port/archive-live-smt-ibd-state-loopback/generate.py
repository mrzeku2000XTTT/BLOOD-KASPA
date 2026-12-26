#!/usr/bin/env python3
"""Independent previous full original archive plus exact original p206 KIP21 source oracles."""
from pathlib import Path
import argparse,sys,subprocess,hashlib,json,shutil,struct
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path,required=True);a.add_argument('--fixture-only',action='store_true');o=a.parse_args();o.emit.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).digest();le=lambda n:int(n).to_bytes(8,'little')
C=P/'archive-complete-ibd-loopback';L=P/'archive-live-ibd-state-loopback';S=P/'archive-smt-witness-loopback'
c=json.loads((C/'ACTUAL-COMPLETE-IBD.json').read_text());l=json.loads((L/'ACTUAL-LIVE-STATE-IBD.json').read_text());s=json.loads((S/'FIXTURES.json').read_text())
assert sha((L/'ACTUAL-LIVE-STATE-IBD.json').read_bytes()).hex()=='92760635126ea2e8d239e8f4f426c27e365aca0b194d791d826f960dd60cdad1'
assert sha((C/'ACTUAL-COMPLETE-IBD.json').read_bytes()).hex()=='93bee72c5d15debdd9caa30d28b53a4cf1ac1be81febdac6211cc4ff5bfa9983'
assert c['events']==l['events'] and len(c['events'])==456 and l['wire_and_state_same_running_native_process']
se=s['events']['full'];assert [x['field']for x in se]==[59,60,61] and [x['direction']for x in se]==['send','recv','recv']
assert s['pins']['point']==c['pins']['point_pin'] and s['pins']['archive_utxo_root']==c['pins']['root_pin'] and s['pins']['sequence']==c['pins']['sequence_pin'] and s['pins']['compact_wire_pin']==c['pins']['proof_pin'] and s['pins']['source_pin']==c['pins']['source_pin']
# Independent SMT fixture is generated from original archive and actual prior
# proof/UTXO. Once DAG's own actual native witness finishes, require exact
# raw captured positive SMT parity in addition to independent oracle.
actual_smt=S/'ACTUAL-SMT.json'
if not actual_smt.exists():
 candidates=list(S.glob('ACTUAL*.json'));actual_smt=candidates[0] if len(candidates)==1 else actual_smt
if actual_smt.exists():
 sj=json.loads(actual_smt.read_text());assert sj['events']==se or all(all(x[k]==v for k,v in e.items())for x,e in zip(sj['events'],se)) and len(sj['events'])==3
 smt_actual_sha=sha(actual_smt.read_bytes()).hex()
else:
 assert o.fixture_only,'Actual independent native SMT witness required before final same-stream test'
 smt_actual_sha=None
events=c['events'][:317]+se+c['events'][317:];assert len(events)==459
def pack(magic,events):return magic+struct.pack('<I',len(events))+b''.join(bytes([e['direction']=='recv'])+struct.pack('<I',e['wire_bytes'])+bytes.fromhex(e['wire_hex'])for e in events)
old=pack(b'KBAWHO01',c['events']);assert sha(old).hex()=='52ccba6f950f16f8afd91b7a57f4d39faf1c4354e1c7f596b2355cf9a3350e3a'
raw=pack(b'KBAWHSM1',events);assert len(raw)==342069
tp=sha(b'KBCSMT01'+bytes.fromhex(c['pins']['whole_pin'])+bytes.fromhex(s['pins']['transcript_pin'])+bytes.fromhex(s['pins']['point'])+bytes.fromhex(c['pins']['high_pin'])+le(459)+b''.join(bytes([e['direction']=='recv'])+le(e['wire_bytes'])+bytes.fromhex(e['wire_sha256'])for e in events)).hex()
pins={'old_whole_pin':c['pins']['whole_pin'],'old_packed_pin':sha(old).hex(),'source_pin':c['pins']['source_pin'],'trust_plan_pin':c['pins']['trust_plan_pin'],'point_pin':s['pins']['point'],'high_pin':c['pins']['high_pin'],'utxo_root_pin':s['pins']['archive_utxo_root'],'sequence_pin':s['pins']['sequence'],'shortcut_pin':s['pins']['shortcut'],'smt_root_pin':s['pins']['smt_root'],'smt_wire_pin':s['pins']['smt_wire_pin'],'smt_transcript_pin':s['pins']['transcript_pin'],'compact_pin':s['pins']['compact_wire_pin'],'smt_snapshot_pin':s['pins']['exact_prior_archive_snapshot_pin'],'whole_pin':tp,'packed_pin':sha(raw).hex()}
doc=dict(scope='Exact same-stream original Custom450 skip-PoW proof/trusted/UTXO/SMT/ordinary plus prior archived state gate; no original historical captured peer or current authority',pins=pins,point=206,high=320,smt_shortcut_row=3,smt_parent_row=203,smt_lanes=1,smt_samples=1,smt_app_events=3,original_app_events=456,whole_events=459,whole_bytes=len(raw),prior_live_capture_sha256=sha((L/'ACTUAL-LIVE-STATE-IBD.json').read_bytes()).hex(),prior_smt_native_actual_sha256=smt_actual_sha,app_events=[{k:v for k,v in e.items() if k!='wire_hex'} for e in events])
text='namespace kaspa.archive_smt_complete\n'+''.join(f'priv fn {k}()->Vec<u8>{{{list(bytes.fromhex(v))}}}\n'for k,v in pins.items())
for path,val in [(D/'FIXTURES.json',json.dumps(doc,indent=2)+'\n'),(D/'common/pins.blood',text)]:
 if o.write:path.write_text(val)
 else:assert path.read_text()==val,path
if not o.fixture_only:
 subprocess.run([sys.executable,str(L/'generate.py'),'--emit',str(o.emit)],check=True,timeout=1200)
 smt=o.emit/'smt-source';subprocess.run([sys.executable,str(S/'generate.py'),'--emit',str(smt)],check=True,timeout=300)
 assert (smt/'archive.bin').read_bytes()==(o.emit/'archive.bin').read_bytes()
 for n in ('prior-proof-state.bin','producer-smt.bin'):shutil.move(smt/n,o.emit/n)
 shutil.rmtree(smt)
print('Original prior456 + actual reconstructed archived SMT59/60/61 =459 expected events, packed',sha(raw).hex(),'transcript',tp,flush=True)

"""Independent single-stream actual capture partition, exact coverage pins.
Never substitutes the prior two captures for actual combined observation."""
from pathlib import Path
import hashlib,json,subprocess,sys,argparse
H=Path(__file__).resolve().parent;P=H.parent
N=P/'archive-complete-ibd-loopback';B=P/'archive-pruning-bundle-loopback';I=P/'archive-ibd-witness-loopback'
a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);a.add_argument('--write',action='store_true');o=a.parse_args()
sha=lambda b:hashlib.sha256(b).digest();le=lambda x:int(x).to_bytes(8,'little');hx=bytes.fromhex
actual=N/'ACTUAL-COMPLETE-IBD.json';raw=actual.read_bytes()
assert sha(raw).hex()=='93bee72c5d15debdd9caa30d28b53a4cf1ac1be81febdac6211cc4ff5bfa9983'
assert sha((N/'VERIFICATION.json').read_bytes()).hex()=='93963ef9a1d488c7fb8489ce39f2d20b6c0b4bb0a7ab563cc5662098ddb7f519'
j=json.loads(raw)
expected=json.load(open(N/'FIXTURES.json'));pins=expected['pins'];events=j['events']
assert len(events)==456 and j['protocol']==11 and j['current_admission']==False
assert j['one_native_bidi_stream'] and j['actual_source_and_requests_verified'] and not j['state_applied'] and not j['full_consensus_validation']
assert j['pruning_app_events']==317 and j['ordinary_app_events']==139 and j['pins']==pins
network_receipt=json.load(open(N/'VERIFICATION.json'))
assert network_receipt['actual_capture_sha256']==sha(raw).hex() and network_receipt['fixtures_sha256']==sha((N/'FIXTURES.json').read_bytes()).hex()
assert network_receipt['public_network']==False and network_receipt['isolation']['pid_namespace_init']==1 and network_receipt['isolation']['reverified_after_children']
full=next(c for c in network_receipt['cases'] if c['mode']=='full')
assert full['one_native_bidi_stream'] and full['app_frames']==456 and full['exact_actual_requests_match'] and full['independent_protoc_and_source_hashes_match']
assert full['events']==events and full['producer_rc']==0 and full['consumer_rc']==0
# Actual native network receipt and full source-plan fields independently
# checked. Prior two actual captures are an exact comparison, never source
# of this joint capture fixture.
older1=json.load(open(B/'ACTUAL-PRUNING-BUNDLE.json'));older2=json.load(open(I/'ACTUAL-ARCHIVE-IBD.json'))
fields=['direction','field','request_id','response_id','wire_bytes','wire_sha256','wire_hex']
for x,y,e in zip(events,older1['events']+older2['events'],expected['app_events']):
    assert all(x[k]==y[k]for k in fields)
    assert all(x[k]==v for k,v in e.items())
    w=hx(x['wire_hex']);assert len(w)==x['wire_bytes'] and sha(w).hex()==x['wire_sha256']
assert [x['field']for x in events if x['direction']=='send']==[48,40,44,53,53,53,53,53,45,42,42,42,42,42,58,58]
b=b'KBCIBD01'+b''.join(hx(pins[k])for k in ['source_pin','trust_plan_pin','ordinary_source_pin','ordinary_metadata_pin','bundle_pin','ordinary_plan_pin','point_pin','high_pin'])+le(456)
b+=b''.join(bytes([int(e['direction']=='recv')])+le(e['wire_bytes'])+hx(e['wire_sha256'])for e in events)
assert sha(b).hex()==pins['whole_pin']
proof=events[1:257]
assert all(e['direction']=='recv'for e in proof)and [e['field']for e in proof]==[64]*255+[65]
x=b'KBCPWF01'+hx(pins['source_pin'])+hx(pins['descriptor_pin'])+hx(pins['point_pin'])+le(91)+le(255)+le(256)
x+=b''.join(le(e['wire_bytes'])+hx(e['wire_hex'])for e in proof)
assert sha(x).hex()==pins['proof_pin']
trusted=events[257:314];assert len(trusted)==57 and trusted[0]['field']==40 and trusted[-1]['field']==37
v=b'KBATRW01'+le(57)+b''.join(bytes([int(e['direction']=='recv')])+le(e['wire_bytes'])+hx(e['wire_hex'])for e in trusted)
trusted_pin=sha(v).hex()
assert trusted_pin=='56953df40c7cd028a393ef45532b43dd2ba3991c38629dd8d02ec5468af8f5f9'
utxo=events[314:317];assert [e['field']for e in utxo]==[44,25,34]
ordinary=events[317:];hr=[e for e in ordinary if e['direction']=='recv'and e['field']==41]
assert len(hr)==5 and len([e for e in ordinary if e['direction']=='recv'and e['field']==57])==115
ibd_pin=sha(b'KBRGIBD1'+le(5)+b''.join(le(e['wire_bytes'])+hx(e['wire_hex'])for e in hr)).hex()
assert ibd_pin=='e37d77c565d3e041e2a4e0a0adb57d38ac526c9639385b7ef6f2de069daa8279'
observed=b'KBRCAP01'+le(456)+b''.join(bytes([int(e['direction']=='recv')])+le(e['wire_bytes'])+hx(e['wire_hex'])for e in events)
gd=json.load(open(P/'archive-retained-ghostdag-context/source-receipt.json'))
doc=dict(scope='Actual same isolated native full 456-event archive transport, directly received compact proof roster to retained GHOSTDAG; archival skip-PoW only',
 actual_capture_sha256=sha(raw).hex(),actual_capture_binary_sha256=sha(observed).hex(),actual_capture_binary_bytes=len(observed),
 actual_native_receipt_sha256=sha((N/'VERIFICATION.json').read_bytes()).hex(),source_pins=pins,
 prior_pruning_actual_sha256=sha((B/'ACTUAL-PRUNING-BUNDLE.json').read_bytes()).hex(),
 prior_ordinary_actual_sha256=sha((I/'ACTUAL-ARCHIVE-IBD.json').read_bytes()).hex(),
 proof_frames=len(proof),proof_refs=471,proof_unique=175,trusted_events=len(trusted),trusted_pin=trusted_pin,
 utxo_events=len(utxo),actual_point_utxo_rows=198,ordinary_events=len(ordinary),ordinary_headers=115,ordinary_bodies=115,ibd_headers_pin=ibd_pin,
 all_app_events=456,phase_sizes=[257,57,3,139],send_events=16,recv_events=440,
 baseline_seed=gd['baseline']['initial_digest'],baseline_gd=gd['baseline']['result_digest'],
 supplement_seed=gd['supplement']['initial_digest'],supplement_gd=gd['supplement']['result_digest'],
 reference_supplement_rows=134,baseline_gd_rows=109,baseline_daa_rows=109,baseline_pmt_rows=0,first_numeric_blocker=211,
 supplemented_gd_rows=109,supplemented_daa_rows=109,supplemented_pmt_rows=109,
 dependencies={str(p.relative_to(P)):sha(p.read_bytes()).hex()for p in [N/'stage.py',N/'SOURCE-SHA256.txt',N/'STAGED-SHA256.txt',N/'common/complete.blood',P/'archive-compact-pruning-proof-wire/compact.blood',P/'archive-pruning-proof-descriptor-builder/builder.blood',P/'archive-retained-header-context/retained.blood',P/'archive-observed-trusted-retained-context/observed.blood',P/'archive-retained-ghostdag-context/ghostdag.blood',P/'archive-retained-ghostdag-context/source-receipt.json']})
def emit(path,s):
    if o.write:path.write_text(s)
    else:assert path.read_text()==s,path
s='namespace kaspa.archive_received_layout\n'
for k,v in [('whole',pins['whole_pin']),('trusted',trusted_pin),('ibd',ibd_pin)]:
    s+=f'priv fn expected_{k}_pin()->Vec<u8>{{['+','.join(map(str,hx(v)))+']}\n'
emit(H/'joint_expected.blood',s)
emit(H/'source-receipt.json',json.dumps(doc,indent=2)+'\n')
print(json.dumps(doc,indent=2),flush=True)
if o.emit:
    o.emit.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(N/'generate.py'),'--emit',str(o.emit)],check=True,timeout=900)
    (o.emit/'observed.bin').write_bytes(observed)
    (o.emit/'observed_expected.blood').write_text('namespace kaspa.archive_received_layout\npriv fn expected_observed_binary()->Vec<u8>{['+','.join(map(str,sha(observed)))+']}\n')

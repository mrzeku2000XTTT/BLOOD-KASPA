#!/usr/bin/env python3
"""Independent actual combined-capture and two physical-store byte oracle.

No replacement raw response data is generated. Original separate transport
receipts serve only as an independent equality oracle for the new actual
456-event same-stream capture and existing durable-state formats.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda x:hashlib.sha256(x).hexdigest()
le=lambda n,b=8:int(n).to_bytes(b,'little')
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def collect(capture,fixture,parser):
    raw=[]
    assert len(capture)==len(fixture)
    for i,(a,e) in enumerate(zip(capture,fixture)):
        w=bytes.fromhex(a['wire_hex']);f,ri,rs,_=parser(w)
        h=sha(w);d=a['direction']
        assert d in ('send','recv')
        assert (f,ri,rs,d,h,len(w))==(e['field'],e['request_id'],e['response_id'],e['direction'],e['wire_sha256'],e['wire_bytes']),i
        assert (f,ri,rs)==(a['field'],a['request_id'],a['response_id']),i
        assert h==a.get('wire_sha256',a.get('sha256')) and len(w)==a.get('wire_bytes',a.get('bytes')),i
        raw.append((0 if d=='send' else 1,w))
    return raw
def frame(events):
    return b''.join(bytes([d])+le(len(w),4)+w for d,w in events)
def build(capture):
    # Reuse prior verified independent physical disk serializers. Actual raw
    # bytes are newly extracted from the combined capture, never old captures.
    bd=load('prior_bundle_disk_oracle',P/'archive-pruning-bundle-durable/oracle.py')
    sd=load('prior_state_disk_oracle',P/'archive-ibd-durable-state/oracle.py')
    op=load('prior_ordinary_capture_oracle',P/'archive-ibd-proof-backed-replay/pack_transcript.py')
    oldb=P/'archive-pruning-bundle-loopback/ACTUAL-PRUNING-BUNDLE.json'
    oldo=P/'archive-ibd-witness-loopback/ACTUAL-ARCHIVE-IBD.json'
    b,bo,expected_stages,_=bd.build(oldb)
    s,so=sd.build();old_ordinary,old_events,old_receipt=op.pack(oldo)
    assert json.loads((P/'archive-pruning-bundle-durable/oracle.json').read_text())==b
    assert json.loads((P/'archive-ibd-durable-state/oracle.json').read_text())==s
    bfix=json.loads((oldb.parent/'FIXTURES.json').read_text());ofix=json.loads((oldo.parent/'FIXTURES.json').read_text())
    cap=json.loads(capture.read_text());events=cap['events']
    assert cap['current_admission'] is False and cap['pmt_complete'] is False and cap['full_consensus_validation'] is False and cap['state_applied'] is False
    assert cap['actual_source_and_requests_verified'] is True and cap['point']==206 and cap['high']==320 and cap['route']==91 and cap['body_route']==77
    assert cap.get('protocol')==11 and cap.get('one_native_bidi_stream') is True
    nfix=P/'archive-complete-ibd-loopback/FIXTURES.json';nf=json.loads(nfix.read_text());pins=nf['pins']
    transport_receipt=nfix.parent/'VERIFICATION.json';tr=json.loads(transport_receipt.read_text())
    assert tr['actual_capture_sha256']==sha(capture.read_bytes()) and tr['fixtures_sha256']==sha(nfix.read_bytes()) and tr['public_network'] is False and tr['current_admission'] is False
    assert tr['isolation']['pid_namespace_init']==1 and tr['isolation']['reverified_after_children'] is True
    full=[x for x in tr['cases']if x['mode']=='full'];assert len(full)==1;full=full[0]
    assert full['events']==events and full['producer_pid']!=full['consumer_pid'] and full['producer_rc']==full['consumer_rc']==0 and full['matched_pong'] is True and full['one_native_bidi_stream'] is True and full['exact_actual_requests_match'] is True and full['independent_protoc_and_source_hashes_match'] is True
    assert full['current_admission'] is False and full['state_applied'] is False
    assert cap.get('pins')==pins and nf['app_frames']==456 and nf['pruning_app_events']==317 and nf['ordinary_app_events']==139
    assert len(events)==456 and len(bfix['app_events'])==317 and len(ofix['app_frames'])==139
    first=collect(events[:317],bfix['app_events'],bd.envelope)
    last=collect(events[317:],ofix['app_frames'],op.outer)
    assert collect(events,nf['app_events'],bd.envelope)==first+last
    prefix=b'KBCIBD01'+b''.join(bytes.fromhex(pins[k])for k in ('source_pin','trust_plan_pin','ordinary_source_pin','ordinary_metadata_pin','bundle_pin','ordinary_plan_pin','point_pin','high_pin'))+le(456)
    transport_pin=sha(prefix+b''.join(bytes([direction])+le(len(w))+bytes.fromhex(sha(w))for direction,w in first+last))
    assert transport_pin==pins['whole_pin']=='1b36b3e3dcb772ef16afc367994d90261180fdcdd17041b73b3102a8d72c8249'
    oldb_events=json.loads(oldb.read_text())['events']
    assert first==[(0 if e['direction']=='send' else 1,bytes.fromhex(e['wire_hex']))for e in oldb_events]
    assert last==[(0 if d=='send' else 1,w)for d,f,ri,rs,w,pay in old_events]
    stages=[bd.event_blob(1,first[:257]),bd.event_blob(2,first[257:314]),bd.event_blob(3,first[314:])]
    assert stages==expected_stages
    ordinary=b'KBATRN01'+le(11,2)+le(77,4)+le(len(last),4)+frame(last)
    assert ordinary==old_ordinary and sha(ordinary)==s['transcript_pin']
    combined=b'KBAWHO01'+le(len(first)+len(last),4)+frame(first+last)
    assert sha(combined)=='52ccba6f950f16f8afd91b7a57f4d39faf1c4354e1c7f596b2355cf9a3350e3a'
    # Exact physical state expected from original public source, not the
    # unified CLI report. Source oracles checked original MuHash independently.
    bg=b['generations'];sg=s['generations']
    proofs={n:bo[n]for n in ['manifest-'+bg[j]['digest']for j in range(4)]}
    proofs.update({n:bo[n]for n in ['stage-'+z for z in b['stage_digests']]});proofs['active']=bd.pointer(bg[3]['digest'])
    def state(rev):
        files={}
        for j in range(rev+1):
            names=sg[j]['objects']+['manifest-'+sg[j]['digest']]
            files.update({n:so[n]for n in names})
        files['active.manifest']=so['manifest-'+sg[rev]['digest']]
        return files
    states=[state(i)for i in range(3)]
    prior=P/'archive-pruning-ibd-end-to-end/VERIFICATION.json'
    joined=json.loads(prior.read_text())
    gp=P/'archive-retained-ghostdag-context/source-receipt.json';gd=json.loads(gp.read_text());base=gd['baseline'];sup=gd['supplement']
    assert gd['source']==b['anchor']['source'] and gd['ibd_capture_sha']==old_receipt['actual_transport_receipt_sha256']
    assert gd['observed_header_count']==115 and base['matched_gd']==sup['matched_gd']==109 and base['pmt_complete']==0 and sup['pmt_complete']==109
    prior_ident=joined['receipt']['identity'];whole=sha(combined)
    join_ident=sha(b'KBAWHOJ1'+b''.join(bytes.fromhex(x)for x in (prior_ident,whole,gd['ibd_header_pin'],base['result_digest'],sup['result_digest'])))
    unified=dict(joined['receipt'],identity=join_ident,priorJoinedIdentity=prior_ident,wholePin=whole,wholeEvents=456,wholeRawBytes=sum(len(w)for _,w in first+last),
      gdHeaderPin=gd['ibd_header_pin'],gdBaselineDigest=base['result_digest'],gdSupplementedDigest=sup['result_digest'],gdBaselineSeed=base['initial_digest'],gdSupplementedSeed=sup['initial_digest'],
      gdBaselineRows=base['matched_gd'],gdBaselineDaa=base['daa_complete'],gdBaselinePmt=base['pmt_complete'],gdBaselineHigher=base['higher'],
      gdSupplementedRows=sup['matched_gd'],gdSupplementedDaa=sup['daa_complete'],gdSupplementedPmt=sup['pmt_complete'],gdSupplementedHigher=sup['higher'],
      gdBaselineBlock=joined['receipt']['minimalBlocked'],gdSupplementComplete=True,gdConsensusStatusIssued=False)
    assert joined['receipt']['proofGeneration']==bg[3]['digest'] and joined['forward_state']['digest']==sg[1]['digest'] and joined['inverse_state']['digest']==sg[2]['digest']
    # Capture-specific negatives are derived only in separate local copies.
    # Full framing unchanged except for exact wrong point in outgoing UTXO
    # request, and a single ordinary-body response byte. Neither can be
    # accepted as the original independently pinned combined transcript.
    d,q=first[314];assert d==0 and q.endswith(bytes.fromhex(b['anchor']['point']))
    wp=first[:314]+[(0,q[:-32]+bytes([1])*32)]+first[315:]+last
    wrong_point=b'KBAWHO01'+le(len(wp),4)+frame(wp)
    bad=bytearray(combined);bad[-1]^=1
    inputs={str(x.relative_to(P)):sha(x.read_bytes())for x in [oldb,oldo,oldb.parent/'FIXTURES.json',oldo.parent/'FIXTURES.json',nfix,transport_receipt,
        P/'archive-pruning-bundle-durable/oracle.json',P/'archive-ibd-durable-state/oracle.json',prior,gp]}
    summary=dict(scope='exact new actual same-native-stream archival proof/trusted/UTXO/ordinary IBD, no current admission',
         actual_capture_sha256=sha(capture.read_bytes()),actual_same_stream_transport_pin=transport_pin,source_prior_sha256=inputs,combined_format='KBAWHO01',combined_sha256=sha(combined),combined_bytes=len(combined),
         events=len(events),proof_events=len(first),ordinary_events=len(last),actual_raw_wire_bytes=sum(len(w)for _,w in first+last),
         original_bundle_pin=bg[3]['transcriptPin'],original_ordinary_pin=sha(ordinary),expected_complete_proof_digest=bg[3]['digest'],expected_phase2_proof_digest=bg[2]['digest'],
         stage_digests=b['stage_digests'],stage_lengths=b['stage_lengths'],stage_counts=b['stage_counts'],source_pin=b['anchor']['source'],
         trust_plan_pin=b['anchor']['trustPlan'],local_pin=s['local_pin'],prior_complete_receipt=joined['receipt'],unified_receipt=unified,state_generations=sg,
         proof_files={n:sha(z)for n,z in sorted(proofs.items())},state_files=[{n:sha(z)for n,z in sorted(f.items())}for f in states],
         wrong_point_negative_sha256=sha(wrong_point),wrong_ordinary_byte_negative_sha256=sha(bad),
         current_admission_allowed=False,active_current_state_write_allowed=False)
    return summary,combined,proofs,states,wrong_point,bytes(bad)
def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--emit',type=Path);p.add_argument('--check',action='store_true');a=p.parse_args()
    d,b,_,_,wrong,bad=build(a.capture);j=json.dumps(d,indent=2,sort_keys=True)+'\n'
    if a.check:assert (H/'oracle.json').read_text()==j
    else:(H/'oracle.json').write_text(j)
    if a.emit:
        a.emit.mkdir(parents=True,exist_ok=False);(a.emit/'actual-combined.bin').write_bytes(b);(a.emit/'wrong-point.bin').write_bytes(wrong);(a.emit/'wrong-body.bin').write_bytes(bad)
    print('actual one-stream independently matched:',d['events'],d['combined_sha256'],d['combined_bytes'])
if __name__=='__main__':main()

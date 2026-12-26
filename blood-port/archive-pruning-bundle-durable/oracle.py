#!/usr/bin/env python3
"""Independent disk/event byte oracle using actual native capture only.

Raw remote envelopes must be supplied by the separate isolated same-stream
native receiver; never reconstruct missing or substitute expected producer
payloads. FIXTURES.json is an independent hash/field/length oracle only.
"""
from pathlib import Path
import argparse,hashlib,json,struct

H=Path(__file__).resolve().parent
N=H.parent/'archive-pruning-bundle-loopback'
sha=lambda b:hashlib.sha256(b).hexdigest()
digest=lambda b:hashlib.sha256(b).digest()
le=lambda n,l=8:n.to_bytes(l,'little')
hx=bytes.fromhex
ZERO=bytes(32)
COUNTS=[257,57,3]
def envelope(b):
    p=0;seen=set();field=None;body=None;req=resp=0
    def var():
        nonlocal p
        x=0
        for i in range(10):
            assert p<len(b);c=b[p];p+=1;x|=(c&127)<<(7*i)
            if c<128:
                assert i==0 or c!=0
                return x
        raise ValueError('bad varint')
    while p<len(b):
        k=var();f,w=k>>3,k&7
        assert f not in seen;seen.add(f)
        if w==2:
            assert field is None;field=f;n=var();assert p+n<=len(b)
            body=b[p:p+n];p+=n
        elif w==0 and f in (101,102):
            n=var();assert 0<n<=0xffffffff
            if f==101:resp=n
            else:req=n
        else:raise ValueError('bad envelope')
    assert field is not None and body is not None
    return field,req,resp,body
def event_blob(stage,events):
    assert len(events)==COUNTS[stage-1]
    raw=b'KBPABEV1'+bytes([stage])+le(len(events),2)
    for direction,w in events:
        assert direction in (0,1) and 0<len(w)<=262144
        raw+=bytes([direction])+le(len(w),4)+w
    raw+=digest(raw);assert len(raw)<=8388608
    return raw
def pointer(pin):
    b=b'KBPABP01'+hx(pin);return b+digest(b)
def build(capture):
    fixture=json.loads((N/'FIXTURES.json').read_text())
    fs=fixture['pins']
    cap=json.loads(capture.read_text())
    assert cap['current_admission'] is False and cap['pmt_complete'] is False
    assert cap.get('protocol',11)==11 and cap.get('point',206)==206
    expected=fixture['app_events'];actual=cap['events']
    assert len(actual)==len(expected)==317
    events=[]
    transcript=b'KBPBUN01'+hx(fs['source_pin'])+hx(fs['trust_plan_pin'])+hx(fs['point_pin'])+le(317)
    for i,(a,want) in enumerate(zip(actual,expected)):
        direction=0 if a['direction']=='send' else 1
        assert a['direction'] in ('recv','send')
        raw=hx(a['wire_hex']);h=sha(raw);f,req,resp,_=envelope(raw)
        assert (a['field'],a['request_id'],a['response_id'])==(f,req,resp)
        assert a.get('sha256',a.get('wire_sha256'))==h and a.get('bytes',a.get('wire_bytes'))==len(raw)
        assert (want['field'],want['request_id'],want['response_id'],want['direction'],want['wire_sha256'],want['wire_bytes'])==(f,req,resp,a['direction'],h,len(raw)),i
        events.append((direction,raw));transcript+=bytes([direction])+le(len(raw))+hx(h)
    assert sha(transcript)==fs['bundle_pin']
    assert envelope(events[0][1])[:3]==(48,91,0)
    assert all(envelope(raw)[:3]==(64,0,91) for _,raw in events[1:256])
    assert envelope(events[256][1])==(65,0,91,b'')
    assert envelope(events[257][1])==(40,0,0,b'')
    assert envelope(events[313][1])==(37,0,0,b'')
    assert envelope(events[314][1])[:3]==(44,0,0)
    assert envelope(events[315][1])[:3]==(25,0,0) and sha(envelope(events[315][1])[3])==fs['utxo_chunk_pin']
    assert envelope(events[316][1])==(34,0,0,b'')
    assert events[314][1].endswith(hx(fs['point_pin']))
    # Cross-check the previously captured, independently observed trusted stream
    # (the new native same-stream transfer must still provide its own bytes).
    old=json.loads((H.parent/'archive-trusted-witness-loopback/ACTUAL-TRUSTED.json').read_text())['events']
    assert len(old)==57
    assert [(a['direction'],hx(a['wire_hex']))for a in old]==[('send' if d==0 else 'recv',r)for d,r in events[257:314]]
    stages=[];start=0
    for i,num in enumerate(COUNTS,1):
        stages.append(event_blob(i,events[start:start+num]));start+=num
    refs=[(sha(s),len(s),n)for s,n in zip(stages,COUNTS)]
    binding={'source':fs['source_pin'],'trustPlan':fs['trust_plan_pin'],'point':fs['point_pin'],'root':fs['root_pin'],'descriptor':fs['descriptor_pin'],'sequence':fs['sequence_pin'],'cover':fs['cover_pin'],'compactWire':fs['proof_pin']}
    reports=[];objects={};prev=ZERO
    for n,b in enumerate(stages):objects['stage-'+refs[n][0]]=b
    # Full proof publication, rollback one stage, append exact original stage.
    for rev,phase in enumerate((0,1,2,3,2,3)):
        raw=b'KBPABM01'+le(rev)+bytes([phase])+prev+b''.join(hx(x) for x in binding.values())
        raw+=b''.join(hx(pin)+le(length,4)+le(count,2) for pin,length,count in refs[:phase])+bytes(38*(3-phase))+b'\x01\x00'
        assert len(raw)==421;raw+=digest(raw);assert len(raw)==453
        pin=sha(raw);objects['manifest-'+pin]=raw
        reports.append(dict(scope='archival skip-PoW evidence only',revision=rev,phase=phase,digest=pin,previous=prev.hex(),**binding,
             stageDigests=[x[0]for x in refs[:phase]],stageLengths=[x[1]for x in refs[:phase]],stageCounts=[x[2]for x in refs[:phase]],pointerBound=True,
             transcriptPin=fs['bundle_pin'] if phase==3 else ZERO.hex(),stateDigest=fs['state_pin'] if phase==3 else ZERO.hex(),
             proofComplete=phase>=1,trustedComplete=phase>=2,utxoComplete=phase==3,archivedRows=198 if phase==3 else 0,
             archivalOnly=True,currentAdmissionAllowed=False,activeCurrentStateWriteAllowed=False))
        prev=hx(pin)
    # Wrong original point request is semantically well-framed, valid checksum
    # and different point; use only as an explicit local negative control.
    q=events[314][1];assert q.endswith(hx(fs['point_pin']))
    wrong=event_blob(3,[(0,q[:-32]+bytes([1])*32),events[315],events[316]])
    summary=dict(scope='actual same-stream archival proof / trusted / UTXO captured witness; no current adoption',actual_capture_sha256=sha(capture.read_bytes()),
         independent_fixture_sha256=sha((N/'FIXTURES.json').read_bytes()),prior_actual_trusted_capture_sha256=sha((H.parent/'archive-trusted-witness-loopback/ACTUAL-TRUSTED.json').read_bytes()),
         event_count=len(events),directions=[sum(d==k for d,_ in events)for k in (0,1)],anchor=binding,stage_counts=COUNTS,stage_lengths=[len(s)for s in stages],
         stage_digests=[sha(s)for s in stages],actual_raw_wire_bytes=sum(len(w)for _,w in events),wrong_point_negative_sha256=sha(wrong),
         manifest_bytes=453,pointer_bytes=72,generations=reports,objects={n:sha(b)for n,b in sorted(objects.items())})
    return summary,objects,stages,wrong
def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--emit',type=Path);p.add_argument('--check',action='store_true');a=p.parse_args()
    obs,obj,stages,wrong=build(a.capture)
    s=json.dumps(obs,indent=2,sort_keys=True)+'\n'
    if a.check:assert (H/'oracle.json').read_text()==s
    else:(H/'oracle.json').write_text(s)
    if a.emit:
        a.emit.mkdir(parents=True)
        for i,b in enumerate(stages,1):(a.emit/f'stage{i}.bin').write_bytes(b)
        (a.emit/'wrong-point.bin').write_bytes(wrong)
    print('Independent actual capture disk oracle:',[(r['phase'],r['digest'])for r in obs['generations']],flush=True)
if __name__=='__main__':main()

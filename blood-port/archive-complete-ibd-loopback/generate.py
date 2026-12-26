#!/usr/bin/env python3
"""Exact same-stream original Custom450 archive proof+trusted+UTXO+ordinary IBD source oracle."""
from pathlib import Path
import argparse,sys,subprocess,hashlib,json,shutil
D=Path(__file__).resolve().parent;P=D.parent
sys.dont_write_bytecode=True
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path,required=True);o=a.parse_args();o.emit.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).digest();le=lambda n:int(n).to_bytes(8,'little')
B=P/'archive-pruning-bundle-loopback';I=P/'archive-ibd-witness-loopback'
for k,p,capture,n,expected in [('bundle',B,'ACTUAL-PRUNING-BUNDLE.json',317,'67438b50d44892e614fa4be9e4dbf049041e890e49cc915f377f6c1df66aa1a5'),('ordinary',I,'ACTUAL-ARCHIVE-IBD.json',139,'3e5280881371b4432bbdd643cdaaf43d94f470595d72fb7dc644120ae1749502')]:
    raw=(p/capture).read_bytes();assert sha(raw).hex()==expected
    j=json.loads(raw);f=json.loads((p/'FIXTURES.json').read_text());events=j['events'];expected_events=f['app_events'] if k=='bundle' else f['app_frames'];assert len(events)==len(expected_events)==n and j['protocol']==11 and j['current_admission']==False
    for x,e in zip(events,expected_events):
        assert all(x[q]==v for q,v in e.items()) and sha(bytes.fromhex(x['wire_hex'])).hex()==x['wire_sha256'] and len(bytes.fromhex(x['wire_hex']))==x['wire_bytes']
    if k=='bundle':bundle,fb=j,f
    else:ordinary,fi=j,f
    subprocess.run([sys.executable,str(p/'generate.py'),'--emit',str(o.emit/k)],check=True,timeout=600)
for k in ('bundle','ordinary'):
    for f in (o.emit/k).iterdir():assert f.is_file();shutil.move(f,o.emit/f.name)
    (o.emit/k).rmdir()
A=(o.emit/'archive.bin').read_bytes();H=(o.emit/'headers.bin').read_bytes();M=(o.emit/'metadata.bin').read_bytes();T=(o.emit/'plan.bin').read_bytes()
assert A[:8]==b'KBSPS001' and int.from_bytes(A[8:16],'little')==3056 and H[:8]==b'KBAIBH01' and int.from_bytes(H[8:16],'little')==1200
assert sha(A).hex()==fb['pins']['source_pin'] and sha(T).hex()==fb['pins']['trust_plan_pin'] and sha(H).hex()==fi['source_sha256'] and sha(M).hex()==fi['metadata_sha256']
# Confirm entire original ordinary source equals same immutable original canonical
# prefix of archive proof source, independently of two earlier producer pins.
a=b=16;points=[]
for i in range(1200):
    assert A[a:a+32]==H[b:b+32]
    size=int.from_bytes(A[a+33:a+37],'little');n=int.from_bytes(H[b+32:b+40],'little')
    assert n==size and A[a+37:a+37+n]==H[b+40:b+40+n]
    if i in (206,320):points.append(A[a:a+32].hex())
    a+=37+n;b+=40+n
assert b==len(H) and points==[fb['pins']['point_pin'],fi['high']] and points[0]==fi['point']
events=bundle['events']+ordinary['events'];assert len(events)==456 and [x['field'] for x in events if x['direction']=='send']==[48,40,44,53,53,53,53,53,45,42,42,42,42,42,58,58]
prefix=b'KBCIBD01'+sha(A)+sha(T)+sha(H)+sha(M)+bytes.fromhex(fb['pins']['bundle_pin'])+bytes.fromhex(fi['plan_pin'])+bytes.fromhex(fi['point'])+bytes.fromhex(fi['high'])+le(len(events))
pin=sha(prefix+b''.join(bytes([0 if e['direction']=='send' else 1])+le(e['wire_bytes'])+bytes.fromhex(e['wire_sha256'])for e in events)).hex()
pins={'source_pin':sha(A).hex(),'trust_plan_pin':sha(T).hex(),'ordinary_source_pin':sha(H).hex(),'ordinary_metadata_pin':sha(M).hex(),'ordinary_authority_pin':fi['authority_pin'],'bundle_pin':fb['pins']['bundle_pin'],'ordinary_plan_pin':fi['plan_pin'],'point_pin':fi['point'],'high_pin':fi['high'],'root_pin':fb['pins']['root_pin'],'sequence_pin':fb['pins']['sequence_pin'],'state_pin':fb['pins']['state_pin'],'descriptor_pin':fb['pins']['descriptor_pin'],'cover_pin':fb['pins']['cover_pin'],'proof_pin':fb['pins']['proof_pin'],'whole_pin':pin}
doc=dict(scope='Original Custom450 archival skip-PoW exact one-stream source plan; no ordinary current adoption',pins=pins,point=206,high=320,pruning_app_events=317,ordinary_app_events=139,app_frames=456,proof_refs=471,proof_unique=175,metadata=77,utxo_rows=198,ordinary_headers=115,ordinary_bodies=115,header_chunks=[24,24,24,24,19],body_batches=[99,16],ordinary_order=fi['header_body_order'],prior_bundle_actual_sha256=sha((B/'ACTUAL-PRUNING-BUNDLE.json').read_bytes()).hex(),prior_ordinary_actual_sha256=sha((I/'ACTUAL-ARCHIVE-IBD.json').read_bytes()).hex(),app_events=[{q:v for q,v in e.items() if q!='wire_hex'} for e in events])
text='namespace kaspa.archive_complete_ibd\n'+''.join(f'priv fn {k}()->Vec<u8>{{{list(bytes.fromhex(v))}}}\n'for k,v in pins.items())
for p,val in [(D/'common/pins.blood',text),(D/'FIXTURES.json',json.dumps(doc,indent=2)+'\n')]:
    if o.write:p.write_text(val)
    else:assert p.read_text()==val
print('same immutable complete 1200-header prefix, independent original317+139 exactly456 expected events, full stream transcript pin',pin,flush=True)

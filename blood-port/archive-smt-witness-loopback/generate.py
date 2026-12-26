"""Independent original reconstructed SMT transport fixture; no traffic."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,shutil
H=Path(__file__).resolve().parent;P=H.parent;SCHEMA=P.parent/'protocol/p2p/proto'
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path);o=a.parse_args()
sha=lambda x:hashlib.sha256(x).digest();hx=bytes.fromhex;le=lambda x:int(x).to_bytes(8,'little')
cap=P/'archive-complete-ibd-loopback/ACTUAL-COMPLETE-IBD.json'
witness=P/'kip21-smt-proof-stream/ACTUAL-ARCHIVE-P206.json'
binding=P/'archive-received-compact-smt-binding/source-receipt.json'
assert sha(cap.read_bytes()).hex()=='93bee72c5d15debdd9caa30d28b53a4cf1ac1be81febdac6211cc4ff5bfa9983'
assert sha(witness.read_bytes()).hex()=='91785ac1c378b3dc4a9e77d0e2d8fec3444e4cc9025dcd9594398e114f52ec0e'
assert sha(binding.read_bytes()).hex()=='739356c8e494908356ed62cedcc47073641e76cc35a0794c97662769c3b3612e'
c=json.load(open(cap));ev=c['events'];q=json.load(open(witness))['case'];b=json.load(open(binding))
assert len(ev)==456 and c['one_native_bidi_stream'] and c['pins']['point_pin']==q['point']==b['point']
source=P/'scalable-pruning-proof-context';subprocess.run([sys.executable,str(source/'materialize.py')],check=True)
data=(source/'archive-source.bin').read_bytes();assert sha(data).hex()==b['source_pin']
def var(n):
 x=bytearray()
 while n>=128:x.append((n&127)|128);n>>=7
 return bytes(x+bytes([n]))
def env(f,p):return var(f*8+2)+var(len(p))+p
def group(frames):return le(len(frames))+b''.join(le(len(x))+x for x in frames)
from_prev=[hx(e['wire_hex'])for e in ev[1:257]+ev[315:317]]
prior=b'KBSMTPC1'+group(from_prev);assert len(from_prev)==258
point=hx(q['point']);req=env(59,b'\x0a\x22\x0a\x20'+point);badreq=env(59,b'\x0a\x22\x0a\x20'+bytes([1])*32)
frames=[env(60,hx(q['metadata'])),env(61,hx(q['chunks'][0]))]
badlane=env(61,hx(q['bad_value']));producer=b'KBSMTS01'+group(frames+[badlane])
assert sha(b'KBRSMT01'+point+group(frames)).hex()==b['smt_wire_pin']
assert sha(b'KBRUTX01'+point+group(from_prev[-2:])).hex()==b['utxo_wire_pin']
assert sha(b'KBCPWF01'+hx(b['source_pin'])+hx(c['pins']['descriptor_pin'])+point+le(91)+le(255)+group(from_prev[:256])).hex()==b['compact_wire_pin']
# Exact pinned official protobuf request plus decode/re-encode all frames.
pro=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert pro
def quote(x):return '"'+''.join('\\%03o'%v for v in x)+'"'
for r,k in [(req,point),(badreq,bytes([1])*32)]:
 assert subprocess.check_output([pro,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=('requestPruningPointSmtState { pruningPointHash { bytes: '+quote(k)+' } }').encode())==r
for r in [req,badreq,*frames,badlane]:
 text=subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=r)
 assert subprocess.check_output([pro,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=text)==r
def event(dir,f,w):return dict(direction=dir,field=f,request_id=0,response_id=0,wire_sha256=sha(w).hex(),wire_bytes=len(w),wire_hex=w.hex())
good=[event('send',59,req),event('recv',60,frames[0]),event('recv',61,frames[1])]
tamper=[good[0],good[1],event('recv',61,badlane)]
wrong=[event('send',59,badreq)]
transcript=sha(b'KBASMTW1'+hx(b['source_pin'])+sha(prior)+point+le(3)+b''.join(bytes([x['direction']=='recv'])+le(x['wire_bytes'])+hx(x['wire_sha256'])for x in good)).hex()
pins={k:b[k]for k in ['source_pin','compact_wire_pin','point','parent','shortcut','sequence','archive_utxo_root','smt_root','smt_wire_pin','utxo_wire_pin','exact_prior_archive_snapshot_pin','selected_chain_digest']}
pins.update(prior_source_pin=sha(prior).hex(),producer_pin=sha(producer).hex(),request_pin=sha(req).hex(),transcript_pin=transcript,actual_prior_capture=sha(cap.read_bytes()).hex(),original_witness=sha(witness.read_bytes()).hex())
doc=dict(scope='Actual isolated native transport fixture for independently reconstructed original archived p206 SMT; not historical peer capture/current state',
 pins=pins,point_row=206,parent_row=203,shortcut_row=3,point_score=204,parent_score=199,shortcut_score=1,finality=200,selected_chain_links=66,
 prior_frames=258,producer_frames=3,actual_utxo_rows=198,smt_lanes=1,smt_samples=1,smt_chunks=1,smt_acks=0,
 events={'full':good,'tamper':tamper,'wrongpoint':wrong},protoc=subprocess.check_output([pro,'--version'],text=True).strip())
s='namespace kaspa.archive_smt_wire\n'
for k,v in pins.items():s+=f'priv fn {k}()->Vec<u8>{{'+str(list(hx(v)))+'}\n'
for k,v in [('expected_request',req),('expected_bad_request',badreq)]:s+=f'pub fn {k}()->Vec<u8>{{'+str(list(v))+'}\n'
def emit(p,t):
 if o.write:p.write_text(t)
 else:assert p.read_text()==t,p
emit(H/'FIXTURES.json',json.dumps(doc,indent=2)+'\n');emit(H/'common/pins.blood',s)
if o.emit:
 o.emit.mkdir(parents=True,exist_ok=True)
 for name,value in [('archive.bin',data),('prior-proof-state.bin',prior),('producer-smt.bin',producer)]:(o.emit/name).write_bytes(value)
 print('exact SMT input binary witnesses',len(data),len(prior),len(producer))
print('actual original p206 prior proof/UTXO, reconstructed metadata/lane full SMT route transcript expected',transcript)

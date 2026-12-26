"""Independent binding of actual received archive proof and snapshot bytes
to earlier exact reconstructed original p206 KIP21 SMT evidence.
No new SMT/sequence crypto or network traffic."""
from pathlib import Path
import argparse,json,hashlib,subprocess,gzip,sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path);o=a.parse_args()
sha=lambda x:hashlib.sha256(x).digest();hx=bytes.fromhex;le=lambda n:int(n).to_bytes(8,'little')
S=P/'scalable-pruning-proof-context';N=P/'archive-complete-ibd-loopback';L=P/'archive-compact-received-retained-layout'
M=P/'current-mls-state-gate';K=P/'kip21-smt-proof-stream'
assert sha((N/'ACTUAL-COMPLETE-IBD.json').read_bytes()).hex()=='93bee72c5d15debdd9caa30d28b53a4cf1ac1be81febdac6211cc4ff5bfa9983'
assert sha((N/'VERIFICATION.json').read_bytes()).hex()=='93963ef9a1d488c7fb8489ce39f2d20b6c0b4bb0a7ab563cc5662098ddb7f519'
assert sha((K/'ACTUAL-ARCHIVE-P206.json').read_bytes()).hex()=='91785ac1c378b3dc4a9e77d0e2d8fec3444e4cc9025dcd9594398e114f52ec0e'
capture=json.load(open(N/'ACTUAL-COMPLETE-IBD.json'));ev=capture['events'];pins=capture['pins'];assert len(ev)==456 and capture['one_native_bidi_stream']
sm=json.load(open(K/'ACTUAL-ARCHIVE-P206.json'));case=sm['case'];q=sm['archived_rows']
prior=json.load(open(M/'source-receipt.json'));layout=json.load(open(L/'source-receipt.json'))
assert layout['source_pins']==pins and layout['actual_capture_sha256']==sha((N/'ACTUAL-COMPLETE-IBD.json').read_bytes()).hex()
assert case['point']==pins['point_pin']==prior['archive_point'] and case['sequence']==pins['sequence_pin']==prior['archive_sequence']
assert q['parent']==203 and q['shortcut']==3 and q['blue_score']==204 and case['finality']==200 and case['count']==1
subprocess.run([sys.executable,str(S/'materialize.py')],check=True)
source=(S/'archive-source.bin').read_bytes();assert sha(source).hex()==pins['source_pin']
src=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert sha(src.read_bytes()).hex()==sm['archive_sha256']
with gzip.open(src,'rt')as f:
 cfg=json.loads(next(f));headers=[json.loads(next(f))['header']for _ in range(207)]
ids=[hx(h['hash'])for h in headers];idx={x:i for i,x in enumerate(ids)}
raw=[];p=16
for i in range(207):
 assert ids[i]==source[p:p+32];n=int.from_bytes(source[p+33:p+37],'little');p+=37
 r=source[p:p+n];p+=n;assert hashlib.blake2b(r,key=b'BlockHash',digest_size=32).digest()==ids[i];raw.append(r)
def selected(j):
 ps=[idx[hx(x)]for x in headers[j]['parentsByLevel'][0]]
 s=max(ps,key=lambda i:(int(headers[i]['blueWork'],16),ids[i]))
 assert s==ps[0]
 return s
parent=selected(206);assert parent==203
j=206;chain=[j];depth=case['finality']
while headers[j]['blueScore']>=headers[206]['blueScore']-depth and j!=0:
 j=selected(j);chain.append(j)
assert j==3 and headers[j]['blueScore']==1 and ids[j].hex()==case['shortcut']
assert ids[parent].hex()==case['parent']
# Independent original schema protoc canonical header encoding.
hp=runpy.run_path(str(P/'peer-header-transport/verify_headers.py'),run_name='received_archive_smt')
proto='/usr/bin/vtkprotoc-pv5.13';schema=R/'protocol/p2p/proto'
def hwire(i):
 return subprocess.check_output([proto,f'-I{schema}','--encode=protowire.BlockHeader','p2p.proto'],input=hp['header_text'](hp['parse_preimage'](raw[i])).encode('ascii'))
pw,parw,qw=(hwire(i)for i in (206,203,3))
assert [x.hex()for x in [pw,parw,qw]]==[case[k]for k in ['point_wire','parent_wire','shortcut_wire']]
def fields(b):
 p=0;out=[]
 def var():
  nonlocal p
  n=0
  for j in range(10):
   assert p<len(b);v=b[p];p+=1;n|=(v&127)<<(7*j)
   if v<128:return n
  raise ValueError
 while p<len(b):
  k=var();n=var();typ=k&7
  if typ==2:
   assert n<=len(b)-p;v=b[p:p+n];p+=n
  else:assert typ==0;v=n
  out.append((k>>3,v))
 return out
# Directly inspect actually received compact wire, independently of local
# descriptor: selected parent is present; true shortcut is absent.
proof=ev[1:256];pool=set();refs=0
for x in proof:
 outer=dict(fields(hx(x['wire_hex'])));assert outer[101]==91
 chunk=fields(outer[64]);hs=[v for k,v in chunk if k==1];refs+=len(hs);pool.update(hs)
assert refs==471 and len(pool)==175 and pw in pool and parw in pool and qw not in pool
def var(x):
 b=bytearray()
 while x>=128:b.append((x&127)|128);x>>=7
 return bytes(b+bytes([x]))
def envelope(f,b):return var(f*8+2)+var(len(b))+b
smt=[envelope(60,hx(case['metadata']))]+[envelope(61,hx(c))for c in case['chunks']]
utxo=[hx(ev[i]['wire_hex'])for i in (315,316)]
assert [ev[i]['field']for i in (315,316)]==[25,34]
def group(rows):return le(len(rows))+b''.join(le(len(r))+r for r in rows)
snapshot_pin=sha(b'KBASW001'+group([pw,parw,qw])+group(utxo)+group(smt)).hex()
assert snapshot_pin==prior['archive_snapshot_pin']=='4e5b1b97a409d1f9450e1547274a88316d84183919ec8bbd70d70c6a3644f889'
smt_pin=sha(b'KBRSMT01'+hx(pins['point_pin'])+group(smt)).hex()
utxo_pin=sha(b'KBRUTX01'+hx(pins['point_pin'])+group(utxo)).hex()
doc=dict(scope='Actual same isolated archive received compact proof and UTXO wire, linked to prior independently reconstructed original p206 KIP21 SMT, not actual received SMT or current admission',
 source_pin=pins['source_pin'],transcript_pin=pins['whole_pin'],compact_wire_pin=pins['proof_pin'],point=pins['point_pin'],point_row=206,point_score=204,
 parent=case['parent'],parent_row=203,parent_score=headers[203]['blueScore'],shortcut=case['shortcut'],shortcut_row=3,shortcut_score=headers[3]['blueScore'],
 finality=200,shortcut_threshold=3,selected_chain_links=len(chain)-1,selected_chain_digest=sha(b''.join(le(i)for i in chain)).hex(),
 compact_point_present=True,compact_parent_present=True,compact_shortcut_present=False,
 sequence=case['sequence'],archive_utxo_root=pins['root_pin'],archive_utxo_rows=198,actual_utxo_state_digest=pins['state_pin'],
 smt_root=case['root'],smt_lanes=case['count'],smt_frames=len(smt),actual_utxo_frames=len(utxo),smt_wire_pin=smt_pin,utxo_wire_pin=utxo_pin,
 exact_prior_archive_snapshot_pin=snapshot_pin,actual_capture_sha256=sha((N/'ACTUAL-COMPLETE-IBD.json').read_bytes()).hex(),
 original_smt_witness_sha256=sha((K/'ACTUAL-ARCHIVE-P206.json').read_bytes()).hex(),prior_snapshot_receipt_sha256=sha((M/'source-receipt.json').read_bytes()).hex(),
 received_layout_receipt_sha256=sha((L/'source-receipt.json').read_bytes()).hex(),compact_shortcut_support='complete original retained ancestry supplement only',smt_peer_capture=False,
 dependencies={str(p.relative_to(P)):sha(p.read_bytes()).hex()for p in [M/'state_gate.blood',K/'core/smt.blood',P/'peer-pruning-wire-sync/core/wire.blood',L/'layout.blood',L/'joint.blood',L/'run_tests.py',S/'context.blood',S/'apply.blood',P/'archive-compact-pruning-proof-wire/compact.blood',P/'sequence-commit/primitive.blood',P/'sequence-commit/short_hash.blood',P/'sequence-commit/tags.blood']})
def emit(path,t):
 if o.write:path.write_text(t)
 else:assert path.read_text()==t,path
s='namespace kaspa.scalable_proof\n'
for k,v in [('smt_pin',smt_pin),('utxo_pin',utxo_pin),('snapshot_pin',snapshot_pin),('point',pins['point_pin']),('parent',case['parent']),('shortcut',case['shortcut']),('seq',case['sequence']),('root',pins['root_pin']),('smt_root',case['root']),('chain',doc['selected_chain_digest'])]:
 s+=f'priv fn received_smt_expected_{k}()->Vec<u8>{{['+','.join(map(str,hx(v)))+']}\n'
emit(H/'expected.blood',s)
emit(H/'source-receipt.json',json.dumps(doc,indent=2)+'\n')
print(json.dumps(doc,indent=2),flush=True)
if o.emit:
 assert o.emit.is_dir()
 # Use exact actual captured source partition and prior source plans,
 # no SMT traffic and no original state replay.
 subprocess.run([sys.executable,str(L/'generate.py'),'--emit',str(o.emit)],check=True,timeout=900)
 f='namespace kaspa.archive_received_smt\n'
 def vv(x):return '['+','.join(map(str,x))+']'
 f+='priv fn smt_frames()->Vec<Vec<u8>>{['+','.join(map(vv,smt))+']}\n'
 f+='priv fn smt_expected_pin()->Vec<u8>{'+vv(hx(smt_pin))+'}\n'
 f+='priv fn expected_full_transcript()->Vec<u8>{'+vv(hx(pins['whole_pin']))+'}\n'
 f+='priv fn src_pin()->Vec<u8>{'+vv(hx(pins['source_pin']))+'}\n'
 f+='priv fn original_point_wire()->Vec<u8>{'+vv(pw)+'}\n'
 f+='priv fn original_parent_wire()->Vec<u8>{'+vv(parw)+'}\n'
 f+='priv fn original_shortcut_wire()->Vec<u8>{'+vv(qw)+'}\n'
 (o.emit/'smt_fixture.blood').write_text(f)

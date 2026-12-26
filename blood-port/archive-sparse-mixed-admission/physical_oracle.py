#!/usr/bin/env python3
"""Independent mixed source identity + original scope7 physical handoff.
Reuse original typed shard/map byte codecs, not prior actual receipt/capture."""
from pathlib import Path
import hashlib,json,runpy,struct,sys
D=Path(__file__).resolve().parent;P=D.parent;A=P/'archive-dynamic-admission';J=P/'archive-dynamic-joint-replay';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda b:hashlib.sha256(b).digest();hx=bytes.fromhex;le=lambda n:n.to_bytes(8,'little')
def identities(recorded,route):
 d=json.loads((A/'FIXTURES.json').read_text());r=sha(b'KBDMRC01'+b''.join(hx(v)for v in (d['local_prefix_pin'],recorded,d['graph_pin'],d['body_pin'],route))+b''.join(le(n)for n in (11,97,216,15)))
 m=sha(b'KBDMIX01'+b''.join(hx(v)for v in (d['identity'],r,recorded,route)))
 source=sha(b'KBDMSRC1'+b''.join(hx(v)for v in (d['local_prefix_pin'],d['supplement_sha256'],d['graph_pin'],d['body_pin'],d['identity'],m,r,recorded,route)))
 return dict(original_identity=d['identity'],source_receipt=r,mixed_identity=m,source_pin=source,recorded_pin=recorded,route_pin=route)
def build(recorded,route):
 z=identities(recorded,route);f=J/'oracle.py';s=f.read_text();s=s[:s.index("if __name__=='__main__':")]
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
 rep('def build():','def build(identity,source_pin):')
 rep(";body_receipt=json.loads((P/'archive-dynamic-admission/VERIFICATION.json').read_text());assert body_receipt['archival_state_verified'] and body_receipt['archive_checkpoint']==d",'')
 rep("source=h(b'KBDJSRC1'+b''.join(hx(d[k])for k in ('local_prefix_pin','supplement_sha256','graph_pin','body_pin')))","source=hx(source_pin)")
 rep('for rev,row in enumerate((211,320,211)):','for rev,row in enumerate((211,320)):')
 rep("b'\\x06'","b'\\x07'");rep("b'KBDJMAP1'","b'KBDMJMP1'");rep("hx(d['identity'])+hx(sd)","hx(identity)+hx(sd)")
 s=s.replace('archiveScope=6','archiveScope=7').replace("scope='archival skip-PoW dynamic joint journal only'","scope='archival skip-PoW sparse mixed joint journal only'").replace("proofReceipt=d['identity']","proofReceipt=identity")
 a=s.index(' assert len(out[1]');b=s.index('\n objects=',a);s=s[:a]+" assert len(out[1]['added'])==40 and sum(out[1]['mapRemoved'])==1 and sum(out[1]['mapAdded'])==81"+s[b:]
 a=s.index(' result=dict(scope=');b=s.index('\n return result,objects',a);s=s[:a]+" result=dict(scope='independent original typed rows distinctly bound to sparse mixed scope7',route=[211,320],archive_proof_identity=identity,source_pin=source.hex(),generations=out,immutable_objects={n:sha(x)for n,x in sorted(objects.items())},unique_state_objects=len(state_objs),unique_map_objects=len(map_objs),joint_manifests=len(joint_objs))"+s[b:]
 g={'__file__':str(f),'__name__':'independent_mixed_physical_oracle'};exec(compile(s,str(f),'exec'),g);d,objects=g['build'](z['mixed_identity'],z['source_pin']);d['binding']=z
 return d,objects
def verify_physical(prefix,d,objects):
 prior=P/'archive-intermediate-joint-reader/physical_oracle.py';parser=runpy.run_path(str(prior),run_name='exact_independent_redo_decoder');mu=runpy.run_path(str(P/'archive-ibd-durable-state/oracle.py'),run_name='independent_muhash')
 actual=parser['tree'](prefix);expected=dict(objects,**{'active.manifest':objects['joint-manifest-'+d['generations'][-1]['jointGeneration']]});assert actual==expected,(len(actual),len(expected))
 old=P/'archive-history-bridge/generate.py';g={'__file__':str(old)};exec(compile(old.read_text().split('rows=(0,211,')[0],str(old),'exec'),g);summ=[]
 for z in d['generations']:
  rev=z['revision'];m=actual['manifest-'+z['digest']];j=actual['joint-manifest-'+z['jointGeneration']]
  assert m[:8]==b'KBBSH001' and m[16]==7 and len(m)==801 and sha(m)==z['digest'] and j[:8]==b'KBDMJMP1'and len(j)==5040 and sha(j)==z['jointGeneration'] and j[56:88].hex()==d['archive_proof_identity'] and j[88:120].hex()==z['digest'] and j[120:152].hex()==z['checkpointPin'] and j[152:184].hex()==z['pathPin']
  rows=[]
  for i,name in enumerate(z['stateObjects']):
   image,rs=parser['unpack_redo'](actual[name],rev);assert sha(image)==z['imageDigests'][i]
   for k,v in rs.items():
    assert 34<=len(k)<=37 and k[0]==27 and k[1]>>4==i and(len(k)==34 or k[-1]!=0)
    tx=k[1:33];ix=int.from_bytes(k[33:],'little');amt,sv,n=struct.unpack_from('<QHQ',v,0);script=v[18:18+n];daa,coin=struct.unpack_from('<QB',v,18+n);assert len(v)==28+n and v[-1]==0 and coin in(0,1)
    rows.append(tx+struct.pack('<IQQBHQ',ix,daa,amt,coin,sv,n)+script)
  canon=sorted(rows,key=lambda x:x[:36]);want=sorted([g['raw'](x)for x in g['states'][z['row']]],key=lambda x:x[:36]);assert canon==want and len(canon)==z['count']and mu['muhash'](canon)==z['root']
  fm={};rm={};tip=None
  for i,e in enumerate(z['mapPages']):
   b=actual['chain-page-'+e['digest']];img,rs=parser['unpack_redo'](b,e['revision']);assert sha(img)==e['image']==z['mapImageDigests'][i] and len(rs)==e['count']
   for k,v in rs.items():
    if k==b'\x16':assert i==0 and tip is None and len(v)==8;tip=int.from_bytes(v,'little')
    elif k[0]==20:
     assert i<40 and len(k)==9 and len(v)==32;n=int.from_bytes(k[1:],'little');assert n//128==i and n not in fm;fm[n]=v.hex()
    elif k[0]==21:
     assert i>=40 and len(k)==33 and len(v)==8 and 40+(k[1]>>2)==i;key=k[1:].hex();assert key not in rm;rm[key]=int.from_bytes(v,'little')
    else:raise AssertionError(k.hex())
  ids=z['selectedIDs'];assert tip==z['highest']==len(ids)-1 and fm==dict(enumerate(ids))and rm=={k:i for i,k in enumerate(ids)}and len(ids)==len(set(ids));assert '2a62fb77adffb5f7563a27e6262e60e16de81f10e4d09a5add56571253dbd456'not in rm
  summ.append(dict(revision=rev,row=z['row'],canonical_rows=len(canon),muhash=z['root'],selected_height=tip,forward_keys=len(fm),reverse_keys=len(rm),joint_generation=z['jointGeneration'],state_generation=z['digest'],ordered_typed_digest=sha(b''.join(le(len(v))+v for v in canon))))
 assert parser['tree'](prefix)==actual
 return dict(scope='independent cold decode of actual distinct scope7 mixed joint UTXO and map',generations=summ,file_count=len(actual),exact_every_file=True,original_bytes_unchanged=True,current_admission_allowed=False,active_current_state_write_allowed=False)

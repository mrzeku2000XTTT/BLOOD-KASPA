#!/usr/bin/env python3
"""Independent cold physical decode of actual scope6 state AND selected maps.
No native issuer, no writing the original store, no current authority."""
from pathlib import Path
import argparse,hashlib,json,runpy,struct,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n:n.to_bytes(8,'little')
def main():
 p=argparse.ArgumentParser();p.add_argument('--prefix',required=True,type=Path);p.add_argument('--out',required=True,type=Path);o=p.parse_args();d=json.loads((H/'oracle.json').read_text())
 prior=P/'archive-intermediate-joint-reader/physical_oracle.py';parser=runpy.run_path(str(prior),run_name='exact_independent_redo_decoder');mu=runpy.run_path(str(P/'archive-ibd-durable-state/oracle.py'),run_name='original_independent_muhash');actual=parser['tree'](o.prefix)
 expected=dict(d['immutable_objects'],**{'active.manifest':d['generations'][-1]['jointGeneration']});assert {n:sha(b)for n,b in actual.items()}==expected and len(actual)==156
 later=P/'historical-transaction-replay-later'
 if not (later/'source-receipt.json').exists():subprocess.run([sys.executable,str(later/'materialize.py')],check=True,timeout=600)
 old=P/'archive-history-bridge/generate.py';g={'__file__':str(old)};exec(compile(old.read_text().split('rows=(0,211,')[0],str(old),'exec'),g);summ=[];all_rows=[];all_maps=[]
 for z in d['generations']:
  rev=z['revision'];m=actual['manifest-'+z['digest']];j=actual['joint-manifest-'+z['jointGeneration']]
  assert m[:8]==b'KBBSH001' and m[16]==6 and len(m)==801 and sha(m)==z['digest'] and j[:8]==b'KBDJMAP1'and len(j)==5040 and sha(j)==z['jointGeneration'] and j[88:120].hex()==z['digest'] and j[120:152].hex()==z['checkpointPin'] and j[152:184].hex()==z['pathPin']
  rows=[]
  for i,name in enumerate(z['stateObjects']):
   image,rs=parser['unpack_redo'](actual[name],rev);assert sha(image)==z['imageDigests'][i]
   for k,v in rs.items():
    assert 34<=len(k)<=37 and k[0]==27 and k[1]>>4==i and(len(k)==34 or k[-1]!=0)
    tx=k[1:33];ix=int.from_bytes(k[33:],'little');amt,sv,n=struct.unpack_from('<QHQ',v,0);script=v[18:18+n];daa,coin=struct.unpack_from('<QB',v,18+n);assert len(v)==28+n and v[-1]==0 and coin in(0,1)
    rows.append(tx+struct.pack('<IQQBHQ',ix,daa,amt,coin,sv,n)+script)
  canon=sorted(rows,key=lambda x:x[:36]);want=sorted([g['raw'](x)for x in g['states'][z['row']]],key=lambda x:x[:36]);assert canon==want and len(canon)==z['count']and mu['muhash'](canon)==z['root'];all_rows.append(canon)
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
  ids=z['selectedIDs'];assert tip==z['highest']==len(ids)-1 and fm==dict(enumerate(ids))and rm=={k:i for i,k in enumerate(ids)}and len(ids)==len(set(ids));assert '2a62fb77adffb5f7563a27e6262e60e16de81f10e4d09a5add56571253dbd456'not in rm;all_maps.append((fm,rm))
  summ.append(dict(revision=rev,row=z['row'],canonical_rows=len(canon),muhash=z['root'],selected_height=tip,forward_keys=len(fm),reverse_keys=len(rm),joint_generation=z['jointGeneration'],state_generation=z['digest'],ordered_typed_digest=sha(b''.join(le(len(v))+v for v in canon))))
 assert all_rows[0]==all_rows[2] and all_maps[0]==all_maps[2] and parser['tree'](o.prefix)==actual
 result=dict(scope='independent cold actual scope6 original archive UTXO and map physical decoder; no current',generations=summ,file_count=len(actual),inverse_full_typed_rows_identical=True,inverse_selected_maps_identical=True,original_bytes_unchanged=True,prior_independent_row_decoder_sha256=sha(prior.read_bytes()),oracle_sha256=sha((H/'oracle.json').read_bytes()),current_admission_allowed=False,active_current_state_write_allowed=False)
 o.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS actual scope6 all three independently decoded physical roots + forward/reverse map bijections, inverse exact',flush=True)
if __name__=='__main__':main()

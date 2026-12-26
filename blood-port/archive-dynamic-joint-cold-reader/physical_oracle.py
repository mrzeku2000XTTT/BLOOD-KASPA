#!/usr/bin/env python3
"""Separate cold physical decoding of actual persisted Scope6 + actual candidate evidence."""
from pathlib import Path
import hashlib,json,runpy,struct,sys,argparse
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda b:hashlib.sha256(b).digest();hx=bytes.fromhex;le=lambda n,s=8:int(n).to_bytes(s,'little')
def rawtree(prefix):
 out={}
 for p in prefix.parent.glob(prefix.name+'-*'):
  assert p.is_file()and not p.is_symlink();out[p.name[len(prefix.name)+1:]]=p.read_bytes()
 return out
def candidate(prefix):
 p=P/'archive-dynamic-candidate-journal';d=json.loads((p/'oracle.json').read_text());r=json.loads((p/'VERIFICATION.json').read_text())
 raw=rawtree(prefix);assert len(raw)==157 and {k:sha(v)for k,v in raw.items()}==d['final_file_hashes']==r['exact_final_file_hashes']
 ev=[];last=0;prior=bytes(32)
 for g in d['generations']:
  m=raw['candidate-manifest-'+g['digest']];assert m[:8]==b'KBDGEN01'and sha(m)==g['digest']and m[-32:]==h(m[:-32])and m[48:80]==prior
  begin,end,size=struct.unpack_from('<QQQ',m,80);assert begin==last and end==g['events']and size==g['rawBytes'];n=struct.unpack_from('<H',m,168)[0];assert n==end-begin
  for j in range(n):
   off=170+j*53;direction=m[off];digest=m[off+1:off+33].hex();ln,req,field,route=struct.unpack_from('<IQII',m,off+33);obj=raw['candidate-object-'+digest]
   assert obj[:8]==b'KBDOB001'and sha(obj)==digest and len(obj)==ln+12 and int.from_bytes(obj[8:12],'little')==ln
   expected=d['edges'][len(ev)];assert expected==dict(ordinal=len(ev),incoming=direction==1,object=digest,length=ln,requestOrdinal=req,field=field,route=route)
   ev.append((direction,obj[12:].hex()))
  last=end;prior=h(m)
 ptr=raw['candidate-active'];assert ptr[:8]==b'KBDPTR01'and ptr[8:40]==prior and ptr[-32:]==h(ptr[:-32])
 # Independent second actual native archive capture is exactly prior dynamic
 # transcript. Compare reconstructed persisted *raw* bytes, not just graph.
 for n in ('archive-live-dynamic-receiver/ACTUAL-DYNAMIC.json','archive-dynamic-admission/ACTUAL-DYNAMIC-ARCHIVE.json'):
  x=json.loads((P/n).read_text());q=x['cases'][0]
  assert q['exact_native_sender_receiver_raw'] and q['official_protoc_checked']
  assert ev==[(int(e['direction']=='recv'),e['wire_hex'])for e in q['events']]
 assert len(ev)==146 and len([x for x in d['edges']if x['incoming']and x['field']==2])==108
 return d,raw,ev
def joint(prefix):
 p=P/'archive-dynamic-joint-replay';d=json.loads((p/'oracle.json').read_text());B=rawtree(prefix);G=d['generations']
 expected=dict(d['immutable_objects'],**{'active.manifest':G[-1]['jointGeneration']})
 assert len(B)==156 and {k:sha(v)for k,v in B.items()}==expected
 parser=runpy.run_path(str(P/'archive-intermediate-joint-reader/physical_oracle.py'),run_name='prior_independent_physical_decode')
 mu=runpy.run_path(str(P/'archive-ibd-durable-state/oracle.py'),run_name='prior_independent_muhash')
 # Read-only exact original bounded state reconstruction from independent
 # archived sources, not a native result or generated positive database.
 f=P/'archive-history-bridge/generate.py';g={'__file__':str(f)};exec(compile(f.read_text().split('rows=(0,211,')[0],str(f),'exec'),g)
 result=[];rows=[];selected=[]
 for z in G:
  rev=z['revision'];state=B['manifest-'+z['digest']];m=B['joint-manifest-'+z['jointGeneration']]
  assert len(state)==801 and sha(state)==z['stateGeneration'] and state[:8]==b'KBBSH001'and state[16]==6 and state[-32:]==h(state[:-32])
  assert len(m)==5040 and sha(m)==z['jointGeneration']and m[:8]==b'KBDJMAP1'and m[-32:]==h(m[:-32])
  row=z['row'];assert int.from_bytes(m[16:24],'little')==row and m[24:56]==hx(z['chainSource'])and m[56:88]==hx(z['proofReceipt'])and m[88:120]==h(state)and m[120:152]==hx(z['checkpointPin'])and m[152:184]==hx(z['pathPin'])
  ut=[];fm={};rm={};highest=None
  for i,name in enumerate(z['stateObjects']):
   image,rs=parser['unpack_redo'](B[name],rev);assert sha(image)==z['imageDigests'][i]
   for k,v in rs.items():
    assert 34<=len(k)<=37 and k[0]==27 and k[1]>>4==i and(len(k)==34 or k[-1]!=0)
    amount,version,ln=struct.unpack_from('<QHQ',v);daa,coin=struct.unpack_from('<QB',v,18+ln);assert len(v)==28+ln and v[-1]==0 and coin in(0,1)
    ut.append(k[1:33]+struct.pack('<IQQBHQ',int.from_bytes(k[33:],'little'),daa,amount,coin,version,ln)+v[18:18+ln])
  key=lambda b:(b[:32],int.from_bytes(b[32:36],'little'))
  ut.sort(key=key);assert len(ut)==z['count']and len({key(x)for x in ut})==len(ut)and mu['muhash'](ut)==z['root']
  assert ut==sorted([g['raw'](r)for r in g['states'][row]],key=key)
  payload=b''.join(le(len(x))+x for x in ut)
  orig=g['blocks'][row]['header'];sp=g['ctx'][row]['window']['selected'];parent=hx(g['blocks'][sp]['header']['hash'])
  checkpoint=sha(b'BloodArchiveCheckpointV1\0BHARCHCP1'+le(row)+hx(orig['hash'])+le(sp)+parent+le(orig['daaScore'])+le(orig['blueScore'])+le(orig['timestamp'])+hx(orig['utxoCommitment'])+hx(orig['acceptedIdMerkleRoot'])+hx(orig['hashMerkleRoot'])+le(len(ut))+payload)
  assert checkpoint==z['checkpointPin']==g['cp'](row).hex()
  for slot,e in enumerate(z['mapPages']):
   image,rs=parser['unpack_redo'](B['chain-page-'+e['digest']],e['revision']);assert len(rs)==e['count'] and sha(image)==e['image']==z['mapImageDigests'][slot]
   for k,v in rs.items():
    if k[0]==20:
     n=int.from_bytes(k[1:],'little');assert len(k)==9 and len(v)==32 and n//128==slot and n not in fm;fm[n]=v.hex()
    elif k[0]==21:
     x=k[1:].hex();n=int.from_bytes(v,'little');assert slot==40+(k[1]>>2) and len(k)==33 and len(v)==8 and x not in rm;rm[x]=n
    else:assert k==b'\x16'and slot==0 and highest is None and len(v)==8;highest=int.from_bytes(v,'little')
  path=z['selectedPath'];ids=[g['blocks'][i]['header']['hash']for i in path]
  assert 319 not in path and path==g['selected'](row) and ids==z['selectedIDs'] and highest==len(path)-1==z['highest'] and fm==dict(enumerate(ids))and rm=={x:i for i,x in enumerate(ids)}
  assert sha(b'KBVMAP01'+le(len(path))+b''.join(le(i)+hx(x)for i,x in zip(path,ids)))==z['pathPin']
  diff=(len(set(rows[-1])-set(ut)),len(set(ut)-set(rows[-1])))if rows else(0,0)
  rows.append(ut);selected.append(ids)
  result.append(dict(revision=rev,row=row,blockId=z['id'],root=z['root'],sequence=z['sequence'],utxoRows=len(ut),jointGeneration=z['jointGeneration'],jointPrevious=z['jointPrevious'],stateGeneration=z['stateGeneration'],statePrevious=z['previous'],checkpointPin=checkpoint,pathPin=z['pathPin'],highest=highest,orderedDigest=sha(payload),utxoRemoved=diff[0],utxoAdded=diff[1],selectedIds=ids,mapRemoved=z['mapRemoved'],mapAdded=z['mapAdded'],changedMapPages=z['changedMapPages'],mapImageDigests=z['mapImageDigests'],stateImageDigests=z['imageDigests'],common=z['common'],removedRows=z['removed'],addedRows=z['added'],deliberateArchiveInverse=rev==2))
 assert rows[0]==rows[2]and selected[0]==selected[2]and [(x['utxoRemoved'],x['utxoAdded'])for x in result]==[(0,0),(11,230),(230,11)]
 return d,B,result,rows,selected
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--candidate-prefix',type=Path,required=True);a.add_argument('--joint-prefix',type=Path,required=True);a.add_argument('--out',type=Path,required=True);o=a.parse_args()
 c,cb,ev=candidate(o.candidate_prefix);j,jb,hist,rows,selected=joint(o.joint_prefix)
 assert rawtree(o.candidate_prefix)==cb and rawtree(o.joint_prefix)==jb
 result=dict(scope='actual persisted recorded candidate provenance and separate scope6 joint original archive state/maps, independent Python decode',candidate_files=len(cb),joint_files=len(jb),actual_envelopes=len(ev),candidate_generation=c['generations'][-1]['digest'],joint_generation=j['generations'][-1]['jointGeneration'],history=hist,inverse_utxo_exact=True,inverse_map_exact=True,original_bytes_unchanged=True,current_admission=False,archive_state_write=False)
 o.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS actual candidate146 + physical joint all root/map generations, inverse exactly restored',flush=True)

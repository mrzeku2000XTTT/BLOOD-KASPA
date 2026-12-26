#!/usr/bin/env python3
"""Direct independent physical root, map, accepted and source-index
commit verification from actual newly generated combined store only."""
from pathlib import Path
import argparse,json,runpy,struct
from oracle import build,sha,h,hx,le,manifest,KEYS,NUMS
H=Path(__file__).resolve().parent;P=H.parent
num=lambda b,p,w:int.from_bytes(b[p:p+w],'little')
def parse(b):
 assert len(b)==620 and b[:8]==b'KBDVCOM1' and h(b[:-32])==b[-32:]
 r=dict(revision=num(b,8,8),row=num(b,16,8),**{k:b[24+32*i:56+32*i].hex()for i,k in enumerate(KEYS)},**{k:num(b,568+2*i,2)for i,k in enumerate(NUMS)})
 assert manifest(r)==b;r['virtualGeneration']=sha(b);return r
def parse_selected(b):
 assert b[:8]==b'KBDACIX1'and len(b)in(5248,12782)and h(b[:-32])==b[-32:]
 n,groups,t=(num(b,p,2)for p in(8,10,12));p=14;chain=[];refs=[]
 for _ in range(n):chain.append(dict(row=num(b,p,2),id=b[p+2:p+34].hex()));p+=34
 for _ in range(t):
  refs.append(dict(id=b[p:p+32].hex(),**{k:num(b,p+32+2*i,2)for i,k in enumerate(('height','accepting','group','sourceRow','ordinal'))}));p+=42
 assert p==len(b)-32;return chain,groups,refs
def main():
 p=argparse.ArgumentParser()
 for n in ('dir','actual-candidate','local','supplement','receipt','out'):p.add_argument('--'+n,type=Path,required=True)
 o=p.parse_args();d,T=build();receipt=json.loads(o.receipt.read_text());actual={str(x.relative_to(o.dir)):x.read_bytes()for x in o.dir.rglob('*')if x.is_file()and not x.is_symlink()}
 assert actual==T[-1]and len(actual)==204 and {k:sha(v)for k,v in actual.items()}==receipt['final_file_hashes']==d['final_file_hashes']
 assert [k for k in actual if k.endswith('active.manifest')]==['joint-active.manifest']
 J=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'];A=runpy.run_path(str(P/'archive-dynamic-accepted-index/oracle.py'),run_name='prior_acceptance_independent')['build']();_,_,SELS,_,_,_,_,_=A
 parser=runpy.run_path(str(P/'archive-intermediate-joint-reader/physical_oracle.py'),run_name='independent_redo_decoder');mu=runpy.run_path(str(P/'archive-ibd-durable-state/oracle.py'),run_name='independent_muhash')
 old=P/'archive-history-bridge/generate.py';g={'__file__':str(old)};exec(compile(old.read_text().split('rows=(0,211,')[0],str(old),'exec'),g)
 roots=[];maps=[];accepted=[];summary=[];prior='00'*32
 for expected,j,(want_chain,want_refs) in zip(d['reports'],J,SELS):
  rev=expected['revision'];v=actual['joint-virtual-manifest-'+expected['virtualGeneration']];r=parse(v);assert r==expected and r['previous']==prior;prior=r['virtualGeneration']
  q=actual['joint-joint-manifest-'+r['jointGeneration']];m=actual['joint-manifest-'+r['stateGeneration']]
  assert q[:8]==b'KBDJMAP1'and len(q)==5040 and sha(q)==r['jointGeneration']and q[88:120].hex()==r['stateGeneration']and q[120:152].hex()==r['checkpointPin']and q[152:184].hex()==r['pathPin']
  assert m[:8]==b'KBBSH001'and m[16]==6 and len(m)==801 and sha(m)==r['stateGeneration'] and m[57:89].hex()==r['root']and m[89:121].hex()==r['sequence']
  canon=[]
  for i,name in enumerate(j['stateObjects']):
   image,rows=parser['unpack_redo'](actual['joint-'+name],rev);assert sha(image)==j['imageDigests'][i]
   for k,z in rows.items():
    assert k[0]==27 and 34<=len(k)<=37 and k[1]>>4==i and (len(k)==34 or k[-1]!=0)
    tx=k[1:33];ix=int.from_bytes(k[33:],'little');amt,sv,n=struct.unpack_from('<QHQ',z,0);script=z[18:18+n];daa,coin=struct.unpack_from('<QB',z,18+n)
    assert len(z)==28+n and z[-1]==0 and coin in (0,1)
    canon.append(tx+struct.pack('<IQQBHQ',ix,daa,amt,coin,sv,n)+script)
  canon=sorted(canon,key=lambda z:z[:36]);assert len(canon)==r['utxoCount'] and mu['muhash'](canon)==r['root']and canon==sorted([g['raw'](x)for x in g['states'][r['row']]],key=lambda x:x[:36]);roots.append(canon)
  fm={};rm={};tip=None
  for i,e in enumerate(j['mapPages']):
   image,rows=parser['unpack_redo'](actual['joint-chain-page-'+e['digest']],e['revision']);assert sha(image)==e['image'] and len(rows)==e['count']
   for k,z in rows.items():
    if k==b'\x16':assert i==0 and tip is None;tip=num(z,0,8)
    elif k[0]==20:assert i<40 and len(k)==9 and len(z)==32;n=num(k,1,8);assert n//128==i and n not in fm;fm[n]=z.hex()
    elif k[0]==21:assert i==40+(k[1]>>2) and len(k)==33 and len(z)==8 and k[1:].hex()not in rm;rm[k[1:].hex()]=num(z,0,8)
    else:raise AssertionError(k.hex())
  assert fm==dict(enumerate(j['selectedIDs']))and rm=={z:i for i,z in enumerate(j['selectedIDs'])}and tip+1==r['selectedRows'];maps.append(j['selectedIDs'])
  assert sha(b'KBVMAP01'+le(len(maps[-1]))+b''.join(le(n)+hx(z)for n,z in zip(j['selectedPath'],maps[-1])))==r['pathPin']
  meta=actual['block-catalog-lab-index/catalog-metadata-manifest-'+r['jointGeneration']]
  body=actual['body-index-lab-index/body-manifest-'+r['jointGeneration']]
  acc=actual['accepted-index-lab-index/accepted-manifest-'+r['jointGeneration']]
  assert sha(meta)==r['catalogPin']and meta[:8]==b'KBDMCAT1'and len(meta)==900
  assert sha(body)==r['bodyIndexPin']and body[:8]==b'KBDAVAL1'and len(body)==422
  assert sha(acc)==r['acceptedIndexPin']and acc[:8]==b'KBDACMF1'and len(acc)==464
  assert sha(actual['body-index-lab-index/body-ref-object-'+r['bodyRefObject']])==r['bodyRefObject']
  assert sha(actual['accepted-index-lab-index/accepted-group-object-'+r['groupObject']])==r['groupObject']
  sel=actual['accepted-index-lab-index/accepted-selected-object-'+r['selectedObject']];assert sha(sel)==r['selectedObject']
  chain,groups,refs=parse_selected(sel);assert chain==want_chain and refs==want_refs and len(refs)==r['acceptedOccurrences']and sum(x['ordinal']!=0 for x in refs)==r['ordinary'];accepted.append(refs)
  if rev:
   a=set(roots[rev-1]);b=set(roots[rev]);assert (len(a-b),len(b-a))==(r['utxoRemoved'],r['utxoAdded'])
   a=set(maps[rev-1]);b=set(maps[rev]);assert(len(a-b),len(b-a))==(r['chainRemoved'],r['chainAdded'])
   a={tuple(x.values())for x in accepted[rev-1]};b={tuple(x.values())for x in accepted[rev]};assert(len(a-b),len(b-a))==(r['acceptedRemoved'],r['acceptedAdded'])
  summary.append(dict(revision=rev,row=r['row'],physical_root=r['root'],sequence=r['sequence'],utxo_count=len(canon),selected_count=len(fm),accepted_count=len(refs),verified_virtual_pin=r['virtualGeneration']))
 assert roots[0]==roots[2]and maps[0]==maps[2]and accepted[0]==accepted[2]
 assert actual['joint-active.manifest']==actual['joint-virtual-manifest-'+d['reports'][2]['virtualGeneration']]
 c=json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text());files={x.name.removeprefix(o.actual_candidate.name+'-'):sha(x.read_bytes())for x in o.actual_candidate.parent.glob(o.actual_candidate.name+'-*')};assert files==c['final_file_hashes']
 b=json.loads((P/'archive-dynamic-body-index/oracle.json').read_text());assert sha(o.local.read_bytes())==b['source_local_sha256']and sha(o.supplement.read_bytes())==b['source_complement_sha256']
 out=dict(scope='Actual new combined single-pointer archive store, independent physical generation roots, maps, accepted links and prior source pins',receipt_sha256=sha(o.receipt.read_bytes()),all_204_physical_files_exact=True,sole_active_pointer_count=1,generations=summary,complete_typed_inverse=True,complete_selected_inverse=True,complete_accepted_inverse=True,all_root_sequence_and_index_markers_bound=True,actual_candidate_and_source_unchanged=True,currentAdmission=False,currentStateWrite=False)
 o.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS 204 actual physical files, all three roots/maps/acceptance and one pointer, exact inverse',flush=True)
if __name__=='__main__':main()

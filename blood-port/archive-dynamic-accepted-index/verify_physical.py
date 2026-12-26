#!/usr/bin/env python3
"""Direct physical original archive acceptance tables, selected reverse
indices, joint/metadata/body parent references and exact source bodies."""
from pathlib import Path
import argparse,json,runpy
from oracle import build,group_bytes,selection_bytes,manifest,h,sha,hx
H=Path(__file__).resolve().parent;P=H.parent
num=lambda b,p,w:int.from_bytes(b[p:p+w],'little')
def read(prefix,suffix):
 p=prefix.parent/(prefix.name+'-'+suffix);assert p.is_file()and not p.is_symlink();return p.read_bytes()
def parse_group(b):
 assert len(b)==126110 and b[:8]==b'KBDACGR1'and h(b[:-32])==b[-32:] and (num(b,8,2),num(b,10,2),num(b,12,2))==(320,936,616)
 p=14;rows=[]
 for _ in range(320):
  row=num(b,p,2);id=b[p+2:p+34].hex();seq=b[p+34:p+66].hex();n=num(b,p+66,2);p+=68;groups=[]
  for i in range(n):
   source=num(b,p,2);sid=b[p+2:p+34].hex();bd=b[p+34:p+66].hex();t=num(b,p+66,2);p+=68;entries=[]
   for j in range(t):
    entries.append(dict(ordinal=num(b,p,2),id=b[p+2:p+34].hex(),fullHash=b[p+34:p+66].hex()));p+=66
   groups.append(dict(sourceRow=source,sourceId=sid,bodyDigest=bd,entries=entries))
  rows.append(dict(row=row,id=id,sequence=seq,groups=groups))
 assert p==len(b)-32 and b[14:-32]==b''.join(map(group_bytes,rows));return rows
def parse_selection(b):
 assert len(b)in(5248,12782)and b[:8]==b'KBDACIX1'and h(b[:-32])==b[-32:]
 n,groups,t=(num(b,p,2)for p in (8,10,12));p=14;chain=[];refs=[]
 for _ in range(n):chain.append(dict(row=num(b,p,2),id=b[p+2:p+34].hex()));p+=34
 for _ in range(t):
  refs.append(dict(id=b[p:p+32].hex(),**{k:num(b,p+32+2*i,2)for i,k in enumerate(('height','accepting','group','sourceRow','ordinal'))}));p+=42
 assert p==len(b)-32 and selection_bytes(chain,groups,refs)==b;return chain,groups,refs
def main():
 p=argparse.ArgumentParser()
 for n in ('index-dir','actual-candidate','actual-joint','actual-metadata','actual-body','local','supplement','receipt','out'):p.add_argument('--'+n,type=Path,required=True)
 o=p.parse_args();d,rows,sels,occ,objects,trees,refs,tx=build()
 q=json.loads(o.receipt.read_text());assert q['index_file_hashes']==d['file_hashes']
 actual={x.name.removeprefix('accepted-'):x.read_bytes()for x in o.index_dir.iterdir()if x.is_file()and not x.is_symlink()}
 assert len(actual)==len(list(o.index_dir.iterdir()))==6 and actual==objects
 raw=actual['group-object-'+d['reports'][0]['groupObject']];native=parse_group(raw);assert rows==native and len(rows)==320
 byrow={x['row']:x for x in refs};B=json.loads((P/'archive-dynamic-body-index/oracle.json').read_text());bref=read(o.actual_body/'body','ref-object-'+B['reports'][0]['refObject'])
 prior=runpy.run_path(str(P/'archive-dynamic-body-index/oracle.py'),run_name='prior_ref_decoder');_,native_expected,bodybytes,_,_,_,local,comp,wire=prior['build']()
 assert sha(bref)==B['reports'][0]['refObject']and bref[10:-32]==b''.join(prior['row_bytes'](x)for x in refs) and refs==native_expected
 assert o.local.read_bytes()==local and o.supplement.read_bytes()==comp
 verified_bodies=set();verified_entries=0;empty=0;groups=0;remote=set()
 unwrap=runpy.run_path(str(P/'archive-live-on-demand-peer/verify_live.py'),run_name='wire_decoder')['envelope']
 for a in native:
  for g in a['groups']:
   r=byrow[g['sourceRow']];n=r['row'];assert r['id']==g['sourceId']and r['bodyDigest']==g['bodyDigest'];groups+=1;empty+=not g['entries']
   if n not in verified_bodies:
    if r['origin']=='recorded-peer-object':
     b=read(o.actual_candidate,'candidate-object-'+r['sourcePin']);assert len(b)==12+r['rawLength']and b[:8]==b'KBDOB001' and sha(b)==r['sourcePin'] and b[12:]==wire[n]
     f,req,res,payload=unwrap(b[12:]);assert(f,req,res)==(2,0,r['route']);body,k=prior['nested'](payload);assert k==r['transactions'];remote.add(n)
    elif r['origin']=='original-local-file' or r['origin']=='independent-local-complement':
     x=local if r['origin']=='original-local-file' else comp;assert sha(x)==r['sourcePin'];body=x[r['locator']:r['locator']+r['bodyLength']]
    else:assert n==0;body=bodybytes[0]
    assert sha(body)==r['bodyDigest']and body==bodybytes[n];verified_bodies.add(n)
   for e in g['entries']:
    assert tx[n][e['ordinal']]==e;verified_entries+=1
 assert (groups,empty,verified_entries)==(936,427,616)
 assert verified_bodies==set(range(319)) and len(remote)==107
 all_native=[]
 for r,(chain,expected) in zip(d['reports'],sels):
  raw=actual['selected-object-'+r['selectedObject']];as_chain,as_groups,as_refs=parse_selection(raw);assert (as_chain,as_groups,as_refs)==(chain,r['selectedSourceGroups'],expected)
  assert sha(raw)==r['selectedObject']and len(as_refs)==r['acceptedOccurrences']
  for x in as_refs:
   a=rows[x['accepting']-1];assert as_chain[x['height']]['id']==a['id']
   g=a['groups'][x['group']];assert g['sourceRow']==x['sourceRow']
   assert len([y for y in g['entries']if y['id']==x['id']and y['ordinal']==x['ordinal']])==1
  m=actual['manifest-'+r['jointGeneration']];assert len(m)==464 and m==manifest(r)and sha(m)==r['indexPin']
  assert sha(read(o.actual_joint,'joint-manifest-'+r['jointGeneration']))==r['jointGeneration']
  assert sha(read(o.actual_metadata/'catalog','metadata-manifest-'+r['jointGeneration']))==r['catalogPin']
  assert sha(read(o.actual_body/'body','manifest-'+r['jointGeneration']))==r['bodyIndexPin']
  all_native.append(as_refs)
 assert all_native[0]==all_native[2] and len({tuple(x.values())for x in all_native[1]}-{tuple(x.values())for x in all_native[0]})==147
 out=dict(scope='Direct physical original archive accepted source-group and selected ID objects, no current authority',receipt_sha256=sha(o.receipt.read_bytes()),index_files=6,all_accepting_rows=len(native),source_groups=groups,empty_source_groups=empty,acceptance_occurrences=verified_entries,actual_distinct_source_bodies_resolved=len(verified_bodies),actual_distinct_recorded_source_bodies_resolved=len(remote),selected_occurrences=list(map(len,all_native)),forward_added=147,inverse_removed=147,all_group_and_reverse_references_match=True,every_generation_bound_exact_joint_metadata_body_ref=True,shared_group_plus_low_inverse_reuse=True,currentAdmission=False,currentStateWrite=False)
 o.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS direct physical',groups,'groups',verified_entries,'entries',len(verified_bodies),'original bodies',list(map(len,all_native)),flush=True)
if __name__=='__main__':main()

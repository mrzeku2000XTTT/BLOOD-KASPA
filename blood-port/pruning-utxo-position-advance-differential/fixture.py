#!/usr/bin/env python3
"""Independently replay original public archive once, keep selected pruning path states."""
from pathlib import Path
import argparse,hashlib,json,gzip,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda x:hashlib.sha256(x).hexdigest();le=lambda x,w=8:int(x).to_bytes(w,'little');hx=bytes.fromhex
O=P/'historical-transaction-replay-later/generate_vectors.py';UP=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';Q=P/'archive-utxo-relative-anchor'
def vec(v):return le(len(v))+b''.join(le(len(x))+x for x in v)
def physical(rows,point):
 d={}
 for r in rows:
  assert len(r)>=63 and int.from_bytes(r[55:63],'little')==len(r)-63
  key=r[:32]+(r[32:36].rstrip(b'\0')or b'\0');val=r[44:52]+r[53:55]+r[55:63]+r[63:]+r[36:44]+r[52:53]+b'\0'
  d[b'\x0b'+key]=val
 d[b'\x0c']=point;d[b'\x3c']=b'\x01'
 return sha(le(len(d))+b''.join(le(len(k))+k+le(len(v))+v for k,v in sorted(d.items())))
def diff(a,b):
 x={r[:36]:r for r in a};y={r[:36]:r for r in b};assert len(x)==len(a)and len(y)==len(b)
 return [y[k]for k in sorted(y)if x.get(k)!=y[k]],[x[k]for k in sorted(x)if y.get(k)!=x[k]]
def main(out,write=False):
 out.mkdir(parents=True,exist_ok=True);assert sha(O.read_bytes())=='c504951697eb8ed1006ab119c909a391aceb5bf336124c3cc812f27895d8c72b';assert sha(UP.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 q=runpy.run_path(str(O),run_name='prior_public_acceptance')
 with gzip.open(UP,'rt')as f:cfg=json.loads(next(f));B=[json.loads(next(f))for _ in range(1200)]
 assert cfg['skip_proof_of_work'];hdr=[x['header']for x in B];ids=[hx(x['hash'])for x in hdr];ix={v:i for i,v in enumerate(ids)};pre=[q['hb'](x)for x in hdr]
 assert all(hashlib.blake2b(p,digest_size=32,key=b'BlockHash').digest()==j for p,j in zip(pre,ids))
 header=b'KBPFAU01'+le(len(B))+b''.join(i+le(len(p))+p for i,p in zip(ids,pre));assert sha(header)=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25';(out/'headers.bin').write_bytes(header)
 def path(fr,to):
  a=[to]
  while a[-1]!=fr:a.append(ix[hx(hdr[a[-1]]['parentsByLevel'][0][0])])
  return a[::-1]
 route=path(206,602);assert len(route)==136 and 402 in route
 steps,states,order,stats=q['replay']('Custom450',B,602,1,set(route),None)
 assert set(states)==set(route) and not stats['declined_source_evaluations']
 rows={n:sorted([q['rb'](x)for x in rs],key=lambda x:x[:36])for n,rs in states.items()}
 receipts=[]
 # Prior independent original native archive got all original commitments.
 # Recomputed replay root and exact canonical header commitment at each step.
 for n in route:
  r=rows[n];root=hdr[n]['utxoCommitment'];assert steps[n]['root'].hex()==root
  receipts.append(dict(row=n,id=ids[n].hex(),root=root,count=len(r),state=sha(vec(r)),physical=physical(r,ids[n])))
 # Source point roots and canonical typed digests from existing independently
 # verified historical receipt (not network state authority).
 full=json.loads((P/'archive-continuous-pruning-full/source-receipt.json').read_text())if (P/'archive-continuous-pruning-full/source-receipt.json').exists()else None
 if full:
  assert sha((P/'archive-continuous-pruning-full/source-receipt.json').read_bytes())=='c35890da9251bfd124fb30cf6ed1ba7f9045db09db949ca6319aad2d4968050e'
  for r in receipts:
   if r['row']>=321:assert full['frames'][r['row']-321]['root']==r['root']
 expected={206:(198,'1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1','3a47f479e265f43ef7c94b506b9784b2dac2280c0ce85b011a5269498686055d'),402:(587,'672fac955e1ac029431f0d954dc9afc2d16b0e1772f965ae567d619b386688fe','7529041f06996159547d932fce77ccd36763bc5972ec0ffc1989b8ca68ab1520'),602:(987,'f975b3bf10b3768557b7e66fc5a8e3ec04d275346672cdd3e45d5247806d3085','ffe22de1d3095d116e1a474a40820446248517f678798ecfe59df3d932e5f081')}
 for d in receipts:
  if d['row'] in expected:assert (d['count'],d['root'],d['state'])==expected[d['row']],d
 raw=b'KBPPUT01'+hx(sha(header))+le(route[0])+vec(rows[route[0]])+le(len(route)-1)
 text=['KBPPREF1',str(len(B))]+[' '.join(map(str,[ids[i].hex(),ix[hx(z['parentsByLevel'][0][0])]if i else 65535,z['utxoCommitment'],z['blueScore']]))for i,z in enumerate(hdr)]
 text += [str(route[0]),str(len(rows[route[0]])),*[x.hex()for x in rows[route[0]]]]
 text.append(str(len(route)-1));edges=[]
 for a,b in zip(route,route[1:]):
  add,rem=diff(rows[a],rows[b]);delta=vec(add)+vec(rem);d=receipts[len(edges)+1];r=receipts[len(edges)]
  raw+=le(a)+le(b)+delta+hx(d['state'])+hx(d['physical'])
  text+=[' '.join(map(str,[a,b,len(add),len(rem),d['count'],d['state'],d['physical'],d['root']])),*[x.hex()for x in add+rem]]
  edges.append(dict(parent=a,child=b,add=len(add),remove=len(rem),delta=sha(delta),before=r['root'],after=d['root'],state=d['state'],physical=d['physical'],operations=len(add)+len(rem)+1))
 wire=raw;(out/'advance.bin').write_bytes(wire);data=('\n'.join(text)+'\n').encode();(out/'reference.txt').write_bytes(data)
 print('actual route',route[0],route[-1],len(edges),'edges',[(d['row'],d['count'],d['root'][:8])for d in receipts if d['row']in expected],flush=True)
 result=dict(scope='Actual original Custom450 skip-PoW selected path past-state roots and independent accepted-body replay; no runtime status or current authority',original_sha256=sha(UP.read_bytes()),oracle_sha256=sha(O.read_bytes()),header_sha256=sha(header),wire_sha256=sha(wire),wire_bytes=len(wire),reference_input_sha256=sha(data),roots=receipts,edges=edges,route=route,stats=stats,cuts=[route.index(402),len(route)-1],added=sum(d['add']for d in edges),removed=sum(d['remove']for d in edges),operations=sum(d['operations']for d in edges))
 j=json.dumps(result,sort_keys=True,indent=2)+'\n';p=H/'FIXTURES.json'
 if write:p.write_text(j)
 else:assert p.read_text()==j
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();main(x.stage,x.write)

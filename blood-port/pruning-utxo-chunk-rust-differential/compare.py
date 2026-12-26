#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,runpy,struct
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda v,n=8:v.to_bytes(n,'little')
prior=runpy.run_path(str(P/'pruning-snapshot-rust-reference-differential/fixture.py'),run_name='observed_snapshot_fixture')
def key(r):return r[0]+(le(r[1],4).rstrip(b'\0') or bytes(1))
def value(r):
 k,i,a,d,c,v,sc,cv=r
 return le(a)+le(v,2)+le(len(sc))+sc+le(d)+bytes([c,bool(cv)])+cv
def physical(rows):
 rows=sorted(rows,key=key);assert len({key(r)for r in rows})==len(rows)
 return le(len(rows))+b''.join(le(len(key(r)))+key(r)+le(len(value(r)))+value(r)for r in rows)
def main(stage,write):
 data=(stage/'output.bin').read_bytes();off=0
 def take(n):
  nonlocal off
  assert n<=len(data)-off
  b=data[off:off+n];off+=n;return b
 def num():return int.from_bytes(take(8),'little')
 def blob():return take(num())
 def prefix(rows):
  assert num()==len(rows)
  root=take(32);acc=blob();pv=blob()
  assert len(acc)==384 and int.from_bytes(acc,'little')<2**3072-1103717
  assert hashlib.blake2b(acc,digest_size=32,key=b'MuHashFinalize').digest()==root
  assert pv==physical(rows),'independent physical bytes differ'
  return dict(rows=len(rows),root=root.hex(),serialized_sha256=sha(acc),physical_sha256=sha(pv),physical_bytes=len(pv),last_key=key(sorted(rows,key=key)[-1]).hex()if rows else '')
 assert take(8)==b'KBUTXCH1' and num()==2
 doc=json.loads((stage/'fixture.json').read_text());cases=[]
 for f in doc['cases']:
  row=num();point=take(32).hex();root=take(32).hex();cnt=num();assert (row,point,root,cnt)==(f['point'],f['point_id'],f['utxo_root'],f['rows'])
  raw=(stage/f'point{row}-wire25.bin').read_bytes();assert sha(raw)==f['wire']['25']
  rows=prior['typed'](prior['unique'](raw)[25]);assert rows==sorted(rows,key=key)
  final=prefix(rows);assert final['root']==root and num()==4
  sizes=[];prefixes=[];i=0
  for _ in range(4):
   z=num();i+=z;sizes.append(z);prefixes.append(prefix(rows[:i]))
  assert i==cnt and prefixes[-1]==final
  assert take(8)==bytes([1])*8
  cases.append(dict(row=row,point=point,commitment=root,wire25=f['wire']['25'],wire34=f['wire']['34'],parts=sizes,prefixes=prefixes,final=final,
   original_controls=['reverse_unique_accepted','duplicate_within_root_refused','duplicate_across_root_refused','wrong_point_refused','interrupted_unstable','missing_outpoint_refused','oversized_script_version_refused','wrong_covenant_hash_refused']))
 assert take(8)==b'KBUTXSYN';point=take(32).hex();assert point=='44'*32;root=take(32).hex()
 for i,idx in enumerate([0,1,2,255,256,257,65535,65536,65537,16777216,16777217,2**32-2,2**32-1]):
  rows.append([bytes([171])*32,idx,100+i,doc['cases'][-1]['daa'],0,0,bytes([81,i]),bytes([90])*32 if i==12 else b''])
 syn=prefix(rows);assert syn['root']==root and take(2)==b'\1\1' and off==len(data)
 result=dict(scope='actual original Custom450 skip-PoW archival p206/p602; synthetic 1000 boundary and 99 received-chunk counter only',reference_output_bytes=len(data),reference_output_sha256=sha(data),prior_fixture_sha256=sha((stage/'fixture.json').read_bytes()),cases=cases,synthetic=dict(point=point,root=root,actual_rows=987,artificial_rows=13,final=syn,original_done_without_empty_accepted=True,original_99_noncanonical_empty_chunks_ack=1),current_authority=False)
 s=json.dumps(result,indent=2,sort_keys=True)+'\n'
 # Tests consume every exact independently compared prefix.
 functions=['namespace kaspa.utxo_prefix','pub struct Golden {pub rows:u64,pub root:Vec<u8>,pub serial:Vec<u8>,pub physical:Vec<u8>,pub bytes:u64,pub last:Vec<u8>}']
 def b(x):return 'hex_bytes(b"'+x+'")'
 def fx(z):return f'Golden{{rows:{z["rows"]},root:{b(z["root"])},serial:{b(z["serialized_sha256"])},physical:{b(z["physical_sha256"])},bytes:{z["physical_bytes"]},last:{b(z["last_key"])}}}'
 functions.append('priv fn hex_bytes(x:[u8])->Vec<u8>{let out:Vec<u8>=[];for i in 0..x.len()/2{let a=x[i*2];let z=x[i*2+1];let hi=if a<58{a-48}else{a-87};let lo=if z<58{z-48}else{z-87};out.push(hi*16+lo)};out}')
 for c in cases:
  i=c['row'];functions += [f'priv fn point{i}()->Vec<u8>{{{b(c["point"])}}}',f'priv fn root{i}()->Vec<u8>{{{b(c["commitment"])}}}',f'priv fn wire{i}()->Vec<u8>{{{b(c["wire25"])}}}',f'priv fn done{i}()->Vec<u8>{{{b(c["wire34"])}}}',f'priv fn parts{i}()->Vec<u64>{{{c["parts"]}}}',f'priv fn golden{i}()->Vec<Golden>{{['+','.join(fx(z)for z in c['prefixes'])+']}']
 functions += [f'priv fn synthetic_golden()->Golden{{{fx(syn)}}}',f'priv fn synthetic_root()->Vec<u8>{{{b(root)}}}']
 v='\n'.join(functions)+'\n'
 for name,t in [('COMPARISON.json',s),('golden.blood',v)]:
  p=H/name
  if write:p.write_text(t)
  else:assert p.read_text()==t,name
 print('exact eleven original accumulators and independently re-encoded physical maps; prefix and synthetic expected pins',sha(data))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--write',action='store_true');x=a.parse_args();main(x.stage,x.write)

"""Independent canonical full archival evidence and selected-path wire vectors.

Uses checksummed already independently derived complete original source receipt.
No heavy cryptographic replay duplicated and no native result used as oracle.
"""
from pathlib import Path
import json,hashlib,sys
H=Path(__file__).resolve().parent;raw=(H.parent/'archive-continuous-pruning-full/source-receipt.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='c35890da9251bfd124fb30cf6ed1ba7f9045db09db949ca6319aad2d4968050e'
r=json.loads(raw);sha=lambda x:hashlib.sha256(x).digest();hx=bytes.fromhex;le=lambda x:x.to_bytes(8,'little');rv=lambda a:le(len(a))+b''.join(le(x)for x in a)
assert r['source_rows']==5000 and r['stats']['declined_source_evaluations']==0
F={x['row']:x for x in r['frames']}
def state(row):
 f=F[row];s=r['states'][str(row)];assert f['root']==s['root'] and f['count']==s['count']
 return le(row)+hx(f['id'])+hx(f['root'])+hx(f['sequence'])+le(f['count'])+hx(s['state_digest'])
w=b'KBFAUD01'+hx(r['source_pin'])+hx(r['frame_digest'])+hx(r['context_digest'])+le(5001)+rv(r['retained'])+le(len(r['changes']))
assert len(r['changes'])==22
for x in r['changes']:
 row=x['row'];w+=le(row)+le(x['selected'])+le(x['old'])+le(x['point'])+state(row)+hx(x['point_id'])+hx(x['point_state']['root'])+hx(x['point_sequence'])
 if x['point']==206:w+=b'\x00'+le(0)+bytes(32)
 else:w+=b'\x01'+le(x['point_state']['count'])+hx(x['point_state']['state_digest'])
w+=state(5000)+b'\x01\x00';assert len(w)==7528
transitions=[]
for a,b in [(4456,4654),(4654,4853),(4853,5000),(5000,4853),(4853,4654),(4654,4456),(4456,5000),(641,645)]:
 l=a;rr=b;removed=[];rev=[]
 while l!=rr:
  if l>rr:removed.append(l);l=F[l]['selected']
  else:rev.append(rr);rr=F[rr]['selected']
 added=rev[::-1];p=b'KBFTRN01'+hx(r['source_pin'])+le(a)+le(b)+le(l)+rv(removed)+rv(added)+state(a)+state(b)
 transitions.append(dict(left=a,right=b,common=l,removed=removed,added=added,pin=sha(p).hex()))
assert transitions[0]['common']==4447 and len(transitions[0]['removed'])==2 and len(transitions[0]['added'])==66
arr=lambda a:'['+','.join(map(str,a))+']'
s='namespace kaspa.full_archive_evidence\n'
for key,value in [('source',hx(r['source_pin'])),('frame_digest',hx(r['frame_digest'])),('context_digest',hx(r['context_digest'])),('wire_pin',sha(w))]:
 s+=f'priv fn expected_{key}()->Vec<u8>{{{arr(value)}}}\n'
s+=f'priv fn expected_retained()->Vec<u64>{{{arr(r["retained"])}}}\n'
s+='fn golden_wire()->Vec<u8>{let out:Vec<u8>=[];let raw=b"'+w.hex()+'";for j in 0..raw.len()/2{let a=raw[2*j];let b=raw[2*j+1];let x=if a<=57{a-48}else{a-87};let y=if b<=57{b-48}else{b-87};out.push((x<<4)|y)};out}\n'
expected=dict(source_receipt_sha256=sha(raw).hex(),source_pin=r['source_pin'],frame_digest=r['frame_digest'],context_digest=r['context_digest'],wire_bytes=len(w),wire_pin=sha(w).hex(),pointer_count=len(r['changes']),last_state=r['states']['5000'],transitions=transitions)
for f,text in [('expected.blood',s),('oracle.json',json.dumps(expected,indent=2)+'\n')]:
 p=H/f
 if '--check'in sys.argv:assert p.read_text()==text,f
 else:p.write_text(text)
print('canonical evidence pin',sha(w).hex(),'size',len(w),'reorg',transitions[0],flush=True)

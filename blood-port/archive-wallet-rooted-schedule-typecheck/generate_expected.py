#!/usr/bin/env python3
"""Read pinned public historical checkpoint in memory, no archive state writes."""
import pathlib,json,hashlib,base64,gzip,sys
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
sha=lambda b:hashlib.sha256(b).hexdigest()
m=json.loads((root/'manifest.json').read_text())['files']['source-receipt.json']
assert m['sha256']=='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'
packed=b''
for c in m['chunks']:
 b=(root/c['file']).read_bytes();assert sha(b)==c['sha256'] and len(b)==c['bytes'];packed+=b
z=base64.b64decode(packed);assert sha(z)==m['compressed_sha256'] and len(z)==m['compressed_bytes']
raw=gzip.decompress(z);assert sha(raw)==m['sha256'] and len(raw)==m['bytes']
x=json.loads(raw)['actual_children']['5000'];s=x['rows'][0]['script'];daa=x['pov']
rows=[r for r in x['rows'] if r['version']==0 and r['script']==s and r['daa']<=daa and daa-r['daa']>=(200 if r['coinbase'] else 10)]
assert len(rows)==6611
def nc(n):
 size=94+52+118*n;return max(size+360+1000*n,size*2)
def run(values,rate):
 # Source-derived independent finite original sweep: fixed count partition
 # follows the original stash boundary of the already tested pure scheduler.
 # Devnet relay surcharge is zero and the standard SDK storage constant
 # is 10^12 (NOT the historical serialized fixture storage parameter).
 stages=0;v=values;txs=[];fees=0
 while True:
  groups=[v[i:i+446]for i in range(0,len(v),446)];outputs=[];first=0
  for i,g in enumerate(groups):
   count=len(g);non=nc(count);fee=max(non*100,non*rate);sv=sum(g);amount=sv-fee
   assert amount>0
   storage=max(0,10**12//amount-sum(10**12//a for a in g))
   standard=max(non,storage)
   assert standard<=500000
   txs.append(dict(stage=stages,kind='Final'if len(groups)==1 else'Edge'if i+1==len(groups)else'Node',
     first=first,count=count,input_value=sv,fee=fee,output_value=amount,
     noncontextual_mass=non,relay_mass=non,contextual_storage=storage,standard_mass=standard))
   outputs.append(amount);first+=count;fees+=fee
  stages+=1
  if len(outputs)==1:
   assert outputs[0]+fees==sum(values)
   return dict(stages=stages,aggregate_fee=fees,final_output=outputs[0],aggregate_mass=sum(t['standard_mass']for t in txs),transactions=txs)
  v=outputs
def q(n,w):return int(n).to_bytes(w,'little')
def record(r):
 script=bytes.fromhex(r['script']);return bytes.fromhex(r['id'])+q(r['index'],4)+q(r['value'],8)+q(r['version'],2)+q(len(script),8)+script+q(r['daa'],8)+bytes([r['coinbase'],0])
cases={}
for label,k in [('wallet_smallest',lambda r:(r['value'],r['id'],r['index'])),('source_key',lambda r:(r['id'],r['index']))]:
 rs=sorted(rows,key=k)[:447];v=[r['value']for r in rs]
 i,j=next((i,i+1)for i in range(445)if v[i]==v[i+1])
 cases[label]={'count':447,'value':sum(v),'rate':0,'fee_profile':'Devnet','order_audit_sha256':sha(b''.join(record(r)for r in rs)),'equal_value_distinct_key_offsets':[i,j],'equal_value_sompi':v[i],**run(v,0)}
assert cases['wallet_smallest']['order_audit_sha256']=='c39b3f85ab50b36786ec3bfd6296aaeedb42728a8f60072e8b4197adc542b389'
assert cases['source_key']['order_audit_sha256']=='f8e8d382b2ac1c04f56df7df7bc151f7287c12b3e47dd54cc0021fa611b8b1da'
assert all(z['aggregate_fee']==50350000 for z in cases.values())
out.write_text(json.dumps({'reference_sha256':m['sha256'],'row':5000,'root':x['root'],'source_scope':'historical Devnet original UTXOs; schedule arithmetic only; not accepted new outputs','cases':cases},indent=2,sort_keys=True)+'\n')

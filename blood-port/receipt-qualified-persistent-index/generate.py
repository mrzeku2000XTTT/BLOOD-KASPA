"""Independent exact original KBAIDX / checkpoint byte oracle.
No Blood output is an input. Read existing compressed public source receipt
without materializing or modifying the reference checkout."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json,struct,zlib
H=Path(__file__).resolve().parent
def h(b):return hashlib.sha256(b).digest()
def pin(p,expected):
 b=p.read_bytes();assert h(b).hex()==expected,p.name
 return b
def le(n,w):return int(n).to_bytes(w,'little')
def rawkey(r):
 n=r['index'];return bytes.fromhex(r['id'])+le(n,max(1,(n.bit_length()+7)//8))
def val(r):
 s=bytes.fromhex(r['script']);return struct.pack('<QHQ',r['value'],r['version'],len(s))+s+struct.pack('<QB',r['daa'],r['coinbase'])+b'\0'
def arr(b):return '['+','.join(map(str,b))+']'
def run(root,rust):
 arc=pin(rust/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 cx=json.loads(pin(root/'archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'))
 tx=json.loads(pin(root/'historical-transaction-replay-extended/source-receipt.json','b1c75eaf914e8d3078ea53e3a6b0380086064689cf6168fcf32e21831d90601a'))['Custom450']
 cp=root/'historical-transaction-replay-later/checkpoints'
 manifest=json.loads(pin(cp/'manifest.json','d935c4e765ad1dd86350e85bf6a528df0a77c78788f5fa44145de1669f073451'))['files']['source-receipt.json']
 packed=b''.join(base64.b64decode(pin(cp/c['file'],c['sha256']).replace(b'\n',b''),validate=True) for c in manifest['chunks'])
 assert h(packed).hex()==manifest['compressed_sha256'] and len(packed)==manifest['compressed_bytes']
 raw=gzip.decompress(packed);assert h(raw).hex()=='4e9fe9cb463c31e93ad651c150f523a7cdb58bc8c0aab03aa3165b121b6a2bec' and len(raw)==manifest['bytes']
 later=json.loads(raw)['Custom450'];assert later['steps']['222']['root']=='c07c545a01c78102e6c900942990972f47868b17b09d91407871f6b32d16df59'
 source=[{k:bytes.fromhex(v) for k,v in x.items()} for x in cx['source_rows'][:222]];frames=cx['frames'][:222]
 genesis=source[0]['header_preimage'][18:50];rows={int(k):v['rows'] for k,v in tx['seeds'].items()}
 rows.update({int(k):v['rows'] for k,v in tx['steps'].items() if int(k)<=221});rows[222]=later['steps']['222']['rows']
 assert sorted(rows)==list(range(211,223))
 def merkle(raw):
  n=int.from_bytes(raw[2:10],'little');p=10
  for _ in range(n):
   count=int.from_bytes(raw[p:p+8],'little');p+=8+32*count
  return raw[p:p+32]
 def block(i):
  s=source[i-1];f=frames[i-1];assert s['id']==bytes.fromhex(f['id'])
  return le(i,4)+le(f['window']['selected'],4)+s['id']+bytes.fromhex(f['declared_utxo_root'])+bytes.fromhex(f['declared_sequence_root'])+merkle(s['header_preimage'])+h(s['header_preimage'])+h(s['body_wire'])+le(f['window']['daa_score'],8)+le(f['blue_score'],8)+bytes.fromhex(f['blue_work'])+le(len(rows[i]) if i in rows else 65535,2)
 def pages(kind,items):
  out=[]
  for at in range(0,len(items),32):
   p=b''.join(items[at:at+32]);n=len(items[at:at+32]);out.append(bytes([kind])+le(at//32,2)+le(n,2)+le(len(p),4)+h(p)+p)
  return out
 def catalogue(last,version):
  blocks=[block(i) for i in range(1,last+1)];assert all(len(x)==242 for x in blocks)
  rev=sorted(s['id']+le(i,4) for i,s in enumerate(source[:last],1))
  versions={}
  for i,state in rows.items():
   if i>last:continue
   for r in state:
    k,v=rawkey(r),val(r);bit=1<<(i-211);prior=versions.get((k,v),0);assert not prior&bit;versions[(k,v)]=prior|bit
  outs=[bytes([len(k)])+le(len(v),4)+le(m,2)+k+v for (k,v),m in sorted(versions.items())]
  bp,rp,op=pages(1,blocks),pages(2,rev),pages(3,outs)
  sd=h(('KBASRC0'+str(version)).encode()+b''.join(s['id']+le(len(s['header_preimage']),4)+s['header_preimage']+le(len(s['body_wire']),4)+s['body_wire'] for s in source[:last]))
  body=('KBAIDX0'+str(version)).encode()+bytes([version])+genesis+h(arc)+sd+le(last,4)+le(211,4)+le(last-210,4)+le(len(bp)+len(rp)+len(op),4)+b''.join(bp+rp+op)
  return body+h(body),h(body),len(versions),[len(bp),len(rp),len(op)]
 cat,cd,count,pages2=catalogue(222,2)
 legacy,old_cd,_,_=catalogue(221,1)
 old_receipt=json.loads(pin(root/'archive-persistent-chain-index/index-receipt.json','2630de53a1bf2302d0c90f963e148a5df280ccd9d90c488090f9bbd799cb7a63'))
 assert old_cd.hex()==old_receipt['catalogue_digest'] and len(legacy)==old_receipt['catalogue_bytes']
 # Original encoder's known digest is a regression control; the v2 result
 # uses the same layouts but explicitly distinct scope.
 def chain(i):
  p=[]
  while i:p.append(i);i=frames[i-1]['window']['selected']
  return [0]+p[::-1]
 def path(row):
  c=chain(row);return h(b'KBAPATH1'+le(len(c),4)+b''.join(genesis if i==0 else source[i-1]['id'] for i in c))
 def root_hash(i):return bytes.fromhex(frames[i-1]['declared_utxo_root'])
 def seq(i):return bytes.fromhex(frames[i-1]['declared_sequence_root'])
 def image(row,rev):
  i=source[row-1]['id'];marker=b'KBAMRK02'+cd+le(row,4)+path(row)+i+root_hash(row)+seq(row)+le(len(rows[row]),2)
  top=le(len(chain(row))-1,8)
  p=sorted([(b'\x1b'+rawkey(r),val(r)) for r in rows[row]]+[(bytes([20])+top,i),(bytes([21])+i,top),(bytes([22]),top),(bytes([28,1]),marker)])
  body=b'KBP10DB!'+bytes([1])+le(rev,8)+le(len(p),4)+b''.join(struct.pack('<HI',len(k),len(v))+k+v for k,v in p)
  return body+le(zlib.crc32(body)&0xffffffff,4)
 assert len(rows[220])==217 and len(rows[222])==224
 old=set((rawkey(r),val(r)) for r in rows[220]);new=set((rawkey(r),val(r)) for r in rows[222]);sib=set((rawkey(r),val(r)) for r in rows[221])
 assert new==sib
 tips=[220,222,221,222]
 result={'catalogue_digest':cd.hex(),'catalogue_bytes':len(cat),'legacy_catalogue_digest':old_cd.hex(),'legacy_catalogue_bytes':len(legacy),'versions':count,'pages':pages2,'archived_tip_rows':tips,'before_utxos':len(old),'after_utxos':len(new),'remove':len(old-new),'add':len(new-old),'same_root_sibling_diff':len(new^sib),'original_prior_root':root_hash(220).hex(),'original_next_root':root_hash(222).hex(),'original_next_sequence':seq(222).hex(),'path_digests':[path(t).hex() for t in tips],'images':[h(image(t,j)).hex() for j,t in enumerate(tips)]}
 parts={'cat_digest':cd,'legacy_digest':old_cd,'root220':root_hash(220),'root222':root_hash(222),'seq222':seq(222),'id220':source[219]['id'],'id221':source[220]['id'],'id222':source[221]['id']}
 for j,t in enumerate(tips):parts['path'+str(j)]=path(t);parts['image'+str(j)]=h(image(t,j))
 src='namespace kaspa.archiveindex\n'+''.join('fn '+n+'()->Vec<u8>{'+arr(b)+'}\n' for n,b in parts.items())
 src+='fn exact_cat_bytes()->u64{'+str(len(cat))+'}\nfn exact_versions()->u64{'+str(count)+'}\nfn exact_pages()->[u64;3]{'+arr(pages2)+'}\nfn expected_state_remove()->u64{'+str(len(old-new))+'}\nfn expected_state_add()->u64{'+str(len(new-old))+'}\n'
 # Keep the legacy bytes out of Blood source; use exact old digest as
 # independent check and mutate only a private diagnostic byte copy.
 return src,json.dumps(result,indent=2,sort_keys=True)+'\n'
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=Path,required=True);p.add_argument('--rust',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args();src,rec=run(a.blood_port,a.rust)
 for name,text in [('index_vectors.blood',src),('oracle.json',rec)]:
  f=H/name
  if a.check:assert f.read_text()==text
  else:f.write_text(text)
 print(json.loads(rec))

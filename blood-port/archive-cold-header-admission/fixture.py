"""Materialize immutable actual original headers; no network/source nonce search."""
from pathlib import Path
import argparse,gzip,hashlib,json,sys
H=Path(__file__).resolve().parent;P=H.parent
B=P/'tn10-header-bundle-context';A=P/'archive-post-elected-header-context'
sha=lambda x:hashlib.sha256(x).hexdigest()
le=lambda n,w=8:int(n).to_bytes(w,'little')
def hb(h,override=False):
 b=le(h['version'],2)+le(len(h['parents']))
 for l in h['parents']:b+=le(len(l['parentHashes']))+b''.join(bytes.fromhex(x)for x in l['parentHashes'])
 b+=b''.join(bytes.fromhex(h[k])for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])
 b+=le(0 if override else h['timestamp'])+le(h['bits'],4)+le(0 if override else h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 w=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0');return b+le(len(w))+w+bytes.fromhex(h['pruningPoint'])
def unpack(data):
 assert data[:8]==b'KBPFAU01';n=int.from_bytes(data[8:16],'little');p=16;out=[]
 for i in range(n):
  id=data[p:p+32];size=int.from_bytes(data[p+32:p+40],'little');pre=data[p+40:p+40+size];p+=40+size
  assert hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).digest()==id
  out.append((id,pre))
 assert p==len(data);return out
def raw_fields(pre):
 n=int.from_bytes(pre[2:10],'little');p=10;parents=[]
 for j in range(n):
  count=int.from_bytes(pre[p:p+8],'little');p+=8;parents.append([pre[p+i*32:p+(i+1)*32].hex()for i in range(count)]);p+=count*32
 p+=96;return int.from_bytes(pre[:2],'little'),parents,p,int.from_bytes(pre[p:p+8],'little'),int.from_bytes(pre[p+8:p+12],'little'),int.from_bytes(pre[p+12:p+20],'little'),int.from_bytes(pre[p+20:p+28],'little'),int.from_bytes(pre[p+28:p+36],'little')
def cases():
 out=[]
 # status: absent0 invalid1 header2 valid3 pending4 disqualified5.
 def add(row,**kw):
  n=2 if row<650 else 5
  x=dict(row=row,cut=604 if n==2 else 656,old=604 if n==2 else 656,point=0,strict=0,own=0,status=[2]*n,pending=0,body=0,clock=1231009000000,omit=65535,version=0,daa=0,bits=0,score=0)
  x.update(kw);x['case']=len(out);out.append(x)
 for row in [605,606,607,657,658,659]:add(row)
 for row in [605,606,607,657,658,659]:add(row,strict=1)
 add(605,pending=1,own=1)
 add(605,own=1)
 add(605,own=2,clock=0,body=1,strict=1)
 add(657,own=3,body=1,strict=1)
 add(605,clock=0)
 add(605,status=[0,1])
 add(605,status=[0,0])
 add(657,status=[2,2,2,2,2],body=1)
 add(605,status=[0,0],strict=1)
 add(605,omit=604) # root-bound model requires inverse edge; upstream header validation does not.
 add(605,daa=1,bits=1,score=1)
 add(657,bits=1,score=1)
 add(605,score=1)
 add(605,version=1,status=[0,0])
 add(657,pending=2,own=1)
 add(657,status=[5,4,3,2,2])
 return out
def main(prior,out,write=False):
 out.mkdir(parents=True,exist_ok=True);f=json.load(open(A/'FIXTURES.json'));d=(prior/'headers.bin').read_bytes();assert sha(d)==f['header_pin'];arch=unpack(d);lookup={int(x['row']):x for x in f['actual_rows']}
 rc=json.load(open(B/'source-receipt.json'));projection=gzip.decompress((B/'public-header-bundle.json.gz').read_bytes());j=json.loads(projection);assert sha((B/'public-header-bundle.json.gz').read_bytes())==rc['projection_sha256']
 assert j['original_batch_sha256']==rc['original_batch_sha256'];first=P/'live-header-fixtures/fixtures/tn10-getblocks.json';assert sha(first.read_bytes())==j['pinned_first_five_sha256']
 for x,y in zip(j['rows'][:5],json.load(open(first))['capture']['response']['blocks']):assert x==dict(id=y['verboseData']['hash'],header=y['header'])
 # Previously independently generated immutable fixed proof oracle (all 251).
 pr=rc['fixtures']['actual_full']['proofs'];assert len(pr)==len(j['rows'])==251
 cur=b'KBCOLDT1'+le(len(pr));ct=[]
 for i,(x,y)in enumerate(zip(j['rows'],pr)):
  id=bytes.fromhex(x['id']);h=x['header'];pre=hb(h);assert hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).digest()==id
  assert x['id']==y['hash'] and hashlib.blake2b(hb(h,True),key=b'BlockHash',digest_size=32).hexdigest()==y['pre']
  proof=bytes.fromhex(y['pow']);ver,ps,_,ts,bits,nonce,daa,score=raw_fields(pre);assert max(0,250-int.from_bytes(proof,'little').bit_length())==y['level'];assert all(q!='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370' for q in ps[0])
  e=bits>>24;m=bits&0x7fffff;target=m>>(8*(3-e)) if e<=3 else m<<(8*(e-3));assert int.from_bytes(proof,'little')<=target
  cur+=id+le(len(pre))+pre;ct.append((i,id.hex(),ver,ts,bits,nonce,proof.hex(),len(ps[0]),*ps[0]))
 (out/'current.bin').write_bytes(cur)
 sys.path.insert(0,str(B));import pow_oracle
 cc=[]
 for x in cases():
  id,pre=arch[x['row']];ver,ps,p,ts,bits,nonce,daa,score=raw_fields(pre);expected=lookup[x['row']];assert id.hex()==expected['id'];proof=expected['pow']
  if any(x[k] for k in ('version','daa','bits','score')):
   ver=1 if x['version'] else ver;bits+=x['bits'];daa+=x['daa'];score+=x['score'];raw=bytearray(pre);raw[:2]=le(ver,2);raw[p+8:p+12]=le(bits,4);raw[p+20:p+28]=le(daa);raw[p+28:p+36]=le(score);id=hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest();raw[p:p+8]=b'\0'*8;raw[p+12:p+20]=b'\0'*8
   uid=hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest();value,_=pow_oracle.pow_value(uid,ts,nonce);proof=value.hex()
  cc.append((*[x[k]for k in ('case','row','cut','old','point','strict','own','pending','body','clock','omit')],ver,ts,bits,nonce,daa,score,id.hex(),proof,len(x['status']),*x['status']))
 lines=['KBCOLD01',str(len(cc))]+[' '.join(map(str,x))for x in cc]+[str(len(ct))]+[' '.join(map(str,x))for x in ct]
 ref='\n'.join(lines)+'\n';(out/'cold-reference.txt').write_text(ref)
 z=dict(scope='Original immutable archive six siblings, explicit modeled status/queue/payload/mutated claim controls. Actual prior current TN10 251-header projection and exact first five pins; no new network.',archive_header_sha256=sha(d),prior_post=sha((A/'PACKAGE-SHA256.txt').read_bytes()),current_source_sha256=rc['projection_sha256'],current_proof_receipt_sha256=sha((B/'source-receipt.json').read_bytes()),current_capture_batch_sha256=j['original_batch_sha256'],first_five_sha256=j['pinned_first_five_sha256'],current_wire_sha256=sha(cur),current_wire_size=len(cur),reference_input_sha256=sha(ref.encode()),current_rows=251,current_direct_counts=[x[7] for x in ct],current_pow_transcript_sha256=sha(b"".join(bytes.fromhex(x["hash"])+bytes.fromhex(x["pow"]) for x in pr)),archive_case_pow=[x[-2-len(cases()[i]["status"])] for i,x in enumerate(cc)],cases=cases())
 t=json.dumps(z,indent=2,sort_keys=True)+'\n';p=H/'FIXTURES.json';p.write_text(t)if write else None
 if not write:assert p.read_text()==t
 print('actual current 251, archive cases',len(cc), 'fixture',z['reference_input_sha256'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();main(a.prior,a.out,a.write)

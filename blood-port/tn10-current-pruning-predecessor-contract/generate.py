"""Independent original canonical capture extraction and source contract evidence."""
from pathlib import Path
import hashlib,json,gzip,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda v,n=8:int(v).to_bytes(n,'little');hx=bytes.fromhex
GEN='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
SOURCE='6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac'
A='2607c4629fe3eddad4e957247c6955358fc96e04'
def hb(h):
 data=le(h['version'],2)+le(len(h['parents']))
 for lev in h['parents']:data+=le(len(lev['parentHashes']))+b''.join(map(hx,lev['parentHashes']))
 data+=b''.join(map(hx,[h[k] for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment')]))
 data+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 w=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0');return data+le(len(w))+w+hx(h['pruningPoint'])
def generate(out=None,write=False):
 p=P/'tn10-header-bundle-context/public-header-bundle.json.gz';raw=p.read_bytes();assert sha(raw)==SOURCE
 s=json.loads(gzip.decompress(raw));rows=s['rows'];assert len(rows)==251
 old=P/'live-header-fixtures/fixtures/tn10-getblocks.json';assert sha(old.read_bytes())==s['pinned_first_five_sha256']
 for i,b in enumerate(json.load(open(old))['capture']['response']['blocks']):assert rows[i]==dict(id=b['verboseData']['hash'],header=b['header'])
 res=[]
 for n in (32,251):
  r=rows[:n];b=bytearray(b'KBTN1001'+le(n));ids={x['id'] for x in r};d=set();hi=set();pp=set()
  for x in r:
   h=x['header'];v=hb(h);assert hashlib.blake2b(v,key=b'BlockHash',digest_size=32).hexdigest()==x['id'];b+=hx(x['id'])+le(len(v))+v
   for i,p in enumerate(h['parents']):
    for y in p['parentHashes']:
     if y not in ids:(d if i==0 else hi).add(y)
   if h['pruningPoint'] not in ids:pp.add(h['pruningPoint'])
  assert len(d)==5 and len(hi)==41 and len(pp)==1 and next(iter(pp))!=GEN
  t=r[-1];h=t['header'];p=sha(b)
  if n==251:assert p=='f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1'
  res.append(dict(count=n,pin=p,clock_ms=max(int(x['header']['timestamp']) for x in r),relay_id=t['id'],declared_pruning=h['pruningPoint'],relay_work_be=int(h['blueWork'],16).to_bytes(24,'big').hex(),relay_score=int(h['blueScore']),relay_daa=int(h['daaScore']),missing_direct=sorted(d),missing_higher=sorted(hi),missing_points=sorted(pp)))
  if out:(out/f'capture{n}.bin').write_bytes(b)
 receipt=dict(scope='Prior authorized public projection; endpoint/time not independently confirmed; exact first five original headers match. No current proof or local consensus status.',rust_commit=A,source_projection_sha256=SOURCE,original_batch_sha256=s['original_batch_sha256'],cases=res)
 path=H/'FIXTURES.json';txt=json.dumps(receipt,indent=2)+'\n'
 if write:path.write_text(txt)
 else:assert path.read_text()==txt
 pinstr='namespace kaspa.tn10_pruning_predecessor\n'
 for r in res:
  for k in ('pin','relay_id','declared_pruning','relay_work_be'):
   pinstr+=f'priv fn {k}{r["count"]}()->Vec<u8>{{{list(hx(r[k]))}}}\n'
  for k in ('clock_ms','relay_score','relay_daa'):
   pinstr+=f'priv fn {k}{r["count"]}()->u64{{{r[k]}}}\n'
  # Distinct exact IDs, independently checked with set membership in native.
  for k in ('missing_direct','missing_higher','missing_points'):
   pinstr+=f'priv fn {k}{r["count"]}()->Vec<Vec<u8>>{{{[list(hx(z)) for z in r[k]]}}}\n'
 path=H/'pins.blood'
 if write:path.write_text(pinstr)
 else:assert path.read_text()==pinstr
 print('Independent capture exact 32/251 canonical IDs and missing point/direct/higher, source',SOURCE)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);a.add_argument('--write',action='store_true');o=a.parse_args()
 if o.emit:o.emit.mkdir(parents=True,exist_ok=True)
 generate(o.emit,o.write)

#!/usr/bin/env python3
"""Independent immutable archive locator and full-header field oracle."""
from pathlib import Path
import hashlib,struct,json,sys
C,A=(Path(x).resolve()for x in sys.argv[1:3])
h=lambda b:hashlib.sha256(b).hexdigest()
data=A.read_bytes();prior=json.loads((C/'REFERENCE-RECEIPT.json').read_text());assert h(data)==prior['archive_sha']=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
assert len(data)==708426 and data[:8]==b'KBPFAU01' and int.from_bytes(data[8:16],'little')==1200
rows={x['row']:x for x in prior['records']};out=[];p=16
for i in range(1200):
 off=p;id=data[p:p+32];n=int.from_bytes(data[p+32:p+40],'little');raw=data[p+40:p+40+n];p+=40+n
 assert len(raw)==n and hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==id
 if i not in rows:continue
 e=rows[i];assert id.hex()==e['id'] and h(raw)==e['source_sha'] and n==e['source_size']
 ver,count=struct.unpack_from('<HQ',raw,0);parents=[];t=10
 for _ in range(count):
  size,=struct.unpack_from('<Q',raw,t);t+=8;ps=[raw[t+j*32:t+(j+1)*32].hex()for j in range(size)];t+=size*32;parents.append(ps)
 root,acc,utxo=[raw[t+j*32:t+(j+1)*32].hex()for j in range(3)];t+=96
 ts,bits,nonce,daa,blue=struct.unpack_from('<QIQQQ',raw,t);t+=36
 size,=struct.unpack_from('<Q',raw,t);t+=8;work=raw[t:t+size].rjust(24,b'\0').hex();t+=size;point=raw[t:t+32].hex();t+=32
 assert t==len(raw) and struct.pack('<QQIQ',daa,ts,bits,blue).hex()==e['value']
 out.append(dict(row=i,id=id.hex(),frameOffset=off,preimageOffset=off+40,preimageBytes=n,preimageSha=h(raw),header=dict(version=ver,parentsByLevel=parents,hashMerkleRoot=root,acceptedIdMerkleRoot=acc,utxoCommitment=utxo,timestamp=ts,bits=bits,nonce=nonce,daa=daa,blue=blue,blueWorkBE=work,pruningPoint=point)))
assert p==len(data) and len(out)==13
print(json.dumps(dict(sourceSha=h(data),sourceBytes=len(data),sourceRows=1200,records=out),sort_keys=True,indent=2))

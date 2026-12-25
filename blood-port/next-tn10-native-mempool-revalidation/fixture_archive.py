"""Re-encode exact archived source bodies, no online queries or synthesis."""
from pathlib import Path
import os,hashlib,json,importlib.util,subprocess,argparse
H=lambda x:hashlib.sha256(x).digest();sha=lambda x:H(x).hex();le=lambda x,n:int(x).to_bytes(n,'little')
def generate(src,oracle,protoc,out):
 P=src/'blood-port';os.environ['BLOOD_RESTORED_PORT_ROOT']=str(P);assert sha(oracle.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
 s=importlib.util.spec_from_file_location('archive',oracle);b=importlib.util.module_from_spec(s);s.loader.exec_module(b);h=b.h;heads,bodies,meta=b.sources();assert meta['sha256']=='14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'
 proto=src/'protocol/p2p/proto/messages.proto';assert sha(proto.read_bytes())=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
 out.mkdir();rows=[21,37,62,65];r=b'KBNMPAR1'+le(len(rows),2);info=[]
 def enc(body):return subprocess.check_output([str(protoc),'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=body.encode())
 for i in rows:
  hd=heads[i];x=hd['header'];q=bodies[i];raws=list(map(bytes.fromhex,q['preimages']));ts=[b.parse_tx(raw)for raw in raws]
  full=[b.b2(raw,b'TransactionHash')for raw in raws];ids=[b.txid(t)for t in ts];root=b.merkle(full)
  assert b.b2(h.canonical(x)[0],b'BlockHash').hex()==hd['id']==q['id'] and root.hex()==x['hashMerkleRoot'] and [z.hex()for z in full]==q['full_hashes'] and [z.hex()for z in ids]==q['transaction_ids']
  wire=enc('ibdBlock { header { '+h.headertext(x)+' } '+' '.join('transactions { '+b.txtext(t)+' }'for t in ts)+' } response_id:23')
  r+=le(i,2)+bytes.fromhex(hd['id'])+le(len(wire),4)+wire
  info.append(dict(row=i,id=hd['id'],root=root.hex(),count=len(ts),wirePin=sha(wire),wireBytes=len(wire),headerPin=sha(h.canonical(x)[0]),bodyDigest=sha(b'BTN10BODY1'+bytes.fromhex(hd['id'])+le(len(raws),8)+b''.join(le(len(z),8)+z for z in raws))))
 (out/'archive.bin').write_bytes(r);j=dict(scope='exact reconstructed original TN10 archived headers/body transactions, not current state or accepted UTXOs',archiveSourcePin=meta['sha256'],archiveBundlePin=sha(r),bytes=len(r),rows=info);(out/'ARCHIVE-RECEIPT.json').write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','oracle','protoc','out'):p.add_argument(n,type=Path)
 a=p.parse_args();generate(a.source,a.oracle,a.protoc,a.out)

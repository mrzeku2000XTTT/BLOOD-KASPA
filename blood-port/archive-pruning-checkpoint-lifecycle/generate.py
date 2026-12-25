"""Independent real archive pruning chunk, existing journal and marker oracle."""
from pathlib import Path
import sys,runpy,hashlib,struct,zlib,json,shutil,subprocess,itertools
HERE=Path(__file__).resolve().parent;PORT=HERE.parent;ROOT=PORT.parent;P=PORT/'archive-pruning-startup-plan';SCHEMA=ROOT/'protocol/p2p/proto'
old=sys.argv;sys.argv=[str(P/'generate.py'),'--check'];a=runpy.run_path(str(P/'generate.py'));sys.argv=old
# Only original independently verified public header and exact typed UTXO roster.
h=a['h'];phy=a['phy'];wire=a['wire'];pin=a['pin'];sha=lambda b:hashlib.sha256(b).digest();le=lambda n,k=8:n.to_bytes(k,'little');hx=bytes.fromhex
proto=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert proto
q=lambda b:'"'+''.join(f'\\{x:03o}' for x in b)+'"'
def hashtext(name,b):return f'{name} {{ bytes: {q(b)} }}'
levels=[[hx(x) for x in l] for l in h['parentsByLevel']];cum=0
text=[f'version: {h["version"]}',f'timestamp: {h["timestamp"]}',f'bits: {h["bits"]}',f'nonce: {h["nonce"]}',f'daaScore: {h["daaScore"]}',f'blueScore: {h["blueScore"]}',f'blueWork: {q(hx(h["blueWork"]))}']
text.extend(hashtext(k,hx(h[k])) for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint'])
for lv,g in itertools.groupby(levels):
 cum+=sum(1 for _ in g);text.append(f'parents {{ cumulativeLevel: {cum} '+ ' '.join(hashtext('parentHashes',x) for x in lv)+' }')
def pack(kind,text):return subprocess.check_output([proto,f'-I{SCHEMA}','--encode=protowire.'+kind,'p2p.proto'],input=text.encode('ascii'))
head=pack('BlockHeader',' '.join(text))
def pair(row):
 id=row[:32];ix,daa,amt,coin,v,n=struct.unpack('<IQQBHQ',row[32:63]);script=row[63:63+n];assert len(row)==63+n and coin==1
 return f'outpointAndUtxoEntryPairs {{ outpoint {{ transactionId {{ bytes: {q(id)} }} index: {ix} }} utxoEntry {{ amount: {amt} scriptPublicKey {{ script: {q(script)} version: {v} }} blockDaaScore: {daa} isCoinbase: true }} }}'
chunk=pack('PruningPointUtxoSetChunkMessage','\n'.join(pair(raw) for _,_,raw in phy))
def crc(b):return le(zlib.crc32(b),4)
def image(rows):
 rows=sorted(rows);b=b'KBP10DB!'+bytes([1])+le(0)+le(len(rows),4)
 for k,v in rows:b+=le(len(k),2)+le(len(v),4)+k+v
 return b+crc(b)
mirror=[(b'\x1b'+k[1:],v) for k,v,_ in phy]
import_image=image(mirror)
artifact=b'KBPPRN01'+bytes([1])+le(len(head),4)+le(len(chunk),4)+le(len(import_image),4)+head+chunk+import_image;artifact+=crc(artifact)
# Exactly existing journal codec shape, with unique archive-only marker; no
# actual virtual marker, pruning active pointer or invented stable flags.
marker=b'KBPARC01'+pin+sha(artifact)+le(len(wire))+wire
checkpoint=image(mirror+[(b'\x1c\x01',marker)])
wal=b'KBPWAL01'+le(0)+crc(checkpoint[:-4]);wal+=crc(wal)
receipt=dict(scope='archive-only mirrored pruning checkpoint; actual pruning import publish unauthorized',point=206,actual_pruning_prefix=11,local_mirror_prefix=27,marker_key='1c01',head_wire=head.hex(),head_sha256=sha(head).hex(),
 canonical_chunk_bytes=len(chunk),canonical_chunk_sha256=sha(chunk).hex(),import_artifact_bytes=len(artifact),import_artifact_sha256=sha(artifact).hex(),
 checkpoint_bytes=len(checkpoint),checkpoint_sha256=sha(checkpoint).hex(),marker_bytes=len(marker),marker_sha256=sha(marker).hex(),wal_bytes=len(wal),wal_sha256=sha(wal).hex(),
 startup_pin=pin.hex(),startup_wire_sha256=sha(wire).hex(),root=a['r']['root'],row_count=198,checkpoint_records=199,first_key=mirror[0][0].hex(),first_value=mirror[0][1].hex(),network_authority=False,
 sources={f:sha((PORT/f).read_bytes()).hex() for f in ['archive-pruning-startup-plan/startup.blood','archive-pruning-startup-plan/source-receipt.json','pruning-utxo-import/importer.blood','pruning-utxo-import/chunk.blood','utxo-persistence/codec.blood','storage-journal/journal.blood','storage-journal/disk.blood']})
for name,body in [('source-receipt.json',json.dumps(receipt,indent=2)+'\n')]:
 p=HERE/name
 if '--check'in sys.argv:assert p.read_text()==body
 else:p.write_text(body)
print('actual journal mirror',len(checkpoint),'bytes',sha(checkpoint).hex(),'WAL',sha(wal).hex(),'import',sha(artifact).hex())

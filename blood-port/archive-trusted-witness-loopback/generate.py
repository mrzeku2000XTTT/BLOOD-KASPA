#!/usr/bin/env python3
"""Independent pinned original archive trusted-data metadata/body/protobuf plan."""
from pathlib import Path
import sys,runpy,subprocess,gzip,json,hashlib,argparse,shutil
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent
sys.dont_write_bytecode=True
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path);o=a.parse_args()
argv=sys.argv;sys.argv=['generate.py','--check'];c=runpy.run_path(str(P/'trusted-pruning-window-cover/generate.py'));sys.argv=argv
g=runpy.run_path(str(P/'archive-ibd-witness-loopback/generate.py'),run_name='archive_trusted_oracle')
z=c['results'][0];assert z['point']==206 and z['frontier']==657 and len(z['anticone'])==7 and len(z['header_only_tail'])==43 and len(z['retained_metadata'])==77 and len(z['legacy_metadata'])==28
sha=lambda b:hashlib.sha256(b).digest();le=g['le'];fld=g['fld'];env=g['env'];pro=c['proto'];source=c['archive'];ids=c['ids'];pre=c['raws'];q=c['hp']['quote'];gtext=c['ghost_text'];ht=c['header_txt'];pack=lambda typ,t:subprocess.check_output([pro,f'-I{c["schema"]}',f'--encode=protowire.{typ}','p2p.proto'],input=t.encode())
desc='87319e6b7c30e6733d52779d64950dee1f661839316074ea2a935584d012ed06'
proof=json.loads((P/'archive-pruning-proof-descriptor-builder/source-receipt.json').read_text());assert desc in str(proof)
with gzip.open(c['source'],'rt') as f:
 cfg=json.loads(next(f));rows=[json.loads(next(f)) for _ in range(658)]
assert cfg['skip_proof_of_work']
history=pack('PruningPointsMessage',' '.join('headers { '+ht(i)+' }' for i in [0,206]))
chunks=[bytes.fromhex(x) for x in z['chunks']]
legacy=pack('TrustedDataMessage',' '.join('daaWindow { header { '+ht(i)+' } ghostdagData { '+gtext(i)+' } }' for i in z['retained_metadata'][::-1])+' '+' '.join('ghostdagData { '+c['hp']['hash_text']('hash',ids[i])+' ghostdagData { '+gtext(i)+' } }' for i in z['legacy_metadata'][::-1]))
assert legacy.startswith(b''.join(chunks))
txpre=g['defs'](P/'cli-replay/replay_go_bodies.py',{'tx'},{'q':le,'h':bytes.fromhex,'var':lambda x:le(len(x))+x})['tx']
txid=g['defs'](P/'block-body-validation/generate.py',{'txid'},{'q':le,'var':lambda x:le(len(x))+x,'blake':lambda x,k:hashlib.blake2b(x,key=k,digest_size=32).digest(),'keyed':g['keyed']})['txid']
def merkle(fs):
 while len(fs)>1:fs=[hashlib.blake2b(fs[i]+(fs[i+1] if i+1<len(fs) else bytes(32)),key=b'MerkleBranchHash',digest_size=32).digest() for i in range(0,len(fs),2)]
 return fs[0]
entries=[];reports=[];bodyfiles=[]
for i in z['anticone']+z['header_only_tail']:
 full=i in z['anticone'];txs=rows[i]['transactions'] if full else []
 fs=[hashlib.blake2b(txpre(t),key=b'TransactionHash',digest_size=32).digest()for t in txs]
 if full:assert len(txs)>0 and merkle(fs)==bytes.fromhex(rows[i]['header']['hashMerkleRoot'])
 b=pack('BlockWithTrustedDataV4Message','block { header { '+ht(i)+' } '+' '.join('transactions { '+g['encode_tx'](t)+' }' for t in txs)+' }')
 entries.append(b);reports.append(dict(row=i,hash=ids[i].hex(),header_sha=sha(pre[i]).hex(),full=full,entry_sha=sha(b).hex(),entry_bytes=len(b),transactions=len(txs),ids=[txid(t).hex()for t in txs],full_hashes=[f.hex()for f in fs]))
 if full:bodyfiles.append(b)
assert len(entries)==50
cases={11:[(47,history)]+[(66,x)for x in chunks]+[(67,b'')]+[(51,x)for x in entries]+[(37,b'')],10:[(47,history),(52,legacy)]+[(51,x)for x in entries]+[(37,b'')]}
meta=b'KBTRWM01';payload={};events={}
for proto,frames in cases.items():
 meta+=le(len(frames));wire=b'KBTRWP01'+le(len(frames));ev=[dict(direction='send',field=40,request_id=0,response_id=0,sha256=sha(env(40)).hex(),bytes=len(env(40)))]
 for f,b in frames:
  raw=env(f,b);assert len(raw)<262144
  decoded=subprocess.check_output([pro,f'-I{c["schema"]}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
  meta+=le(f)+le(len(raw))+sha(raw)
  wire+=le(len(raw))+raw
  ev.append(dict(direction='recv',field=f,request_id=0,response_id=0,sha256=sha(raw).hex(),bytes=len(raw)))
 payload[str(proto)]=wire;events[str(proto)]=ev
pins=dict(archive_sha=sha(source).hex(),cover_sha=z['cover_digest'],metadata_sha=z['metadata_digest'],chunk_pin=z['wire_pin'],descriptor_sha=desc,plan_sha=sha(meta).hex(),point_sha=ids[206].hex(),genesis_sha=ids[0].hex(),producer11_sha=sha(payload['11']).hex(),producer10_sha=sha(payload['10']).hex())
pintext='namespace kaspa.archive_trusted_wire\n'+''.join(f'priv fn {k}()->Vec<u8>{{{list(bytes.fromhex(v))}}}\n' for k,v in pins.items())
doc=dict(scope='Original actual Custom450 complete skip-PoW archive reconstruction; no recorded historical ordinary peer traffic/current authority',pins=pins,point=206,relay=657,history=[0,206],full_rows=z['anticone'],tail_rows=z['header_only_tail'],metadata_rows=z['retained_metadata'],legacy_rows=z['legacy_metadata'],metadata_chunk_sizes=[len(x) for x in chunks],missing_pmt_occurrences=sum(len(w['missing_pmt_metadata']) for w in z['windows']),rows=reports,cases=events,protoc=subprocess.check_output([pro,'--version'],text=True).strip())
for path,value in [(D/'common/pins.blood',pintext),(D/'FIXTURES.json',json.dumps(doc,indent=2)+'\n')]:
 if o.write:path.write_text(value)
 else:assert path.read_text()==value,path
if o.emit:
 o.emit.mkdir(parents=True,exist_ok=True)
 (o.emit/'archive.bin').write_bytes(source);(o.emit/'plan.bin').write_bytes(meta)
 for proto,v in payload.items():(o.emit/f'producer{proto}.bin').write_bytes(v)
print('exact archive trusted point206: 7 full + 43 tail, DAA77, legacy28, v11 3 chunks, v10 legacy, independent original metadata and body roots, no live adoption',flush=True)

"""Materialize only exact public historical source bytes for native archive review."""
import argparse,base64,gzip,hashlib,json,runpy
from pathlib import Path
H=lambda x:hashlib.sha256(x).hexdigest();le=lambda n,w:int(n).to_bytes(w,'little');hx=bytes.fromhex
def fixture(source,qualification,out):
 P=source/'blood-port';cp=P/'historical-indexed-state-replay/checkpoints';mf=json.loads((cp/'manifest.json').read_bytes())['files']['source-receipt.json']
 compressed=[]
 for x in mf['chunks']:
  b=(cp/x['file']).read_bytes();assert H(b)==x['sha256'] and len(b)==x['bytes'];compressed.append(base64.b64decode(b))
 z=b''.join(compressed);assert H(z)==mf['compressed_sha256']
 raw=gzip.decompress(z);assert len(raw)==mf['bytes'] and H(raw)==mf['sha256']=='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'
 prior=json.loads(raw);f=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert H(f.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(f,'rt') as rd:cfg=json.loads(next(rd));hist=[json.loads(next(rd))for _ in range(692)]
 assert cfg==prior['config'] and cfg['skip_proof_of_work'] and cfg['blockrate']['ghostdag_k']==20 and cfg['storage_mass_parameter']==10000
 codec=P/'cli-replay/replay_go_bodies.py';assert H(codec.read_bytes())=='4aa516070cebf0e8695c71dc25ab6d3b0a3e6ebe723cea04af3922b738d660c3';c=runpy.run_path(str(codec),run_name='source_archive_codec');hashd=c['hashd']
 def header(h):
  out=le(h['version'],2)+le(len(h['parentsByLevel']),8)
  for lv in h['parentsByLevel']:out+=le(len(lv),8)+b''.join(hx(x)for x in lv)
  w=hx(h['blueWork']).lstrip(b'\0');out+=b''.join(hx(h[k])for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])+le(h['timestamp'],8)+le(h['bits'],4)+le(h['nonce'],8)+le(h['daaScore'],8)+le(h['blueScore'],8)+le(len(w),8)+w+hx(h['pruningPoint']);assert hashd(out,b'BlockHash').hex()==h['hash'];return out
 rows=prior['selected_seeds']['688']['rows'];expected=prior['actual_children']['691'];order=expected['merges'];assert len(rows)==1158 and expected['row_count']==1164 and order==[688,690,687,689]
 raw=b'KBNHA251'+le(5,2);block_info=[]
 for n in order+[691]:
  b=hist[n];hd=header(b['header']);tx=[c['tx'](t)for t in b['transactions']];full=[hashd(t,b'TransactionHash')for t in tx];assert c['merkle'](full).hex()==b['header']['hashMerkleRoot']
  raw+=le(n,2)+le(len(hd),4)+hd+le(len(tx),2)+b''.join(le(len(t),4)+t for t in tx)
  block_info.append(dict(row=n,id=b['header']['hash'],root=b['header']['utxoCommitment'],acceptedRoot=b['header']['acceptedIdMerkleRoot'],headerSha=H(hd),bodyMerkle=b['header']['hashMerkleRoot'],fullHashes=[x.hex()for x in full],canonicalPins=[H(t)for t in tx],daa=b['header']['daaScore'],blue=b['header']['blueScore']))
 def row(r):
  assert not r.get('covenant_id') and r['version']<2**16 and len(hx(r['id']))==32;script=hx(r['script'])
  return hx(r['id'])+le(r['index'],4)+le(r['value'],8)+le(r['version'],2)+le(len(script),4)+script+le(r['daa'],8)+bytes([int(r['coinbase']),0])
 raw+=le(len(rows),4)+b''.join(row(r)for r in rows)
 assert H(raw)=='16c3d27a8ba7d3b302fced64b9036e575bc7418643fd71159c2ecfaa0409d617' and len(raw)==114512
 suffix=qualification.read_bytes();assert len(suffix)==437582 and H(suffix)=='438f78a377f459062a3cc976dc602b32660f30b6bb120ac4b1b2a17ff077574c'
 raw+=le(len(suffix),4)+suffix

 out.mkdir();(out/'archive.bin').write_bytes(raw)
 info=dict(scope='original public Custom450 Go reference skip-PoW historical-only 688→691; no current TN10 proof',archiveGzipSha=H(f.read_bytes()),sourceReceiptSha=mf['sha256'],baseFixtureSha="16c3d27a8ba7d3b302fced64b9036e575bc7418643fd71159c2ecfaa0409d617",qualificationSha=H(suffix),fixtureSha=H(raw),fixtureBytes=len(raw),parentRows=len(rows),childRows=expected['row_count'],parentRoot=prior['selected_seeds']['688']['root'],childRoot=expected['root'],fees=expected['fees'],accepted=expected['accepted'],declined=expected['declined'],blocks=block_info,sourceRowsPin=H(b''.join(row(r)for r in rows)),expectedChildRowsPin=H(b''.join(row(r)for r in expected['rows'])),parentSortedPin=H(b''.join(row(r)for r in sorted(rows,key=lambda x:hx(x['id'])+le(x['index'],4)))),childSortedPin=H(b''.join(row(r)for r in sorted(expected['rows'],key=lambda x:hx(x['id'])+le(x['index'],4)))))
 (out/'FIXTURE-RECEIPT.json').write_text(json.dumps(info,indent=2)+'\n');print(json.dumps(info,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('qualification',type=Path);p.add_argument('out',type=Path);a=p.parse_args();fixture(a.source,a.qualification,a.out)

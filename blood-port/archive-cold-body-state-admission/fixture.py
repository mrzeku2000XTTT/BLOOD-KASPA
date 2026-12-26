"""Exact original bodies and prior independently verified archive receipts; no new heavy replay."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
le=lambda n,w=8:int(n).to_bytes(w,'little')
arr=lambda b:'['+','.join(map(str,b))+']'
ROOT=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
CANDIDATES=[605,606,607,657,658,659]
PARENTS=[603,604,652,653,654,655,656]
BASE=[602,650,651]
ROWS=sorted(set(CANDIDATES+PARENTS+BASE))
def prior_receipt():
 p=P/'archive-continuous-pruning-full';m=json.load(open(p/'checkpoints/manifest.json'))['files']['source-receipt.json'];raw=b''
 for c in m['chunks']:
  b=(p/'checkpoints'/c['file']).read_bytes();assert sha(b)==c['sha256'] and len(b)==c['bytes'];raw+=b
 z=base64.b64decode(b"".join(raw.split()),validate=True);assert sha(z)==m['compressed_sha256'] and len(z)==m['compressed_bytes'];b=gzip.decompress(z);assert sha(b)==m['sha256'] and len(b)==m['bytes']
 if (p/'source-receipt.json').exists():assert sha((p/'source-receipt.json').read_bytes())==sha(b)
 return json.loads(b),sha(b)
def main(anchors,out,write=False):
 out.mkdir(parents=True,exist_ok=True);assert sha(ROOT.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 q=runpy.run_path(str(P/'historical-transaction-replay-later/generate_vectors.py'),run_name='source_only')
 bgen=runpy.run_path(str(P/'block-body-validation/generate.py'),run_name='body_oracle')
 with gzip.open(ROOT,'rt')as f:cfg=json.loads(next(f));B=[json.loads(next(f))for _ in range(660)]
 assert cfg['skip_proof_of_work'] and cfg['blockrate']['coinbase_maturity']==200 and cfg['blockrate']['target_time_per_block']==1000 and cfg['crescendo_activation']==0
 ids=[bytes.fromhex(b['header']['hash'])for b in B];ix={b:i for i,b in enumerate(ids)};past=[1];orders={};raw=b'KBCBODY1'+le(len(B))
 A=json.load(open(P/'archive-utxo-relative-anchor/FIXTURES.json'));base={x['row']:x for x in A['state_witnesses']}
 for row in (602,651):assert sha((anchors/f'anchor-{row}.bin').read_bytes())==base[row]['wire']
 assert B[650]['header']['utxoCommitment']==B[651]['header']['utxoCommitment']==base[651]['root'];assert ids[650]!=ids[651]
 receipt,receipt_pin=prior_receipt();frames={x['row']:x for x in receipt['frames']}
 for i,b in enumerate(B):
  h=b['header'];pre=q['hb'](h);assert hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).digest()==ids[i]
  txs=b['transactions'];txraw=[q['full'](t)for t in txs];assert q['body']['merkle']([q['txhash'](t)for t in txs]).hex()==h['hashMerkleRoot']
  raw+=ids[i]+le(len(txs))+b''.join(le(len(x))+x for x in txraw)
  if i==0:continue
  ps=[ix[bytes.fromhex(x)]for x in h['parentsByLevel'][0]];sp=ps[0];cur=1<<i
  for j in ps:cur|=past[j]
  past.append(cur);rest=[j for j in range(i)if cur>>j&1 and not past[sp]>>j&1];rest.sort(key=lambda j:(int(B[j]['header']['blueWork'],16),ids[j]));order=[sp]+rest;orders[i]=order
  if i>=321:
   z=frames[i];assert z['merges']==order and z['id']==ids[i].hex()and z['root']==h['utxoCommitment']and z['sequence']==h['acceptedIdMerkleRoot']and z['declined']==0
 # Actual prior checked source receipt and exact original canonical headers.
 # Only narrow new physical UTXO transitions are rerun in Blood.
 subset=[]
 for row in PARENTS+CANDIDATES:
  z=frames[row];subset.append({**{k:z[k]for k in ('row','id','selected','merges','root','sequence','count','accepted','declined','own','fees','masses')},'reward_values':[o['value']for o in B[row]['transactions'][0]['outputs']]})
 (out/'bodies.bin').write_bytes(raw)
 # Stage only exact original roster rows required by narrow native proof.
 s=['namespace kaspa.sibling_transactions','priv fn expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{',' if c!=Corpus.Custom450{return .None}']
 for i in ROWS:s.append(f' if row=={i}{{return .Some({arr(ids[i])})}}')
 s+=[' .None','}','priv fn expected_merges(c:Corpus,selected:u64,child:u64)->Option<Vec<u64>>{',' if c!=Corpus.Custom450{return .None}']
 for r in subset:s.append(f' if selected=={r["selected"]}&&child=={r["row"]}{{return .Some({arr(r["merges"][1:])})}}')
 s+=[' .None','}']
 # Use actual body-isolation masses and exact block identity/coinbase data in
 # independent compiled original body method harness (no substitute for native crypto).
 cases=[]
 def add(row,kind,**kw):
  h=B[row]['header'];txs=B[row]['transactions'];parents=[ix[bytes.fromhex(x)]for x in h['parentsByLevel'][0]]
  x=dict(case=len(cases),row=row,kind=kind,status=4 if kind==5 else 2,missing=[],pending=0,mode=kind) # 2 HeaderOnly,4 Pending
  x.update(kw);cases.append(x)
 for row in CANDIDATES:add(row,0)
 add(605,1,missing=[604]);add(657,1,missing=[652,656]);add(605,2,missing=[604]);add(657,2)
 add(605,3);add(605,4,pending=603);add(657,5);add(605,5)
 # mode2 = drop noncoinbase => exact malformed root but still canonical coinbase; mode3 = no transactions;
 # mode4 = queued genuine direct parent; mode5 = known prior body, deliberately wrong supplied tx roster.
 lines=['KBCBRF01',str(len(cases))]
 for x in cases:
  row=x['row'];h=B[row]['header'];ps=[ix[bytes.fromhex(y)]for y in h['parentsByLevel'][0]];txs=B[row]['transactions'];given=[]if x['mode']==3 else txs[:1]if x['mode'] in (2,5)else txs
  fields=[x['case'],row,x['mode'],x['status'],x['pending'],h['blueScore'],h['daaScore'],h['hash'],h['hashMerkleRoot'],q['body']['merkle']([q['txhash'](t)for t in given]).hex() if given else bytes(32).hex(),len(ps)]
  for j in ps:fields.extend([j,ids[j].hex(),2 if j in x['missing']else 4])
  fields.append(len(given));lines.append(' '.join(map(str,fields)))
  for t in given:
   mass=bgen['mass'](t);fields=[q['tid'](t).hex(),t['subnetworkId'],t['gas'],t['lockTime'],t['payload']or '-',len(t['inputs']),len(t['outputs']),*mass]
   for z in t['inputs']:fields.extend([z['previousOutpoint']['transactionId'],z['previousOutpoint']['index'],z['sequence']])
   lines.append(' '.join(map(str,fields)))
 ref='\n'.join(lines)+'\n';(out/'reference.txt').write_text(ref)
 f=dict(scope='Actual original public archive body preimages 0..659; prior exact independent full archive replay receipt restored in memory, no native full-state replay. Narrow authentic base602,650/651 and child transitions, explicit body queue/status model controls.',source_sha256=sha(ROOT.read_bytes()),source_receipt_sha256=receipt_pin,prior_anchor_sha256=sha((P/'archive-utxo-relative-anchor/FIXTURES.json').read_bytes()),body_wire_sha256=sha(raw),body_wire_bytes=len(raw),prefix_count=660,original_reference_input_sha256=sha(ref.encode()),base_receipts={str(j):base[j] for j in (602,651)},rebind650=dict(id=ids[650].hex(),root=B[650]['header']['utxoCommitment'],source_row=651),narrow=subset,body_cases=cases)
 for p,t in [(H/'roster.blood','\n'.join(s)+'\n'),(H/'FIXTURES.json',json.dumps(f,indent=2,sort_keys=True)+'\n')]:
  if write:p.write_text(t)
  else:assert p.read_text()==t
 print('original bodies',len(B),'narrow actual children',len(subset),'body controls',len(cases),'source bytes',len(raw),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--anchors',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();main(a.anchors,a.out,a.write)

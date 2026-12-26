#!/usr/bin/env python3
from pathlib import Path
import argparse,sys,hashlib,json,gzip,runpy
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'pruning-snapshot-rust-reference-differential';C=P/'pruning-utxo-chunk-rust-differential'
assert sha((C/'SOURCE-SHA256.txt').read_bytes())=='45a790a77d1b72ea05a228b995dff7afa0af6aea51feff405736945065a0e3d8'
for l in (C/'SOURCE-SHA256.txt').read_text().splitlines():
 d,k=l.split(maxsplit=1);assert sha((C/k).read_bytes())==d,k
orig=P/'historical-transaction-acceptance/generate_vectors.py';assert sha(orig.read_bytes())=='387d7c85c3106a6f74ab65f2e278c561492f7ee9e9dfa63d0f181ba77416d18a'
t=runpy.run_path(str(orig),run_name='previous_public_tx_oracle')
u=runpy.run_path(str(Q/'fixture.py'),run_name='previous_snapshot_fixture')
src=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
def generate(o,write):
 o.mkdir(parents=True,exist_ok=True);raw=src.read_bytes();assert sha(raw)=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 lines=gzip.decompress(raw).splitlines();cfg=json.loads(lines[0]);assert cfg['skip_proof_of_work'] and cfg['blockrate']['coinbase_maturity']==200 and cfg['storage_mass_parameter']==10000
 snap={x['row']:x for x in json.loads((C/'COMPARISON.json').read_text())['cases']}
 cap=u['captures'](); cases=[];txt=['KBPTX001','2'];b=['namespace kaspa.historical_indexed']
 def tok(v):return (v.hex()if v else '-')if isinstance(v,bytes)else str(v)
 def hx(x):return 'point_hex(b"'+x.hex()+'")'
 for n in (206,602):
  a=json.loads(lines[n+1]);h=a['header'];p=bytes.fromhex(h['hash']);assert hashlib.blake2b(t['hb'](h),digest_size=32,key=b'BlockHash').digest()==p
  s=snap[n];assert s['point']==p.hex() and s['commitment']==h['utxoCommitment']
  txs=a['transactions'];rawbody=[t['full'](v)for v in txs];full=[t['txhash'](v)for v in txs];assert t['body']['merkle'](full).hex()==h['hashMerkleRoot']
  e=cap[n];assert sha(e[25])==s['wire25']and sha(e[34])==s['wire34'];rows=u['typed'](u['unique'](e[25])[25]);assert len(rows)==s['final']['rows']
  typed=[dict(id=k,index=i,value=val,daa=d,coinbase=bool(c),version=v,script=sc,creator=-1)for k,i,val,d,c,v,sc,cv in rows if not cv];assert len(typed)==len(rows)
  # Independently recompute actual imported root from complete observed rows.
  assert t['rr'](typed).hex()==s['commitment']
  ordinary=[t['verify'](v,typed,h['daaScore'],n,i)for i,v in enumerate(txs[1:],1)]
  pp=bytes.fromhex(h['parentsByLevel'][0][0]);p_id=h['hash'];txt.append(f'{n} {p_id} {pp.hex()} {h["daaScore"]} {s["commitment"]} {len(rows)} {len(txs)}')
  for r in rows:txt.append(' '.join(map(tok,r)))
  for v in txs:
   txt.append(' '.join(map(tok,[v['version'],len(v['inputs']),len(v['outputs']),v['lockTime'],bytes.fromhex(v['subnetworkId']),v['gas'],bytes.fromhex(v['payload']),v['storageMass']])))
   for q in v['inputs']:
    op=q['previousOutpoint'];txt.append(' '.join(map(tok,[bytes.fromhex(op['transactionId']),op['index'],bytes.fromhex(q['signatureScript']),q['sequence'],q['sigOpCount'],q['computeBudget']])))
   for q in v['outputs']:
    assert q['covenant']is None;spk=bytes.fromhex(q['scriptPublicKey']);txt.append(' '.join(map(tok,[q['value'],int.from_bytes(spk[:2],'little'),spk[2:]])))
  for f in (25,34):(o/f'point{n}-wire{f}.bin').write_bytes(e[f])
  cases.append(dict(row=n,point=p_id,selected_parent=pp.hex(),daa=h['daaScore'],root=s['commitment'],rows=len(rows),body_count=len(txs),body_sha256=[sha(q)for q in rawbody],tx_ids=[t['tid'](v).hex()for v in txs],tx_full_hashes=[q.hex()for q in full],header_sha256=sha(t['hb'](h)),wire25=s['wire25'],wire34=s['wire34'],ordinary=ordinary))
  b.append(f'priv fn point{n}_block()->ArchiveBlock{{ArchiveBlock{{row:{n},header:{hx(t["hb"](h))},body:['+','.join(map(hx,rawbody))+']}}')
  b.append(f'priv fn point{n}_wire()->Vec<u8>{{{hx(bytes.fromhex(s["wire25"]))}}}')
  b.append(f'priv fn point{n}_done()->Vec<u8>{{{hx(bytes.fromhex(s["wire34"]))}}}')
  b.append(f'priv fn point{n}_root()->Vec<u8>{{{hx(bytes.fromhex(s["commitment"]))}}}')
  b.append(f'priv fn point{n}_parent()->Vec<u8>{{{hx(pp)}}}')
  b.append(f'priv fn point{n}_id()->Vec<u8>{{{hx(p)}}}')
  if ordinary:
   z=ordinary[0];b.append(f'priv fn point{n}_digest()->Vec<u8>{{{hx(z["digest"])}}}')
   b.append(f'priv fn point{n}_fee()->u64{{{z["fee"]}}}')
 (o/'input.txt').write_text('\n'.join(txt)+'\n')
 receipt=dict(scope='original Custom450 skip-PoW archive, complete actual observed snapshots, body identity and public ordinary proof',source_sha256=sha(raw),prior_chunk_ledger=sha((C/'SOURCE-SHA256.txt').read_bytes()),input_sha256=sha((o/'input.txt').read_bytes()),cases=cases)
 b='\n'.join(b)+'\n'
 js=json.dumps(receipt,indent=2,sort_keys=True,default=lambda x:x.hex()if isinstance(x,bytes)else x)+'\n'
 for name,v in [('FIXTURES.json',js),('golden.blood',b)]:
  p=H/name
  if write:p.write_text(v)
  else:assert p.read_text()==v,name
 print('verified actual imported snapshot roots + canonical point bodies: p206 coinbase-only, p602 one genuine signed ordinary',receipt['input_sha256'])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--write',action='store_true');x=a.parse_args();generate(x.stage,x.write)

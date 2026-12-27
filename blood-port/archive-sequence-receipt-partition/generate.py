"""Expected activity & miner payload roots from original public archived rows.
The deliberately mixed acceptance roster is diagnostic, not an original DAG
child. Actual spent-output fields are pinned independent archive receipts."""
from pathlib import Path
import argparse,gzip,hashlib,json,runpy
H=Path(__file__).resolve().parent
def pin(p,h):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h,p.name
 return b
def le(v,n=8):return int(v).to_bytes(n,'little')
def Hx(b):return '['+','.join(map(str,b))+']'
def run(root,rust,join):
 pin(rust/'consensus/src/pipeline/virtual_processor/utxo_validation.rs','dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0')
 pin(join/'generate.py','268ce51e02c9b65bacc1b9381b0dccf29f035e8a0036c0c5e631ab5065b68bdf')
 prior=runpy.run_path(str(join/'generate.py'),run_name='join_fixture_source')
 canon,hdr=prior['canon'],prior['hdr']
 arc=rust/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 pin(arc,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 oracle=json.loads(pin(root/'historical-transaction-replay-extended/source-receipt.json','b1c75eaf914e8d3078ea53e3a6b0380086064689cf6168fcf32e21831d90601a'))['Custom450']
 env={};p=root/'transaction-codec/fixtures/blake3_fixture.py'
 exec(compile(pin(p,'5e3decca19ed68fad817c1ebcaeef67910b4949ee800b6e3d3ee9b5d2e1a58c6').decode(),str(p),'exec'),env);b3=env['keyed']
 with gzip.open(arc,'rt') as f:
  next(f);rows=[json.loads(next(f)) for i in range(219)]
 def txid(t):
  pre=canon(t,False)
  if t['version']==0:return hashlib.blake2b(pre,key=b'TransactionID',digest_size=32).digest()
  return b3(b3(bytes.fromhex(t['payload']),b'PayloadDigest')+b3(pre,b'TransactionRest'),b'TransactionV1Id')
 def full(t):return hashlib.blake2b(canon(t,True),key=b'TransactionHash',digest_size=32).digest()
 def branch(a,b):return b3(a+b,b'SeqCommitmentMerkleBranchHash')
 def payload(row):
  h=rows[row]['header'];w=bytes.fromhex(h['blueWork']).lstrip(b'\0');t=rows[row]['transactions'][0]
  return b3(bytes.fromhex(h['hash'])+le(len(w))+w+b3(bytes.fromhex(t['payload']),b'PayloadDigest'),b'SeqCommitMinerPayloadLeaf')
 def act(r,ordinal,index):
  t=rows[r]['transactions'][ordinal];return b3(txid(t)+le(t['version'],2)+le(index,4),b'SeqCommitActivityLeaf')
 def record(s):
  return 'kaspa.utxostate.Record{tx_id:'+Hx(bytes.fromhex(s['id']))+',index:'+str(s['index'])+',amount:'+str(s['value'])+',script_version:'+str(s['version'])+',script:'+Hx(bytes.fromhex(s['script']))+',daa_score:'+str(s['daa'])+',coinbase:'+str(s['coinbase']).lower()+',covenant_id:.None}'
 p=[]
 for row,child in [(216,221),(217,221),(218,221)]:
  h=rows[row]['header'];assert hashlib.blake2b(hdr(h),key=b'BlockHash',digest_size=32).hexdigest()==h['hash']
  ts=rows[row]['transactions'];assert len(ts)==2
  r=next(r for r in oracle['steps'][str(child)]['sources'] if r['row']==row)
  s=r['accepted'][0]
  assert txid(ts[1]).hex()==s['id'] and full(ts[1]).hex()==s['full_hash']
  o=ts[1]['inputs'][0]['previousOutpoint'];assert s['spent']['id']==o['transactionId'] and s['spent']['index']==o['index']
  producer=next(t for t in rows[s['spent']['creator']]['transactions'] if txid(t).hex()==s['spent']['id']);assert txid(producer).hex()==s['spent']['id']
  actual=producer['outputs'][s['spent']['index']];assert actual['value']==s['spent']['value'] and bytes.fromhex(actual['scriptPublicKey'])[2:].hex()==s['spent']['script']
  p.append('fn spent'+str(row)+'()->kaspa.utxostate.Record{'+record(s['spent'])+'}')
  p.append('fn expected'+str(row)+'()->(Vec<u8>,Vec<u8>,Vec<u8>){('+Hx(txid(ts[1]))+','+Hx(full(ts[1]))+','+Hx(payload(row))+')}')
 natives=branch(act(217,1,1),act(218,1,2));wrong=branch(act(217,1,1),act(218,1,3))
 assert natives!=wrong
 ps=[payload(217),payload(216),payload(218)];pr=branch(branch(ps[0],ps[1]),branch(ps[2],bytes(32)))
 p+=['fn compact_native()->Vec<u8>{'+Hx(natives)+'}','fn wrong_native()->Vec<u8>{'+Hx(wrong)+'}','fn expected_coinbase_leaf()->Vec<u8>{'+Hx(act(217,0,0))+'}','fn expected_payload_root()->Vec<u8>{'+Hx(pr)+'}']
 return 'namespace kaspa.archive_ordinary_later\n'+'\n'.join(p)+'\n'
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=Path,required=True);p.add_argument('--rust',type=Path,required=True);p.add_argument('--join-package',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args();text=run(a.blood_port,a.rust,a.join_package)
 f=H/'decline_vectors.blood'
 if a.check:assert f.read_text()==text
 else:f.write_text(text)
 print('3 actual source fixtures and independent compact accepted-index/payload roots')

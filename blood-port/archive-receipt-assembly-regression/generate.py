from pathlib import Path
import argparse,gzip,hashlib,json,runpy
H=Path(__file__).resolve().parent
def pin(p,d):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==d,p.name
 return b
def arr(x):return '['+','.join(map(str,bytes.fromhex(x)))+']'
def run(root,rust,join):
 corpus=json.loads(pin(root/'historical-transaction-replay-later/complete-corpus-audit.json','f1a9d9d75e8fb8c1750b4459a538a203dbdd356b5e641a8451f5d0f665f28f55'))
 for c in ('Custom450','Goref1060'):assert corpus[c]['replay']['declined_source_evaluations']==0
 assert corpus['GorefNoTx']['ordinary_source_transactions']==0
 assert corpus['Custom450']['replay']['accepted_source_evaluations']==14582 and corpus['Goref1060']['replay']['accepted_source_evaluations']==740
 rec=json.loads(pin(root/'historical-transaction-replay-extended/source-receipt.json','b1c75eaf914e8d3078ea53e3a6b0380086064689cf6168fcf32e21831d90601a'))['Custom450']
 pre=rec['steps']['220'];assert pre['row_count']==len(pre['rows'])==217
 manifest=json.loads(pin(root/'archive-ordinary-replay-later/fixture-manifest.json','467e0ffe568230e2ac7e070d3253be83a1c35f473a6b4410658e668ccaa3333b'))
 child=manifest['actual'][0];assert child['row']==222 and child['selected']==220 and child['declined']==0 and child['accepted']==5
 def record(s):
  return 'kaspa.utxostate.Record{tx_id:'+arr(s['id'])+',index:'+str(s['index'])+',amount:'+str(s['value'])+',script_version:'+str(s['version'])+',script:'+arr(s['script'])+',daa_score:'+str(s['daa'])+',coinbase:'+str(s['coinbase']).lower()+',covenant_id:.None}'
 code='namespace kaspa.archive_ordinary_later\nfn original_seed220()->Vec<kaspa.utxostate.Record>{['+','.join(record(s) for s in pre['rows'])+']}\n'
 for name,val in [('original_prior_root',pre['root']),('original_child_root',child['root']),('original_child_sequence',child['sequence']['sequence']),('original_payload_root',child['sequence']['payload_root']),('original_lanes_root',child['sequence']['lanes_root']),('original_activity_root',child['sequence']['activity_root'])]:code+='fn '+name+'()->Vec<u8>{'+arr(val)+'}\n'
 # Independent two-lane derivation of both the original and deliberate
 # counterfactual roots, directly from original body fields and expected
 # prestate lane references. No Blood results supply these expected values.
 arc=rust/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 pin(arc,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 with gzip.open(arc,'rt') as f:next(f);actual=[json.loads(next(f)) for _ in range(223)]
 pin(join/'generate.py','268ce51e02c9b65bacc1b9381b0dccf29f035e8a0036c0c5e631ab5065b68bdf')
 canon=runpy.run_path(str(join/'generate.py'),run_name='canonical_reference')['canon']
 ref=root/'transaction-codec/fixtures/blake3_fixture.py';env={}
 exec(compile(pin(ref,'5e3decca19ed68fad817c1ebcaeef67910b4949ee800b6e3d3ee9b5d2e1a58c6').decode(),str(ref),'exec'),env)
 b3=env['keyed'];he=bytes.fromhex
 def le(x,n=8):return int(x).to_bytes(n,'little')
 def txid(t):
  data=canon(t,False)
  return hashlib.blake2b(data,key=b'TransactionID',digest_size=32).digest() if t['version']==0 else b3(b3(he(t['payload']),b'PayloadDigest')+b3(data,b'TransactionRest'),b'TransactionV1Id')
 def branch(a,b):return b3(a+b,b'SeqCommitmentMerkleBranchHash')
 def reduce(leaves):
  while len(leaves)>1:leaves=[branch(leaves[i],leaves[i+1] if i+1<len(leaves) else bytes(32)) for i in range(0,len(leaves),2)]
  return leaves[0] if leaves else bytes(32)
 def node(a,b):return b3(a+b,b'SeqCommitActiveNode')
 empty=[bytes(32)]
 for _ in range(256):empty.append(node(empty[-1],empty[-1]))
 def smt(entries,depth=0):
  if not entries:return empty[256-depth]
  if len(entries)==1:return b3(entries[0][0]+entries[0][1],b'SeqCommitActiveCollapsedNode')
  mask=128>>(depth%8)
  left=[e for e in entries if not e[0][depth//8]&mask]
  right=[e for e in entries if e[0][depth//8]&mask]
  return node(smt(left,depth+1),smt(right,depth+1))
 c=child['sequence'];ctx=he(c['context']);ref_map={he(u['id']):u for u in c['updates']}
 assert len(ref_map)==2
 cb=actual[220]['transactions'][0]
 def derived(omit):
  groups={};idx=0
  for row in child['members']:
   ts=actual[row]['transactions']
   sel=[0] if row==220 else []
   if row!=omit:sel+=list(range(1,len(ts)))
   for i in sel:
    t=ts[i];lane=he(t['subnetworkId']);groups.setdefault(lane,[]).append(b3(txid(t)+le(t['version'],2)+le(idx,4),b'SeqCommitActivityLeaf'));idx+=1
  entries=[]
  for lane,activities in groups.items():
   u=ref_map[lane];key=b3(lane,b'SeqCommitLaneKey');assert key.hex()==u['key']
   activity=reduce(activities)
   tip=b3(he(u['prior'])+key+activity+ctx,b'SeqCommitLaneTip')
   if omit is None:assert activity.hex()==u['activity'] and tip.hex()==u['tip']
   entries.append((key,b3(tip+le(actual[222]['header']['blueScore']),b'SeqCommitActiveLeaf')))
  lanes=smt(entries);activity=b3(he(c['shortcut'][2])+lanes,b'SeqCommitActivityRoot')
  state=branch(activity,he(c['payload_context']))
  seq=branch(he(actual[220]['header']['acceptedIdMerkleRoot']),state)
  return lanes,activity,state,seq
 good=derived(None);assert [x.hex() for x in good]==[c[k] for k in ('lanes_root','activity_root','state_root','sequence')]
 wrong=derived(216);assert wrong[-1]!=good[-1]
 for n,val in zip(('counter_lanes','counter_activity','counter_state','counter_sequence'),wrong):code+='fn '+n+'()->Vec<u8>{'+arr(val.hex())+'}\n'
 return code
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=Path,required=True);p.add_argument('--check',action='store_true');p.add_argument('--rust',type=Path,required=True);p.add_argument('--join',type=Path,required=True);a=p.parse_args();data=run(a.blood_port,a.rust,a.join);f=H/'assembly_vectors.blood'
 if a.check:assert f.read_text()==data
 else:f.write_text(data)
 print('Pinned row220 217-output predecessor and row222 original roots; complete reference corpus has zero actual declines.')

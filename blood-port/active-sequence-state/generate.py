#!/usr/bin/env python3
"""Independent public archive sequence / generic sparse tree oracles.
Reads original pinned gzip and previously independently calculated state receipts.
No Blood output used as expected input. Synthetic arbitrary-lane witnesses are
explicitly separate from actual archive witness results.
"""
from pathlib import Path
import argparse,hashlib,json,gzip,runpy
H=Path(__file__).resolve().parent
P=H.parent/'genesis-coinbase-archive-extended'
C=H.parent/'archive-context-windows'
T=H.parent/'historical-transaction-replay-extended'
X=H.parent/'archive-ordinary-replay-extended'
LATER=H.parent/'historical-transaction-replay-later'
e={'__file__':str(P/'generate.py')}
exec(compile((P/'generate.py').read_text().split('source=[fixture')[0],e['__file__'],'exec'),e)
b3,le,he=e['b3'],e['le'],e['he']
p=json.loads((P/'source-receipt.json').read_text())
c=json.loads((C/'source-receipt.json').read_text())
t=json.loads((T/'source-receipt.json').read_text())['Custom450']
lt=json.loads((LATER/'source-receipt.json').read_text())['Custom450']
x=json.loads((X/'fixture-manifest.json').read_text())
sha=hashlib.sha256(e['P'].read_bytes()).hexdigest()
assert sha==p['source_sha256']==c['source_sha256']==t['archive_sha256']==x['archive_sha256']==lt['archive_sha256']
with gzip.open(e['P'],'rt') as f:
 conf=json.loads(next(f)); blocks=[json.loads(next(f)) for _ in range(321)]
assert conf==t['config']==lt['config'] and conf['skip_proof_of_work'] and conf['blockrate']['finality_depth']==200
ctx={r['row']:r for r in c['frames']}
prior={r['row']:r for r in p['frames']}
later={r['row']:r for r in x['actual']}
tx=runpy.run_path(str(H.parent/'block-body-validation/generate.py'),run_name='body_reference')
CB=b'\1'+bytes(19);NATIVE=bytes(20);Z=bytes(32)
def branch(a,b):return b3('SeqCommitMerkleBranch',a+b)
def node(a,b):return b3('SeqCommitActiveNode',a+b)
def coll(a,b):return b3('SeqCommitActiveCollapsedNode',a+b)
def merkle(leaves):
 if not leaves:return Z
 while len(leaves)>1:leaves=[branch(leaves[i],leaves[i+1] if i+1<len(leaves) else Z) for i in range(0,len(leaves),2)]
 return leaves[0]
empty=[Z]
for _ in range(256):empty.append(node(empty[-1],empty[-1]))
def bit(k,d):return bool(k[d//8]&(0x80>>(d%8)))
# Deliberately independent top-down recursive 256-depth definition, not
# Blood's sorted common-prefix skipping algorithm.
def smt(entries,depth=0):
 if not entries:return empty[256-depth]
 if len(entries)==1:return coll(*entries[0])
 assert depth<256
 return node(smt([i for i in entries if not bit(i[0],depth)],depth+1),
             smt([i for i in entries if bit(i[0],depth)],depth+1))
def lane_root(lanes):
 return smt([(k,b3('SeqCommitActiveLeaf',v['tip']+le(v['last']))) for k,v in lanes.items()])
def origin(id,timestamp,seq=Z):
 return dict(id=id,blue=0,timestamp=timestamp,seq=seq,lanes={},history=[(id,0,seq)])
def calc(parent,b,sources,F):
 assert sources[0]['id']==parent['id'] and b['selected']==parent['id'] and b['blue']>parent['blue']
 context=b3('SeqCommitMergesetContext',le(parent['timestamp'])+le(b['daa'])+le(b['blue']))
 active={k:v.copy() for k,v in parent['lanes'].items() if b['blue']-v['last']<=F}
 expired=len(parent['lanes'])-len(active)
 cutoff=b['blue']-F-1
 shortcut=next((m for m in reversed(parent['history']) if m[1]<=cutoff),parent['history'][0])
 groups={};payloads=[];index=0
 for s in sources:
  w=s['work'].lstrip(b'\0')
  payloads.append(b3('SeqCommitMinerPayloadLeaf',s['id']+le(len(w))+w+b3('PayloadDigest',s['payload'])))
  for a in s['accepted']:
   lk=b3('SeqCommitLaneKey',a['lane'])
   group=groups.setdefault(lk,[a['lane'],[]])
   group[1].append(b3('SeqCommitActivityLeaf',a['id']+le(a['version'],2)+le(index,4)))
   index+=1
 updates=[]
 for k,(id,digests) in groups.items():
  fresh=k not in active
  ref=parent['seq'] if fresh else active[k]['tip'];digest=merkle(digests)
  nt=b3('SeqCommitLaneTip',ref+k+digest+context)
  active[k]=dict(id=id,tip=nt,last=b['blue'])
  updates.append(dict(key=k,id=id,prior=ref,tip=nt,activity=digest,count=len(digests),new=fresh))
 lr=lane_root(active);pr=merkle(payloads)
 ar=b3('SeqCommitActivityRoot',shortcut[2]+lr);pd=branch(context,pr);sr=branch(ar,pd);seq=branch(parent['seq'],sr)
 state=dict(id=b['id'],blue=b['blue'],timestamp=b['timestamp'],seq=seq,lanes=active,history=parent['history']+[(b['id'],b['blue'],seq)])
 return state,dict(sequence=seq,context=context,shortcut=shortcut,active_before=len(parent['lanes']),expired=expired,
  added=sum(u['new'] for u in updates),active_after=len(active),updates=updates,payloads=payloads,payload_root=pr,
  lanes_root=lr,activity_root=ar,payload_context=pd,state_root=sr,accepted_count=index)
def raw_source(row,accepted):
 h=blocks[row]['header'];txs=blocks[row]['transactions']
 work=he(h['blueWork'])
 a=[]
 for i in accepted:
  tr=txs[i];a.append(dict(ordinal=i,id=tx['txid'](tr),version=tr['version'],lane=he(tr['subnetworkId'])))
 return dict(id=he(h['hash']),work=work,payload=he(txs[0]['payload']),accepted=a)
actual=[]
gen=blocks[0]['header'];g=origin(he(gen['hash']),gen['timestamp'],he(gen['acceptedIdMerkleRoot']))
states={0:g}
for row in range(1,321):
 h=blocks[row]['header'];f=ctx[row];sp=f['window']['selected'];merge=f['window']['ordered_mergeset']
 assert f['id']==h['hash'] and f['blue_score']==h['blueScore']
 accepted={r:[] for r in merge};accepted[sp]=[0]
 if row>212:
  rr=(t if row<=221 else lt)['steps'][str(row)];assert rr['selected']==sp and rr['merges']==merge
  for s in rr['sources']:
   accepted[s['row']]+=[a['ordinal'] for a in s['accepted']]
 b=dict(id=he(h['hash']),selected=states[sp]['id'],timestamp=h['timestamp'],daa=h['daaScore'],blue=h['blueScore'])
 sources=[raw_source(r,accepted[r]) for r in merge]
 state,q=calc(states[sp],b,sources,200)
 assert state['seq'].hex()==h['acceptedIdMerkleRoot']==f['declared_sequence_root'],row
 assert q['context'].hex()==f['context_hash']
 assert q['shortcut'][0].hex()==blocks[f['shortcut_row']]['header']['hash']
 assert q['shortcut'][2].hex()==f['shortcut_header_sequence']
 if row<=212:
  seq=prior[row]['sequence']
  assert q['lanes_root'].hex()==seq['lanes_root'] and q['payload_root'].hex()==seq['miner_payload_root']
 elif row<=221:
  seq=later[row]['sequence']
  assert q['lanes_root'].hex()==seq['lanes_root'] and q['payload_root'].hex()==seq['payload_root']
 actual.append(dict(row=row,parent=sp,block=b,sources=sources,receipt=q))
 states[row]=state
# Synthetic arbitrary-lane fork/inactivity (F=3). Real archival lane
# count is one/two; these inputs are diagnostic mathematical examples.
gid=b'\x90'*32
gs=origin(gid,10000)
sx={0:gs};synthetic=[]
for row,parent,blue,lane_list in [(1,0,1,[NATIVE,b'\x22'*20]),(2,1,2,[b'\x33'*20]),
 (3,1,3,[b'\x22'*20]),(4,2,4,[NATIVE]),(5,4,5,[b'\x22'*20,b'\x44'*20]),
 (6,5,6,[]),(7,6,9,[]),(8,7,13,[])]:
 pa=sx[parent]
 b=dict(id=bytes([0x90+row])*32,selected=pa['id'],timestamp=10000+row*123,daa=blue,blue=blue)
 src=dict(id=pa['id'],work=bytes(23)+bytes([row]),payload=bytes([row,3,7]),accepted=[dict(ordinal=0,id=bytes([row])*32,version=1,lane=CB)])
 for i,l in enumerate(lane_list,1):src['accepted'].append(dict(ordinal=i,id=bytes([row, 0x60+i])*16,version=1,lane=l))
 # Additional merged source contributes payload even with no acceptance.
 sources=[src,dict(id=bytes([0x40+row])*32,work=b'\0\x01',payload=bytes([row,4,7]),accepted=[])]
 state,q=calc(pa,b,sources,3);sx[row]=state
 synthetic.append(dict(row=row,parent=parent,block=b,sources=sources,receipt=q))
# Synthetic raw SMT key diagnostic includes final-bit divergence:
# empty, singleton, 3-way broad split, long shared prefix, 7-way.
keysets=[[],[(Z,b'\x12'*32)],[(Z,b'\x12'*32),(Z[:-1]+b'\1',b'\x23'*32)],
 [(Z,b'\x12'*32),(b'\x80'+Z[1:],b'\x23'*32),(b'\x40'+Z[1:],b'\x34'*32)],
 [(bytes([i])+Z[1:],bytes([i%254+1])*32) for i in (0,1,3,127,128,254,255)]]
def a(v):return '['+','.join(map(str,v))+']'
def L(v):return '['+','.join(a(x) for x in v)+']'
def source(s):
 return 'Source{id:'+a(s['id'])+',blue_work_be:'+a(s['work'])+',miner_payload:'+a(s['payload'])+',accepted:['+','.join(
  'Accepted{ordinal:'+str(t['ordinal'])+',id:'+a(t['id'])+',version:'+str(t['version'])+',lane_id:'+a(t['lane'])+'}' for t in s['accepted'])+']}'
def block(b):return 'Block{id:'+a(b['id'])+',selected:'+a(b['selected'])+',timestamp:'+str(b['timestamp'])+',daa:'+str(b['daa'])+',blue:'+str(b['blue'])+'}'
def encode(w,name):
 q=w['receipt']
 inp=f'fn {name}()->Case{{Case{{parent:{w["parent"]},block:{block(w["block"])},sources:['+','.join(source(s) for s in w['sources'])+'],want:'+a(q['sequence'])+'}}\n'
 tests=['r.sequence=='+a(q['sequence']),'r.context=='+a(q['context']),'r.shortcut.id=='+a(q['shortcut'][0]),
  'r.shortcut.blue=='+str(q['shortcut'][1]),'r.shortcut.sequence=='+a(q['shortcut'][2]),
  'r.active_before=='+str(q['active_before']),'r.expired_count=='+str(q['expired']),
  'r.activated_count=='+str(q['added']),'r.active_after=='+str(q['active_after']),
  'r.accepted_count=='+str(q['accepted_count']),'r.updates.len()=='+str(len(q['updates'])),
  'r.payloads=='+L(q['payloads'])]
 for n in ('payload_root','lanes_root','activity_root','payload_context','state_root'):tests.append('r.'+n+'=='+a(q[n]))
 for i,u in enumerate(q['updates']):
  tests.extend([f'r.updates[{i}].key=='+a(u['key']),f'r.updates[{i}].lane_id=='+a(u['id']),
   f'r.updates[{i}].prior_ref=='+a(u['prior']),f'r.updates[{i}].new_tip=='+a(u['tip']),
   f'r.updates[{i}].activity_digest=='+a(u['activity']),f'r.updates[{i}].accepted_count=='+str(u['count']),f'r.updates[{i}].reactivated=='+str(u['new']).lower()])
 return inp+f'fn check_{name}(r:Receipt)->bool{{'+'&&'.join(tests)+'}\n'
txt='// Independently generated original and separate synthetic sequence witnesses.\nnamespace kaspa.active_sequence\nstruct Case{parent:u64,block:Block,sources:Vec<Source>,want:Vec<u8>}\n'
txt+=f'fn genesis(e:Engine)->Option<Branch>{{chain_origin(e,{a(g["id"])},{g["timestamp"]},{a(g["seq"])})}}\n'
txt+=f'fn synthetic_origin(e:Engine)->Option<Branch>{{chain_origin(e,{a(gs["id"])},{gs["timestamp"]},{a(gs["seq"])})}}\n'
for w in actual:txt+=encode(w,'actual'+str(w['row']))
for w in synthetic:txt+=encode(w,'synthetic'+str(w['row']))
# native sequential loop uses every expected intermediate receipt
txt+='fn native_cases()->Vec<Case>{['+','.join('actual'+str(i)+'()' for i in range(1,321))+']}\n'
txt+='fn verify_actual(row:u64,r:Receipt)->bool{\n'
for i in range(1,321):txt+=f' if row=={i}{{return check_actual{i}(r)}}\n'
txt+=' false}\n'
txt+='fn synthetic_cases()->Vec<Case>{['+','.join('synthetic'+str(i)+'()' for i in range(1,9))+']}\n'
txt+='fn verify_synthetic(row:u64,r:Receipt)->bool{\n'
for i in range(1,9):txt+=f' if row=={i}{{return check_synthetic{i}(r)}}\n'
txt+=' false}\n'
for i,entries in enumerate(keysets):
 txt+=f'fn raw{i}()->Vec<Entry>{{['+','.join('Entry{key:'+a(k)+',leaf:'+a(v)+'}' for k,v in entries)+']}\n'
 txt+=f'fn raw_root{i}()->Vec<u8>{{{a(smt(entries))}}}\n'
def j(v):
 if isinstance(v,bytes):return v.hex()
 if isinstance(v,tuple):return [j(i) for i in v]
 if isinstance(v,list):return [j(i) for i in v]
 if isinstance(v,dict):return {k:j(x) for k,x in v.items()}
 return v
m=dict(archive_sha256=sha,scope='actual archive mathematical accepted receipts, not independent admission',
 actual_count=len(actual),max_actual_lanes=max(w['receipt']['active_after'] for w in actual),
 actual=[dict(row=w['row'],parent=w['parent'],receipt=j(w['receipt'])) for w in actual],
 synthetic=j(synthetic),raw_smt=[dict(entries=j(z),root=smt(z).hex()) for z in keysets])
p0=argparse.ArgumentParser();p0.add_argument('--check',action='store_true');args=p0.parse_args()
for name,data in [('fixtures_tests.blood',txt),('fixture-manifest.json',json.dumps(m,indent=2)+'\n')]:
 path=H/name
 if args.check:assert path.read_text()==data,name
 else:path.write_text(data)
print('320 original archive sequence roots, 8 synthetic arbitrary-lane forks and expiry, 5 raw SMT roots checked')

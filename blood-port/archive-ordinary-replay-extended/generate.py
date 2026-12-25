#!/usr/bin/env python3
"""Independent exact KIP-21 sequence calculations over pinned public archive.
Uses only prior independently generated archival context / transaction receipts
and actual gzip source. No Blood result read or used as expected output.
"""
from pathlib import Path
import argparse,hashlib,json,gzip,runpy
H=Path(__file__).resolve().parent
P=H.parent/'genesis-coinbase-archive-extended'
C=H.parent/'archive-context-windows'
T=H.parent/'historical-transaction-replay-extended'
e={'__file__':str(P/'generate.py')}
exec(compile((P/'generate.py').read_text().split('source=[fixture')[0],e['__file__'],'exec'),e)
b3,le,he=e['b3'],e['le'],e['he']
p=json.loads((P/'source-receipt.json').read_text())
c=json.loads((C/'source-receipt.json').read_text())
t=json.loads((T/'source-receipt.json').read_text())['Custom450']
sha=hashlib.sha256(e['P'].read_bytes()).hexdigest()
assert sha==p['source_sha256']==c['source_sha256']==t['archive_sha256']
with gzip.open(e['P'],'rt') as f:
 conf=json.loads(next(f)); blocks=[json.loads(next(f)) for _ in range(222)]
assert conf==t['config'] and conf['skip_proof_of_work'] and conf['blockrate']['finality_depth']==200
prior={row['row']:row for row in p['frames']}
ctx={row['row']:row for row in c['frames']}
tx=runpy.run_path(str(H.parent/'block-body-validation/generate.py'),run_name='body_reference')
ck=b3('SeqCommitLaneKey',b'\1'+bytes(19));nk=b3('SeqCommitLaneKey',bytes(20))
def pair(a,b): return b3('SeqCommitMerkleBranch',a+b)
def merkle(leaves):
 if not leaves:return bytes(32)
 while len(leaves)>1: leaves=[pair(leaves[i],leaves[i+1] if i+1<len(leaves) else bytes(32)) for i in range(0,len(leaves),2)]
 return leaves[0]
def node(a,b):return b3('SeqCommitActiveNode',a+b)
def collapse(k,leaf):return b3('SeqCommitActiveCollapsedNode',k+leaf)
def bit(k,i):return bool(k[i//8]&(0x80>>(i%8)))
d=next(i for i in range(256) if bit(ck,i)!=bit(nk,i))
assert d==3
empty=[bytes(32)]
for _ in range(256):empty.append(node(empty[-1],empty[-1]))
def active(l):return b3('SeqCommitActiveLeaf',l['tip']+le(l['last']))
def lanes_root(cb,native):
 a=collapse(ck,active(cb))
 if native is None:return a
 n=collapse(nk,active(native))
 r=node(n,a) if bit(ck,d) else node(a,n)
 for i in reversed(range(d)):r=node(empty[255-i],r) if bit(ck,i) else node(r,empty[255-i])
 return r
def leaf(t,idx):return b3('SeqCommitActivityLeaf',tx['txid'](t)+le(t['version'],2)+le(idx,4))
def mineral(row):
 h=blocks[row]['header'];t=blocks[row]['transactions'][0]
 w=he(h['blueWork']).lstrip(b'\0')
 return b3('SeqCommitMinerPayloadLeaf',he(h['hash'])+le(len(w))+w+b3('PayloadDigest',he(t['payload'])))
def step(parent,blue,cx,shortcut,cb,native,payloads):
 assert blue>parent['blue']
 def recent(l):return l is not None and l['last']<blue and blue-l['last']<=200
 cp=parent['cb']['tip'] if recent(parent['cb']) else parent['commit']
 newcb={'tip':b3('SeqCommitLaneTip',cp+ck+merkle(cb)+cx),'last':blue}
 np=None; newnative=None
 if native:
  np=parent['native']['tip'] if recent(parent['native']) else parent['commit']
  newnative={'tip':b3('SeqCommitLaneTip',np+nk+merkle(native)+cx),'last':blue}
 elif recent(parent['native']):
  newnative=parent['native'].copy()
 lr=lanes_root(newcb,newnative);pr=merkle(payloads)
 ar=b3('SeqCommitActivityRoot',shortcut+lr);pd=pair(cx,pr);sr=pair(ar,pd);sc=pair(parent['commit'],sr)
 return dict(blue=blue,commit=sc,cb=newcb,native=newnative,coinbase_parent=cp,native_parent=np,
    activity_coinbase=merkle(cb),activity_native=merkle(native),native_count=len(native),
    payload_root=pr,lanes_root=lr,activity_root=ar,payload_context=pd,state_root=sr)
states={i:dict(blue=prior[i]['blue_score'],commit=he(prior[i]['sequence']['sequence_commit']),
    cb=dict(tip=he(prior[i]['sequence']['lane_tip']),last=prior[i]['blue_score']),native=None) for i in (211,212)}
witnesses=[]
for row in range(213,222):
 h=blocks[row]['header']; f=ctx[row]; tt=t['steps'][str(row)]
 sp=f['window']['selected'];ordered=f['window']['ordered_mergeset']
 assert sp==tt['selected'] and ordered==tt['merges']==f['window']['blues']==f['window']['eligible']
 assert not f['window']['reds'] and not f['window']['non_daa'] and tt['declined']==0
 assert f['declared_utxo_root']==tt['root']==h['utxoCommitment']
 assert f['id']==tt['header']==h['hash']
 parent=states[sp]
 cx=b3('SeqCommitMergesetContext',le(blocks[sp]['header']['timestamp'])+le(h['daaScore'])+le(h['blueScore']))
 assert cx.hex()==f['context_hash']
 shortcut=he(blocks[f['shortcut_row']]['header']['acceptedIdMerkleRoot'])
 assert shortcut.hex()==f['shortcut_header_sequence']
 cb=[leaf(blocks[sp]['transactions'][0],0)]
 nat=[];fees=[];idx=1
 for r,s in zip(ordered,tt['sources'],strict=True):
  assert r==s['row'] and s['id']==blocks[r]['header']['hash']
  assert not s['declined']
  for a in s['accepted']:
   candidate=blocks[r]['transactions'][a['ordinal']]
   assert a['id']==tx['txid'](candidate).hex()
   nat.append(leaf(candidate,idx));idx+=1
  fees.append(s['fees'])
 payloads=[mineral(r) for r in ordered]
 q=step(parent,h['blueScore'],cx,shortcut,cb,nat,payloads)
 assert q['commit'].hex()==h['acceptedIdMerkleRoot']==f['declared_sequence_root'],row
 reward=[s['subsidy']+fee for s,fee in zip(f['merge_reward_basis'],fees,strict=True)]
 assert reward==[o['value'] for o in blocks[row]['transactions'][0]['outputs']]
 states[row]=q
 witnesses.append(dict(row=row,selected=sp,ordered=ordered,daa=h['daaScore'],root=tt['root'],count=tt['row_count'],
   accepted=tt['accepted'],declined=tt['declined'],own=len(tt['own']),source_fees=fees,reward=reward,
   context=cx,shortcut=shortcut,shortcut_row=f['shortcut_row'],cb_flat=b''.join(cb),native_flat=b''.join(nat),
   payloads=payloads,parent=parent,sequence=q))
# Explicit synthetic timing unit diagnostics, not claimed archive rows.
actual=witnesses[1]
parent=actual['sequence']; cb=[actual['cb_flat']];native=[actual['native_flat']];payloads=actual['payloads']
diagnostics=[]
for name,delta,activities in [('untouched_live',1,[]),('untouched_expired',201,[]),('retouch_expired',201,native),('retouch_boundary',200,native)]:
 q=step(parent,parent['blue']+delta,actual['context'],actual['shortcut'],cb,activities,payloads)
 diagnostics.append(dict(name=name,row=0,parent=parent,context=actual['context'],shortcut=actual['shortcut'],
     shortcut_row=actual['shortcut_row'],cb_flat=b''.join(cb),native_flat=b''.join(activities),payloads=payloads,sequence=q))
def arr(a):return '['+','.join(map(str,a))+']'
def lanes(l):return 'Lane{tip:'+arr(l['tip'])+',last_blue:'+str(l['last'])+'}'
def ls(q):return 'LaneState{blue:'+str(q['blue'])+',commit:'+arr(q['commit'])+',coinbase:'+lanes(q['cb'])+',native:'+('.None' if q['native'] is None else '.Some('+lanes(q['native'])+')')+'}'
def opt(a):return '.None' if a is None else '.Some('+arr(a)+')'
def arlist(a):return '['+','.join(arr(e) for e in a)+']'
txt='// Independent exact actual source bytes and sequence receipts.\nnamespace kaspa.archive_ordinary_extended\n'
for i,raw in enumerate(c['source_rows'][:221],1):
 txt+='fn source'+str(i)+'()->kaspa.archive_context.SourceBlock{kaspa.archive_context.SourceBlock{'+','.join(k+':'+arr(he(v)) for k,v in raw.items())+'}}\n'
txt+='fn fixture()->Vec<kaspa.archive_context.SourceBlock>{['+','.join('source'+str(i)+'()' for i in range(1,222))+']}\n'
for w in witnesses+diagnostics:
 name='row'+str(w['row']) if w['row'] else w['name']
 q=w['sequence']
 args=','.join([ls(w['parent']),str(q['blue']),arr(w['context']),str(w['shortcut_row']),arr(w['shortcut']),arr(w['cb_flat']),arr(w['native_flat']),arlist(w['payloads'])])
 txt+=f'fn input_{name}()->Option<Sequence>{{transition({args})}}\n'
 checks=['s.state.commit=='+arr(q['commit']),'s.state.blue=='+str(q['blue']),
    's.state.coinbase.tip=='+arr(q['cb']['tip']),'s.state.coinbase.last_blue=='+str(q['cb']['last']),
    's.coinbase_parent=='+arr(q['coinbase_parent']),'s.native_parent=='+opt(q['native_parent']),
    's.native_count=='+str(q['native_count'])]
 if q['native'] is None:checks+=['s.state.native.is_none()']
 else:checks+=['(s.state.native matches .Some(n) if n.tip=='+arr(q['native']['tip'])+' && n.last_blue=='+str(q['native']['last'])+')']
 # Pattern binding is expressed by a helper match rather than guard syntax.
 checks=checks[:-1]+['same_native(s.state.native,'+('.None' if q['native'] is None else '.Some('+lanes(q['native'])+')')+')']
 for k in ('activity_coinbase','activity_native','payload_root','lanes_root','activity_root','payload_context','state_root'):checks+=['s.'+k+'=='+arr(q[k])]
 txt+=f'fn check_{name}(s:Sequence)->bool{{'+'&&'.join(checks)+'}\n'
 if w['row']:
  vals=[f'f.row=={w["row"]}',f'f.selected=={w["selected"]}',f'f.sources=={arr(w["ordered"])}',f'f.daa=={w["daa"]}',
   'f.after_root=='+arr(he(w['root'])),f'f.utxo_count=={w["count"]}',f'f.accepted_count=={w["accepted"]}',
   f'f.declined_count=={w["declined"]}',f'f.own_count=={w["own"]}','f.source_fees=='+arr(w['source_fees']),
   'f.reward_values=='+arr(w['reward']),f'check_{name}(f.sequence)']
  txt+=f'fn check_frame_{w["row"]}(f:Frame)->bool{{'+'&&'.join(vals)+'}\n'
txt+='fn same_native(a:Option<Lane>,b:Option<Lane>)->bool{if a.is_none(){return b.is_none()};let .Some(x)=a else{return false};let .Some(y)=b else{return false};x.tip==y.tip&&x.last_blue==y.last_blue}\n'
def jsonable(v):
 if isinstance(v,bytes): return v.hex()
 if isinstance(v,dict): return {k:jsonable(x) for k,x in v.items()}
 if isinstance(v,list): return [jsonable(x) for x in v]
 return v
manifest=dict(archive_sha256=sha,profile='Custom450 skip-PoW original Devnet only',first=213,last=221,
 total_accepted=sum(w['accepted'] for w in witnesses),total_declined=sum(w['declined'] for w in witnesses),
 total_own=sum(w['own'] for w in witnesses),actual=jsonable(witnesses),synthetic_lane_expiry=jsonable(diagnostics))
args=argparse.ArgumentParser();args.add_argument('--check',action='store_true');a=args.parse_args()
for name,data in [('fixtures_tests.blood',txt),('fixture-manifest.json',json.dumps(manifest,indent=2)+'\n')]:
 path=H/name
 if a.check:
  assert path.read_text()==data,name
 else:path.write_text(data)
print('9 original child sequence/reward/root receipts match; 4 independent synthetic expiry diagnostics')

#!/usr/bin/env python3
"""Source-fixed archive controls + independent complete canonical tree reconstruction.
Synthetic raw tree positions are deliberately not claimed as actual lane keys.
"""
from pathlib import Path
import argparse,hashlib,json,gzip,sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True;sys.path.insert(0,str(P/'transaction-codec/fixtures'))
from blake3_fixture import keyed
sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex;le=lambda n,w=8:n.to_bytes(w,'little')
Z=bytes(32)
def b3(tag,data):return keyed(data,tag)
def leaf(l):return b3(b'SeqCommitActiveLeaf',hx(l['tip'])+le(l['score']))
def node(a,b):return b3(b'SeqCommitActiveNode',a+b)
E=[Z]
for i in range(256):E.append(node(E[-1],E[-1]))
def collapsed(k,h):return b3(b'SeqCommitActiveCollapsedNode',k+h)
def prefix(k,d):return (int.from_bytes(k,'big')>> (256-d) << (256-d)).to_bytes(32,'big')
def canon(lanes):
 items=sorted((hx(k),leaf(l))for k,l in lanes.items());ns={}
 def rec(items,d):
  if not items:return E[256-d]
  k,h=items[0]
  if len(items)==1:
   if d<256:ns[d,prefix(k,d)]=k+h
   return collapsed(k,h)
  bit=1<<(255-d);a=[(k,h)for k,h in items if int.from_bytes(k,'big')&bit==0];b=items[len(a):]
  h=node(rec(a,d+1),rec(b,d+1));ns[d,prefix(k,d)]=h;return h
 return rec(items,0).hex(),ns
def lane(k,t,s):return dict(key=k.hex(),tip=t.hex(),score=s)
def typed_edits(ls):return [dict(key=l['key'],tip=l['tip'])for l in ls]
def mkstep(blue,block,edits,meta=None,reject=False):return dict(blue=blue,block=block.hex(),edits=edits,metadata=meta,reject_inconsistent=reject)
def edit(k,t):return dict(key=k.hex(),tip=None if t is None else t.hex())
K=lambda n:n.to_bytes(32,'big')
B=lambda n:bytes([n])*32
def canonical_header(h):
 b=le(h['version'],2)+le(len(h['parentsByLevel']))
 for level in h['parentsByLevel']:b+=le(len(level))+b''.join(map(hx,level))
 b+=b''.join(hx(h[x])for x in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])
 b+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 w=hx(h['blueWork']).lstrip(b'\0')
 return b+le(len(w))+w+hx(h['pruningPoint'])
def root_bind(c):
 r,_=canon({l['key']:l for l in c['parent_lanes']});assert r==c['parent_root']
 a=b3(b'SeqCommitActivityRoot',hx(c['parent_shortcut_seq'])+hx(r));s=b3(b'SeqCommitmentMerkleBranchHash',a+hx(c['parent_payload']));return b3(b'SeqCommitmentMerkleBranchHash',hx(c['parent_prev'])+s).hex()
def inputs():
 p=P/'virtual-atomic-chain-commit-differential/FIXTURES.json';r=P/'archive-processed-virtual-commit/FIXTURES.json';v=P/'archive-processed-virtual-commit/VERIFICATION.json';src=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 assert sha(p.read_bytes())=='bcfba986faacd6a9813052d9bcf61eb0294c0102f78a6b135d83037bf89fc021'==json.load(open(r))['prior_commit_fixture']
 assert sha(v.read_bytes())=='856aa62320b89ad93315fde0e48f82c9f764ffd98dc04129336fd13aa4489d54'
 assert sha(src.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 j=json.load(open(p));old=next(x for x in j['cases']if x['row']==656);new=next(x for x in j['cases']if x['row']==657)
 with gzip.open(src,'rt')as f:cfg=json.loads(next(f));bl=[json.loads(next(f))for _ in range(662)]
 assert cfg['skip_proof_of_work']
 h=[s['header']for s in bl];q=runpy.run_path(str(P/'block-body-validation/generate.py'),run_name='source_only')
 for n in (451,456,651,655,656,657,660,661):assert hashlib.blake2b(canonical_header(h[n]),digest_size=32,key=b'BlockHash').hexdigest()==h[n]['hash']
 assert h[655]['hash']!=h[656]['hash'] and root_bind(old)==h[655]['acceptedIdMerkleRoot']==h[656]['acceptedIdMerkleRoot']
 assert root_bind(new)==h[657]['acceptedIdMerkleRoot']
 assert h[657]['parentsByLevel'][0][0]==h[655]['hash'] and h[660]['parentsByLevel'][0]==h[661]['parentsByLevel'][0]==[h[657]['hash']]
 assert old['parent_shortcut_seq']==h[451]['acceptedIdMerkleRoot']and new['parent_shortcut_seq']==h[456]['acceptedIdMerkleRoot']
 # Actual singleton 657→660 (also 661). Compute the two new lane tips
 # independently from actual canonical accepted coinbase and ordinary tx.
 ts=bl[657]['transactions'];assert len(ts)==2
 assert [q['txid'](x).hex()for x in ts]==new['accepted_ids']
 assert q['root'](ts).hex()==h[657]['hashMerkleRoot']
 target=h[660];ctx=b3(b'SeqCommitMergesetContext',le(h[657]['timestamp'])+le(target['daaScore'])+le(target['blueScore']))
 assert ctx.hex()==new['context']
 before={l['key']:l for l in new['parent_lanes']};after=[]
 for i,t in enumerate(ts):
  key=b3(b'SeqCommitLaneKey',hx(t['subnetworkId']))
  old_lane=before[key.hex()];activity=b3(b'SeqCommitActivityLeaf',q['txid'](t)+le(t['version'],2)+le(i,4))
  tip=b3(b'SeqCommitLaneTip',hx(old_lane['tip'])+key+activity+ctx)
  after.append(lane(key,tip,target['blueScore']))
 nr,_=canon({l['key']:l for l in after});assert nr==new['lanes_root']
 # Exact canonical miner payload leaf (length-prefixed big-endian work)
 work=hx(h[657]['blueWork'].zfill(48)).lstrip(b'\0');pay=b3(b'PayloadDigest',hx(ts[0]['payload']))
 payload=b3(b'SeqCommitMinerPayloadLeaf',hx(h[657]['hash'])+le(len(work))+work+pay)
 pd=b3(b'SeqCommitmentMerkleBranchHash',ctx+payload)
 ar=b3(b'SeqCommitActivityRoot',hx(h[456]['acceptedIdMerkleRoot'])+hx(nr));state=b3(b'SeqCommitmentMerkleBranchHash',ar+pd)
 assert b3(b'SeqCommitmentMerkleBranchHash',hx(h[657]['acceptedIdMerkleRoot'])+state).hex()==h[660]['acceptedIdMerkleRoot']==h[661]['acceptedIdMerkleRoot']
 archive=dict(name='archive_655_657_660',score=old['point_blue'],lanes=old['parent_lanes'],steps=[
  mkstep(new['point_blue'],hx(h[657]['hash']),typed_edits(new['parent_lanes']),dict(payload=new['parent_payload'],count=2,shortcut=h[456]['hash'])),
  mkstep(target['blueScore'],hx(target['hash']),typed_edits(after),dict(payload=pd.hex(),count=2,shortcut=h[456]['hash']))])
 # Different raw positions share a prefix then branch: singleton expansion,
 # independent sibling retention, expiration and forced tombstone, resplit,
 # duplicate last-wins, missing expiry and empty/no-op.
 a=Z;b=bytes([128])+bytes(31);c=bytes([64])+bytes(31);d=bytes([192])+bytes(31);x=bytes([32])+bytes(31)
 general=dict(name='synthetic_promote_split',score=0,lanes=[],steps=[
  mkstep(1,B(1),[edit(a,B(9))]),mkstep(2,B(2),[edit(b,B(8))]),
  mkstep(3,B(3),[edit(a,B(7))]),mkstep(4,B(4),[edit(a,None)]),
  mkstep(5,B(5),[edit(c,B(6))]),mkstep(6,B(6),[edit(x,None)]),
  mkstep(7,B(7),[edit(c,None),edit(b,None)]),mkstep(8,B(8),[]),
  mkstep(9,B(9),[edit(d,B(1)),edit(a,B(2)),edit(d,None),edit(d,B(3))]),
  mkstep(10,B(10),[edit(a,None),edit(d,B(4))]),mkstep(11,B(11),[edit(d,None)])])
 close0=K(0x10000000000000000000000000000000000000000);close1=K(0x10001000000000000000000000000000000000000)
 shared=dict(name='synthetic_shared_prefix',score=20,lanes=[lane(close0,B(3),11),lane(close1,B(4),20),lane(b,B(5),15)],steps=[
  mkstep(21,B(21),[edit(close0,B(8))]),mkstep(22,B(22),[edit(close1,None),edit(b,None)]),
  mkstep(23,B(23),[edit(close1,B(9))])])
 # Artificial leaf-parent collision (two chosen raw 256-bit positions
 # differ only at last bit): original single-side update omits unchanged
 # sibling in depth255 early path. Bound port refuses inconsistent result.
 collision=dict(name='synthetic_leaf_parent_guard',score=40,lanes=[lane(K(0),B(1),40),lane(K(1),B(2),40)],steps=[mkstep(41,B(41),[edit(K(0),B(3))],reject=True)])
 return [archive,general,shared,collision],dict(original_source=sha(src.read_bytes()),prior_virtual_fixture=sha(p.read_bytes()),prior_processed_fixture=sha(r.read_bytes()),prior_processed_verification=sha(v.read_bytes()),archive_rows=[655,657,660],actual_sibling=656,actual_equivalent_child=661,actual_657_root=new['parent_root'],actual_660_root=nr,actual_657_sequence=h[657]['acceptedIdMerkleRoot'],actual_660_sequence=h[660]['acceptedIdMerkleRoot'])
def prepare(out):
 cases,proof=inputs();out.mkdir(parents=True,exist_ok=True);text=['KBSMTV01',str(len(cases))]
 for c in cases:
  text.append(f"{c['name']} {c['score']} {len(c['lanes'])} {len(c['steps'])}")
  for l in c['lanes']:text.append(f"{l['key']} {l['tip']} {l['score']}")
  c['initial_root'],_=canon({l['key']:l for l in c['lanes']})
  for s in c['steps']:
   text.append(f"{s['blue']} {s['block']} {len(s['edits'])} {int(s['metadata'] is not None)}")
   for x in s['edits']:text.append(f"{x['key']} {x['tip'] or '-'}")
   if s['metadata']:
    m=s['metadata'];text.append(f"{m['payload']} {m['count']} {m['shortcut']}")
 (out/'input.txt').write_text('\n'.join(text)+'\n');return cases,proof
def wire(rows):return le(len(rows))+b''.join(le(len(k))+k+le(len(v))+v for k,v in rows)
def compare(out,ref,write):
 cases,proof=prepare(out);lines=iter(x for x in ref.read_text().splitlines()if not x.startswith('data: '));nr=0
 for c in cases:
  tag,name,root,n=next(lines).split();assert tag=='CASE'and name==c['name']and root==c['initial_root'];c['original_initial_branches']=int(n)
  lanes={x['key']:x.copy()for x in c['lanes']};_,nodes=canon(lanes)
  for j,s in enumerate(c['steps']):
   tag,step,root,n,branches,maxd,nr0=next(lines).split();assert tag=='STEP'and int(step)==j
   n,branches,maxd,nr0=map(int,(n,branches,maxd,nr0));rows=[]
   for i in range(nr0):
    k,v=next(lines).split();rows.append((hx(k),b''if v=='-'else hx(v)))
   assert len({k for k,v in rows})==len(rows)
   rev=(2**64-1-s['blue']).to_bytes(8,'big');bh=hx(s['block'])
   edits={x['key']:x['tip']for x in s['edits']};assert n==len(edits)
   oldnodes=dict(nodes)
   for k,t in edits.items():
    if t is None:lanes.pop(k,None)
    else:lanes[k]=dict(key=k,tip=t,score=s['blue'])
   cv,expected_nodes=canon(lanes)
   br=[];lv=[];sc=[];meta=[]
   for k,v in rows:
    if k[0]==71:
     assert len(k)==74 and k[34:42]==rev and k[42:]==bh and len(v) in (0,32,64)
     d,key=k[1],k[2:34];assert prefix(key,d)==key;br.append((d,key,v))
     if v:nodes[d,key]=v
     else:nodes.pop((d,key),None)
    elif k[0]==73:
     assert len(k)==73 and k[33:41]==rev and k[41:]==bh and edits[k[1:33].hex()]==v.hex();lv.append(k[1:33].hex())
    elif k[0]==74:
     assert len(k)==42 and k[1:9]==rev and k[10:]==bh and v[0]==maxd and (len(v)-1)%32==0;sc.append((k[9],[v[i:i+32].hex()for i in range(1,len(v),32)]))
    else:
     assert k[0]==76 and len(k)==33 and k[1:]==bh and len(v)==72;meta.append(v.hex())
   assert br==sorted(br,key=lambda x:(x[0],x[1]))and len(br)==branches and max((d for d,_,_ in br),default=0)==maxd
   changed=[(d,k)for d,k in set(oldnodes)|set(nodes)if oldnodes.get((d,k))!=nodes.get((d,k))]
   assert set(changed)<=set((d,k)for d,k,_ in br)
   if s['reject_inconsistent']:assert root!=cv or nodes!=expected_nodes
   else:assert root==cv and nodes==expected_nodes
   up=sorted(k for k,t in edits.items()if t is not None)
   expired=sorted(k for k,t in edits.items()if t is None)
   promoted=sorted(set(v[:32].hex()for _,_,v in br if len(v)==64 and v[:32].hex()not in edits))
   structural=expired+promoted
   assert lv==up and sc==([(0,up)]if up else[])+([(1,structural)]if structural else[])
   m=s['metadata'];assert meta==([m['payload']+le(m['count']).hex()+m['shortcut']]if m else[])
   s.update(original_root=root,canonical_root=cv,branches=branches,rows=nr0,max_depth=maxd,updated=up,structural=structural,tombstones=sum(not v for _,_,v in br),rows_sha256=sha(wire(rows)),reference_bytes=len(wire(rows)))
   nr+=nr0
 assert next(lines,None)is None
 fact=dict(scope='Exact original incremental SLO SMT build and flush against canonical lane maps; source-fixed historical p655→657→660 with actual 660/661 sequence agreement. Prefix rows in-memory only. Synthetic last-bit collision intentionally refused.',proof=proof,cases=cases,original_reference_sha256=sha(ref.read_bytes()),original_input_sha256=sha((out/'input.txt').read_bytes()),row_comparisons=nr)
 body=json.dumps(fact,sort_keys=True,indent=2)+'\n';p=H/'FIXTURES.json'
 if write:p.write_text(body)
 else:assert p.read_text()==body
 print('original exact row comparisons',nr,'steps',sum(len(c['steps'])for c in cases),'synthetic refusal',sum(s['reject_inconsistent']for c in cases for s in c['steps']))
 return fact
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--out',required=True,type=Path);a.add_argument('--reference',type=Path);a.add_argument('--write',action='store_true');v=a.parse_args()
 if v.reference:compare(v.out,v.reference,v.write)
 else:prepare(v.out)

"""Independent canonical covenant v1 typed preimages, IDs, block mass/lane
cases and original public archive body control. No transaction signing."""
from pathlib import Path
import hashlib,json,gzip,copy,sys
H=Path(__file__).resolve().parent;R=H.parents[1];sys.dont_write_bytecode=True
oracle_dir=H.parent/'transaction-codec'/'fixtures'
assert hashlib.sha256((oracle_dir/'blake3_fixture.py').read_bytes()).hexdigest()=='5e3decca19ed68fad817c1ebcaeef67910b4949ee800b6e3d3ee9b5d2e1a58c6'
sys.path.insert(0,str(oracle_dir))
from blake3_fixture import keyed
P=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert hashlib.sha256(P.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
M=(1<<64)-1; CB=(b'\x01'+bytes(19)).hex(); NATIVE=bytes(20).hex()
def lane(n):return (bytes([0,0,0,n])+bytes(16)).hex()
def le(n,w=8):return n.to_bytes(w,'little')
def var(b):return le(len(b))+b
def b2(b,k):return hashlib.blake2b(b,key=k,digest_size=32).digest()
def canon(t,full=True):
 v=t['version'];p=le(v,2)+le(len(t['inputs']))
 for i in t['inputs']:
  o=i['previousOutpoint'];p+=bytes.fromhex(o['transactionId'])+le(o['index'],4)+var(bytes.fromhex(i['signatureScript']) if full else b'')
  if full and v==0:p+=le(i['sigOpCount'],1)
  p+=le(i['sequence'])
  if full and v==1:p+=le(i['computeBudget'],2)
 p+=le(len(t['outputs']))
 for o in t['outputs']:
  s=bytes.fromhex(o['scriptPublicKey']);p+=le(o['value'])+s[:2]+var(s[2:])
  if v==1:
   c=o['covenant'];p+=bytes([c is not None])
   if c is not None:p+=le(c['authorizingInput'],2)+bytes.fromhex(c['covenantId'])
 p+=le(t['lockTime'])+bytes.fromhex(t['subnetworkId'])+le(t['gas'])
 payload=bytes.fromhex(t['payload']);p+=var(payload if full or v==0 else b'')
 if full and (v==1 or t['storageMass']):p+=le(t['storageMass'])
 return p
def ident(t):
 if t['version']==0:return b2(canon(t,False),b'TransactionID')
 return keyed(keyed(bytes.fromhex(t['payload']),b'PayloadDigest')+keyed(canon(t,False),b'TransactionRest'),b'TransactionV1Id')
def merkle(raw):
 x=[b2(a,b'TransactionHash') for a in raw]
 if not x:return bytes(32)
 while len(x)>1:x=[b2(x[i]+(x[i+1] if i+1<len(x) else bytes(32)),b'MerkleBranchHash') for i in range(0,len(x),2)]
 return x[0]
def inp(seed=7,index=3,budget=0,sigops=0,witness='',seq=M):
 return dict(previousOutpoint={'transactionId':(bytes([seed])*32).hex(),'index':index},signatureScript=witness,sequence=seq,sigOpCount=sigops,computeBudget=budget)
def out(value=9000000000,cov=False,auth=0,cid=7,spk='51'):
 return dict(value=value,scriptPublicKey='0000'+spk,covenant={'authorizingInput':auth,'covenantId':(bytes([cid])*32).hex()} if cov else None)
def tx(version=1,inputs=None,outputs=None,subnet=None,gas=0,payload='',storage=0):
 return dict(version=version,inputs=[inp()] if inputs is None else inputs,outputs=[out()] if outputs is None else outputs,subnetworkId=lane(1) if subnet is None else subnet,gas=gas,payload=payload,storageMass=storage,lockTime=0)
def mass(t):
 if t['subnetworkId']==CB:return (0,0,t['storageMass'])
 s=94+len(bytes.fromhex(t['payload']))+sum(52+(2 if t['version']==1 else 0)+len(bytes.fromhex(i['signatureScript'])) for i in t['inputs'])+sum(18+len(bytes.fromhex(o['scriptPublicKey']))-2+(34 if o['covenant'] is not None else 0) for o in t['outputs'])
 commit=sum(i['computeBudget']*100 if t['version']==1 else i['sigOpCount']*1000 for i in t['inputs'])
 return s+sum(10*len(bytes.fromhex(o['scriptPublicKey'])) for o in t['outputs'])+commit,s*4,t['storageMass']
DEFAULT=[500000,1000000,500000,50,1000000000]
def blockmass(ts,L):
 a=b=c=0;lanes={}
 for t in ts:
  x,y,z=mass(t);a=min(M,a+x);b=min(M,b+y);c=min(M,c+z)
  for n,m,l in [('COMPUTE',a,L[0]),('TRANSIENT',b,L[1]),('STORAGE',c,L[2])]:
   if m>l:return dict(status=n,a=m,b=l)
  if t['subnetworkId']!=CB:
   x=t['subnetworkId']
   if x not in lanes and len(lanes)>=L[3]:return dict(status='LANES',a=len(lanes)+1,b=L[3])
   lanes[x]=min(M,lanes.get(x,0)+t['gas'])
   if lanes[x]>L[4]:return dict(status='GAS',lane=x,a=lanes[x],b=L[4])
 return dict(status='OK',a=a,b=b,c=c,lanes=lanes)
C=[]
def case(name,ts,limits=DEFAULT,expected=None,raw=None,root=None,origin='synthetic',mass_case=True):
 raw=[canon(t) for t in ts] if raw is None else raw
 C.append(dict(name=name,txs=ts,limits=limits,raw=[p.hex() for p in raw],root=(merkle(raw) if root is None else root).hex(),identities=[ident(t).hex() for t in ts],origin=origin,expected=blockmass(ts,limits) if expected is None else expected,mass_case=mass_case))
cb=tx(inputs=[],outputs=[out(1)],subnet=CB,payload='010203')
native=tx(version=0,inputs=[inp(2,sigops=1)],subnet=NATIVE)
a=tx(inputs=[inp(7,budget=2)],outputs=[out(cov=True)],gas=7,storage=11,payload='aabb')
b=tx(inputs=[inp(8,budget=3)],outputs=[out(cov=True,cid=8)],gas=4,storage=12,payload='cc')
c=tx(inputs=[inp(9,budget=0)],outputs=[out(cov=True,cid=9)],subnet=lane(2),gas=1)
case('cov_only_budget2',[cb,a])
nocov=copy.deepcopy(a);nocov['outputs'][0]['covenant']=None
case('same_without_cov_34_bytes_less',[cb,nocov])
case('mixed_native_and_two_user_lanes',[cb,native,a,b,c])
case('same_lane_gas_exact',[cb,a,b],[M,M,M,50,11])
case('same_lane_gas_exceeds',[cb,a,b],[M,M,M,50,10])
case('native_counts_lane_before_new_lane_gas',[cb,native,a],[M,M,M,1,1])
case('coinbase_not_counted_lane',[cb,a],[M,M,M,1,7])
tot=blockmass([cb,a,b],DEFAULT)
case('mass_limits_exact',[cb,a,b],[tot['a'],tot['b'],tot['c'],50,11])
case('compute_precedes_gas',[cb,a,b],[tot['a']-1,M,M,50,10])
case('transient_precedes_storage_gas',[cb,a,b],[M,tot['b']-1,tot['c']-1,50,10])
case('storage_precedes_gas',[cb,a,b],[M,M,tot['c']-1,50,10])
huge=copy.deepcopy(a);huge['gas']=M;huge['storageMass']=M
huge2=copy.deepcopy(b);huge2['gas']=1;huge2['storageMass']=1
case('u64_gas_and_storage_saturate',[cb,huge,huge2],[M,M,M,50,M])
case('saturated_gas_reject',[cb,huge,huge2],[M,M,M,50,M-1])
# Change only the v1 covenant metadata, which must alter the identity.
changed=copy.deepcopy(a);changed['outputs'][0]['covenant']['authorizingInput']=1
case('auth_input_index_unchecked_until_context',[cb,changed])
changedid=copy.deepcopy(a);changedid['outputs'][0]['covenant']['covenantId']=(bytes([99])*32).hex()
case('covenant_id_changes_full_and_id',[cb,changedid])
# Duplicate id despite witness/budget mutation, and same-block double spend/chaining.
dup=copy.deepcopy(a);dup['inputs'][0]['computeBudget']=3;dup['inputs'][0]['signatureScript']='0151'
assert ident(dup)==ident(a) and canon(dup)!=canon(a)
case('duplicate_id_before_double_spend',[cb,a,dup],expected=dict(status='DUPLICATE',id=ident(a).hex()),mass_case=False)
ds=copy.deepcopy(a);ds['outputs'][0]['value']-=1
case('same_outpoint_different_id',[cb,a,ds],expected=dict(status='DOUBLE',id=a['inputs'][0]['previousOutpoint']['transactionId'],a=3),mass_case=False)
chain=copy.deepcopy(b);chain['inputs'][0]['previousOutpoint']={'transactionId':ident(a).hex(),'index':0}
case('same_block_covenant_created_outpoint',[cb,a,chain],expected=dict(status='CHAIN',id=ident(a).hex(),a=0),mass_case=False)
# Wrong full covenant marker/truncation/trailing and old Merkle root after changing cov.
raw=canon(a);marker=b'\x01'+le(0,2)+bytes([7])*32
pos=raw.index(marker);bad=raw[:pos]+b'\x02'+raw[pos+1:]
case('malformed_covenant_marker',[cb,a],raw=[canon(cb),bad],expected=dict(status='MALFORMED'),mass_case=False)
case('truncated_covenant_binding',[cb,a],raw=[canon(cb),raw[:pos+10]],expected=dict(status='MALFORMED'),mass_case=False)
case('trailing_byte',[cb,a],raw=[canon(cb),raw+b'\0'],expected=dict(status='MALFORMED'),mass_case=False)
case('changed_covenant_stale_merkle',[cb,changedid],root=merkle([canon(cb),canon(a)]),expected=dict(status='BAD_MERKLE'),mass_case=False)
# Same actual input/outputs; the script on the supplied UTXO is 135 bytes.
# Body committed budget0 does not by itself establish script execution.
u=tx(inputs=[inp(7,budget=0)],outputs=[out(cov=True)],gas=250,storage=0)
u1=copy.deepcopy(u);u1['inputs'][0]['computeBudget']=1
case('runtime_budget0_body_isolation_pass',[cb,u])
case('runtime_budget1_body_isolation_pass',[cb,u1])
# Actual public historical body, independent original header root.
with gzip.open(P,'rt') as f:next(f);blocks=[json.loads(next(f)) for _ in range(213)]
ts=blocks[212]['transactions'];want=bytes.fromhex(blocks[212]['header']['hashMerkleRoot'])
assert merkle([canon(t) for t in ts])==want
case('original_Custom450_row212_body',ts,root=want,origin='actual public original archive header/body')
D={'reference':'v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04','archive_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'independent_blake3_oracle_sha256':'5e3decca19ed68fad817c1ebcaeef67910b4949ee800b6e3d3ee9b5d2e1a58c6','cases':C}
text='namespace kaspa.covenant_lane_body\nstruct Case{name:str,raw:Vec<Vec<u8>>,root:Vec<u8>,limits:Vec<u64>,status:str,a:u64,b:u64,c:u64,id:Vec<u8>,lane:Vec<u8>}\nfn cases()->Vec<Case>{[\n'
for x in C:
 e=x['expected'];text+='Case{'+f'name:"{x["name"]}",raw:['+','.join(f'hex_bytes("{r}")' for r in x['raw'])+'],root:hex_bytes("'+x['root']+'"),limits:['+','.join(f'{l}u64' for l in x['limits'])+f'],status:"{e["status"]}",a:{e.get("a",0)}u64,b:{e.get("b",0)}u64,c:{e.get("c",0)}u64,id:hex_bytes("{e.get("id","")}"),lane:hex_bytes("{e.get("lane","")}")'+'},\n'
text+=']}\n'
# small exact identities for original cov and mutated auth/id.
for name,t in [('base_cov',a),('changed_auth',changed),('changed_id',changedid),('budget0',u),('budget1',u1)]:
 text+=f'fn {name}_id()->Vec<u8>{{hex_bytes("{ident(t).hex()}")}}\n'
for f,s in [('oracle.json',json.dumps(D,indent=2,sort_keys=True)+'\n'),('vectors.blood',text)]:
 p=H/f
 if '--check' in sys.argv:assert p.read_text()==s
 else:p.write_text(s)
print('body cases',len(C),'mass/lane controls',sum(x['mass_case'] for x in C))

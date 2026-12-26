"""Independent public original header + expected exact opcode adapter cases."""
import hashlib,gzip,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
P=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert hashlib.sha256(P.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
with gzip.open(P,'rt') as f:
 params=json.loads(next(f));headers=[json.loads(next(f))['header'] for _ in range(1200)]
assert params['skip_proof_of_work'] and params['blockrate']['finality_depth']==200
ids=[bytes.fromhex(h['hash']) for h in headers];index={v:i for i,v in enumerate(ids)}
roots=[bytes.fromhex(h['acceptedIdMerkleRoot']) for h in headers];scores=[h['blueScore'] for h in headers]
ps=[None]
for j,h in enumerate(headers):
 work=bytes.fromhex(h['blueWork']).lstrip(b'\0')
 le=lambda n,w=8:n.to_bytes(w,'little')
 levels=h['parentsByLevel'];raw=le(h['version'],2)+le(len(levels))+b''.join(le(len(l))+b''.join(bytes.fromhex(x) for x in l) for l in levels)+b''.join(bytes.fromhex(h[k]) for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
 assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==ids[j]
 if j:
  direct=[index[bytes.fromhex(x)] for x in levels[0]]
  assert all(x<j for x in direct)
  selected=max(direct,key=lambda i:(int(headers[i]['blueWork'],16),ids[i]))
  assert selected==direct[0];ps.append(selected)
def chain(c):
 x=ps[c];r=[]
 while x is not None:r.append(x);x=ps[x]
 return r
cases=[]
def case(name,c,j=None,raw=None,access=True,mismatch=False,inactive=False,empty=False):
 raw=ids[j].hex() if j is not None else raw
 if inactive: exp='SKIP'
 elif not access: exp='UNAVAILABLE'
 elif empty: exp='STACK'
 elif len(bytes.fromhex(raw))!=32:exp='LENGTH'
 elif j is None or j>=c:exp='MISSING'
 elif j not in chain(c):exp='NOT_SELECTED'
 elif min((1<<64)-1,scores[j]+200)<=scores[ps[c]]:exp='TOO_DEEP'
 elif mismatch:exp='FALSE'
 else:exp='OK'
 out=(roots[j] if j is not None and j<c and j in chain(c) else bytes(32))
 if mismatch:out=bytes([out[0]^1])+out[1:]
 cases.append(dict(name=name,child=c,block=j,raw=raw,expected_root=out.hex(),access=access,mismatch=mismatch,inactive=inactive,empty=empty,parent=ps[c],high=scores[ps[c]],low=scores[j] if j is not None else None,selected=j in chain(c) if j is not None and j<c else None,expected=exp))
c=31
case('selected_parent',c,ps[c]);case('ancestor',c,chain(c)[3]);case('genesis_zero_commitment',c,0);case('non_selected',c,next(j for j in range(c-1,-1,-1) if j not in chain(c)))
case('outside_view',c,c);case('absent_hash',c,raw='ff'*32);case('short_hash',c,raw='11'*31);case('long_hash',c,raw='11'*33)
case('empty_stack',c,raw='',empty=True);case('missing_before_stack',c,raw='',access=False,empty=True)
case('missing_accessor',c,ps[c],access=False);case('inactive_without_accessor',c,raw='',access=False,inactive=True)
case('inactive_with_accessor',c,raw='',inactive=True);case('wrong_expected_root',c,ps[c],mismatch=True)
for n in (199,200,201):
 for c in range(205,1000):
  d={scores[ps[c]]-scores[x]:x for x in chain(c)}
  if n in d:
   case('actual_depth_'+str(n),c,d[n]);break
 else:raise RuntimeError('no exact threshold boundary')
case('non_selected_precedes_depth',c,next(j for j in range(c) if j not in chain(c) and scores[ps[c]]-scores[j]>=200))
case('full_near',c,ps[c]);case('full_outside_view',c,c)
# Exact original threshold numeric saturation and equality cases.
M=(1<<64)-1
thresholds=[(200,0,200),(199,0,200),(201,0,200),(M,M-1,200),(M-1,M-3,200),(0,0,0),(5,6,0),(M-1,M-2,1)]
thr=[dict(high=h,low=l,threshold=t,expected=min(M,l+t)>h) for h,l,t in thresholds]
receipt=dict(reference='rusty-kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04',archive_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),archive_scope='header declarations only: original Custom450 skip-PoW retained public archive',cases=cases,thresholds=thr)
j=json.dumps(receipt,indent=2,sort_keys=True)+'\n'
# Blood expected vectors share independent source; compare native Rust later.
def b(s):return str(s).lower()
txt='namespace kaspa.chain_seq_script\nstruct Case {name:str,child:u64,hash:Vec<u8>,commitment:Vec<u8>,access:bool,inactive:bool,empty:bool,expected:str}\n'
for name,cs in [('small_cases',cases[:14]),('full_cases',cases[14:])]:
 txt+=f'fn {name}()->Vec<Case>{{[\n'
 for row in cs:
  txt+=f'Case{{name:"{row["name"]}",child:{row["child"]},hash:hex_bytes("{row["raw"]}"),commitment:hex_bytes("{row["expected_root"]}"),access:{b(row["access"])},inactive:{b(row["inactive"])},empty:{b(row["empty"])},expected:"{row["expected"]}"}},\n'
 txt+=']}\n'
txt+='test "strict depth and u64 saturation match original" {\n'
for row in thr:txt+=f'assert kaspa.archive_seq_accessor.within_threshold({row["high"]}u64,{row["low"]}u64,{row["threshold"]}u64)=={b(row["expected"])}\n'
txt+='}\n'
for file,src in [('source-receipt.json',j),('vectors.blood',txt)]:
 p=H/file
 if '--check' in sys.argv:assert p.read_text()==src,p
 else:p.write_text(src)
print('cases',len(cases),'thresholds',len(thr),'exact boundary child',c,'selected',ps[c])

"""Independent numeric-cache and source-stage ledger from actual original JSON.
No Blood result is used to fill expected fields. Exact original archive only."""
from pathlib import Path
import gzip,json,hashlib,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n:int(n).to_bytes(8,'little');vr=lambda r:le(len(r))+b''.join(map(le,r))
def gen(write=False):
 a=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(a.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(a,'rt')as f: cfg=json.loads(next(f));h=[json.loads(next(f))['header']for _ in range(658)]
 assert cfg['skip_proof_of_work'] and cfg['blockrate']['pruning_depth']==450
 ids=[bytes.fromhex(x['hash'])for x in h]; idx={x:j for j,x in enumerate(ids)}
 scores=[x['blueScore']for x in h];daas=[x['daaScore']for x in h];works=[int(x['blueWork'],16)for x in h];ts=[x['timestamp']for x in h];bits=[x['bits']for x in h];rank=lambda i:(works[i],ids[i])
 past=[];sp=[];chains=[];parents=[];elig=[]
 for j,x in enumerate(h):
  ps=[idx[bytes.fromhex(i)]for i in (x.get('parentsByLevel')or [[]])[0]];parents.append(ps);p={j}
  for r in ps:p|=past[r]
  past.append(p);sp.append(max(ps,key=rank)if ps else None);chains.append(chains[sp[j]]+[j]if ps else [0])
  if not ps:elig.append([]);continue
  s=sp[j]; merge=[s]+sorted(past[j]-{j}-past[s],key=rank,reverse=True);e=[x for x in merge if x and scores[x]>=max(0,scores[j]-64)];assert daas[s]+len(e)==daas[j];elig.append(e)
 def target(b):return (b&0x7fffff)<<(8*((b>>24)-3))
 def compact(v):
  size=(v.bit_length()+7)//8;x=v<<(8*(3-size)) if size<=3 else v>>(8*(size-3))
  if x&0x800000:x>>=8;size+=1
  return (size<<24)|x
 D=[[]];M=[[]];pm=[ts[0]];out=b'KBSTWIN1'+le(len(h));nonfallback=0
 for j in range(1,len(h)):
  s=sp[j];e=elig[j];d=D[s].copy();m=M[s].copy()
  for n,r in enumerate(e,1):
   n+=daas[s]
   if n%2==0:d.append(r)
   if n%10==0:m.append(r)
  d=sorted(d,key=rank)[-32:];m=sorted(m,key=rank)[-27:];D.append(d);M.append(m);assert len(d)==len(set(d))and len(m)==len(set(m))
  if len(d)<16:b=bits[s]
  else:
   r=min(d,key=lambda i:(ts[i],rank(i)));avg=(sum(target(bits[x])for x in d)-target(bits[r]))//(len(d)-1);b=compact(min((1<<255)-1,avg*max(1,max(ts[x]for x in d)-ts[r])//((len(d)-1)*2000)));nonfallback+=1
  t=sorted(ts[i]for i in m);k=min(11,len(t));end=(len(t)+k+1)//2;median=(sum(t[end-k:end])+k//2)//k if k else ts[s];pm.append(median)
  assert b==bits[j] and ts[j]>median,(j,b,bits[j],median,ts[j]);out+=b''.join(map(le,[j,s,daas[j],b,median]))+vr(d)+vr(m)
 wpin=sha(out);previous=json.load(open(P/'archive-official-order-ibd-preparation/FIXTURES.json'));pin=previous['pins'];trusted=json.load(open(P/'archive-trusted-witness-loopback/FIXTURES.json'));assert trusted['pins']['cover_sha']==pin['cover'];owners=trusted['full_rows'];known=trusted['metadata_rows'];print('anchor owners',owners,'metadata',len(known))
 seed=set().union(*(past[i]for i in owners));assert len(seed)==211 and set(known)<=seed and len(known)==77
 result={}
 for high in (655,657):
  data=previous['source_rosters'][f'high{high}'];range_=sorted(past[high]-past[206]);anti=sorted(past[657]-past[high]);assert range_==data['range_rows']and anti==data['antipast_rows'];seen=seed.copy();tip=206;updates=0;overlap=0;buf=b'KBSTHDR1'+le(high)+le(len(range_));commits=0
  for j in range_+anti:
   assert set(parents[j])<=seen
   old=tip;already=j in seen
   if already:assert j in known;overlap+=1
   else:
    assert any(206 in past[p]for p in parents[j]);assert (set(D[j])|set(M[j]))<=seen;seen.add(j);commits+=1
    if rank(j)>rank(tip)and 206 in chains[j]:tip=j;updates+=1
   buf+=b''.join(map(le,[j,old,tip,already]))
  assert tip==657; assert scores[657]-scores[206]==453;assert 206 in chains[high]
  result[str(high)]=dict(range=len(range_),antipast=len(anti),ordinary=commits,trusted_overlap=overlap,tip_changes=updates,header_tip=tip,ledger_digest=sha(buf),header_tip_depth=scores[tip]-scores[206],sink_depth=scores[high]-scores[206],local_genesis_advance=ts[tip]-ts[0],local_cutoff206_tip=max(range(207),key=rank),local_cutoff206_advance=ts[tip]-ts[max(range(207),key=rank)],pruning_gate='Pass'if scores[high]-scores[206]>=450 else 'PointVsSyncerSink')
 result_data=dict(windows_digest=wpin,source_rows=len(h),non_genesis_contexts=len(h)-1,nonfallback=nonfallback,seed_rows=len(seed),trusted_metadata=len(known),actual_prior_capture_high=320,incomplete_captured_range=115,captured_range_antipast=338,frozen_original_cold_context_sha256=sha((P/'post-pruning-header-rust-differential/VERIFICATION.json').read_bytes()),local_source_only=True,actual_status=False,actual_staging_commit=False,current_admission=False,cases=result)
 pins=dict(archive=pin['source'],headers=pin['header_source'],authority=pin['authority'],cover=pin['cover'],point=pin['point'],relay=pin['relay657'],windows=wpin,ledger655=result['655']['ledger_digest'],ledger657=result['657']['ledger_digest'])
 text='namespace kaspa.archive_staged_headers\n'+''.join(f'priv fn pin_{k}()->Vec<u8>{{{list(bytes.fromhex(v))}}}\n'for k,v in pins.items())
 files={'FIXTURES.json':json.dumps(result_data,indent=2,sort_keys=True)+'\n','pins.blood':text}
 for n,v in files.items():
  if write:(H/n).write_text(v)
  else:assert (H/n).read_text()==v
 print(json.dumps(result_data,indent=2));return result_data
if __name__=='__main__':gen('--write' in sys.argv)

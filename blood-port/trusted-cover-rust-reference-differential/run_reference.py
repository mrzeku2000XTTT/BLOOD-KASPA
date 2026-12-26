#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys,runpy,argparse,subprocess,os
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda x,n=8:int(x).to_bytes(n,'little');hx=bytes.fromhex
nums=lambda v:le(len(v))+b''.join(map(le,v));blob=lambda b:le(len(b))+b
from stage_reference import stage
PINS={
'trusted-pruning-window-cover/source-receipt.json':'1e9b4f4ae2a2c62945777a80a59d014f5c5a841c931ffa41ce6157dca180e350'}
Q=P/'pruning-proof-rust-reference-differential';W=P/'contextual-rust-reference-differential'
assert sha((Q/'run_reference.py').read_bytes())=='009387136133ba28fcfc2fc45da46077a42a66f172eaae935bffe0547bc06630'
assert sha((W/'run_reference.py').read_bytes())=='08fb546e6d82a2b5406fda829f1e78af1706f9070eaaafe20975bd184dee9556'
orig=runpy.run_path(str(Q/'run_reference.py'),run_name='prior_canonical_archive')
prior=runpy.run_path(str(W/'run_reference.py'),run_name='prior_context_rows')
def load():
 h,levels,_=orig['load']();h=h[:1053];levels=levels[:1053]
 r=(P/'trusted-pruning-window-cover/source-receipt.json').read_bytes();assert sha(r)==PINS['trusted-pruning-window-cover/source-receipt.json']
 z=json.loads(r);assert z['archive_pin']=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2' and z['rows']==1053
 return h,levels,z
def raw(h):
 b=le(h['version'],2)+le(len(h['parentsByLevel']))+b''.join(le(len(l))+b''.join(map(hx,l))for l in h['parentsByLevel'])
 b+=b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
 b+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 return b+blob(int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0'))+hx(h['pruningPoint'])
def fixture(out):
 h,levels,_=load();n=len(h);ix={v['hash']:i for i,v in enumerate(h)};l=['KBTCIRS1',str(n)]
 for i,q in enumerate(h):
  pp=ix[q['pruningPoint']]if i else n;parents=[[ix[x]for x in p]for p in q['parentsByLevel']]
  line=' '.join(map(str,[q['hash'],q['blueScore'],q['blueWork'].zfill(48),q['bits'],q['timestamp'],q['daaScore'],levels[i],pp,len(parents)]))
  for p in parents:line+=' '+' '.join(map(str,[len(p)]+p))
  l.append(line)
 b=('\n'.join(l)+'\n').encode();out.write_bytes(b);return sha(b)
class Read:
 def __init__(self,p,magic):self.b=p.read_bytes();self.p=0;assert self.take(8)==magic
 def take(self,n):assert self.p+n<=len(self.b);v=self.b[self.p:self.p+n];self.p+=n;return v
 def u(self):return int.from_bytes(self.take(8),'little')
 def v(self):return [self.u()for _ in range(self.u())]
 def end(self):assert self.p==len(self.b)
def compare(out):
 h,levels,z=load();hi,exp,*_=prior['load_inputs']();assert h==hi[:len(h)]
 rr=Read(out/'rows.bin',b'KBTCROW1');assert rr.u()==len(h)-1
 for i in range(1,len(h)):
  row,b,daa,pmt=[rr.u()for _ in range(4)];ds,ps=rr.v(),rr.v();q=exp[i]
  assert row==i and (b,daa,pmt,ds,ps)==(q['bits'],q['daa'],q['pmt'],q['daa_samples'],q['pmt_samples'])
 rr.end()
 r=Read(out/'report.bin',b'KBTCRPT1');assert r.u()==2
 reports=[]
 for x in z['test_cases']:
  point,front,n,score,cut=[r.u()for _ in range(5)];minimum=int.from_bytes(r.take(24),'big')
  assert [point,front,n,score,cut,minimum]==[x[k]for k in ['point','frontier','source_rows','virtual_score','cutoff','minimum_work']]
  k=['anticone','difficulty_cover','legacy_metadata','retained_metadata','header_only_tail'];v=[r.v()for _ in k];assert v==[x[q]for q in k]
  windows=[]
  for _ in range(r.u()):
   own,pmt=r.u(),r.u();ds,ms,cv,miss=[r.v()for _ in range(4)]
   windows.append(dict(owner=own,pmt=pmt,difficulty=ds,median=ms,cover=cv,missing_pmt_metadata=miss))
  assert windows==x['windows'],(point,windows,x['windows'])
  retained=v[3];wire=b'KBTRMD01'+le(len(retained));assert r.u()==len(retained)
  for q in retained:
   row=r.u();id=r.take(32);assert row==q and id==hx(h[row]['hash'])
   start=r.p;bs=r.u();work=r.take(24);sp=r.take(32)
   blues=[r.take(32)for _ in range(r.u())];reds=[r.take(32)for _ in range(r.u())]
   entries=[(r.take(32),r.u())for _ in range(r.u())];assert entries==sorted(entries)
   assert bs==h[q]['blueScore'] and work==int(h[q]['blueWork'],16).to_bytes(24,'big')
   wire+=le(q)+id+blob(raw(h[q]))+r.b[start:r.p]
  md=sha(wire);assert md==x['metadata_digest'],(point,md,x['metadata_digest'])
  pin=b'KBTRCV01'+hx(z['archive_pin'])+b''.join(map(le,[point,front,n,score,cut]))+b''.join(map(nums,v))+minimum.to_bytes(24,'big')+le(len(windows))
  for w in windows:pin+=le(w['owner'])+le(w['pmt'])+b''.join(nums(w[k])for k in ['difficulty','median','cover','missing_pmt_metadata'])
  cv=sha(pin+hx(md));assert cv==x['cover_digest']
  reports.append(dict(point=point,frontier=front,owners=v[0],daa_cover=len(v[1]),legacy=len(v[2]),retained=len(v[3]),tail=len(v[4]),cutoff=cut,minimum_work=minimum,metadata_digest=md,cover_digest=cv,
     pmt_missing_occurrences=sum(len(w['missing_pmt_metadata'])for w in windows),pmt_missing_unique=len({q for w in windows for q in w['missing_pmt_metadata']}),pmt_missing_outside_header_only_tail=len({q for w in windows for q in w['missing_pmt_metadata']}-set(v[4])),windows=windows,rosters=dict(zip(k,v))))
 r.end()
 # Exact prior observed isolated native archival wire, not a genuine
 # historical/current peer stream. Verify every field66 chunk identity
 # and receipt binding against the independently computed Rust digests.
 cap=(P/'archive-trusted-witness-loopback/ACTUAL-TRUSTED.json').read_bytes()
 assert sha(cap)=='fe4ac4bf13830d9a96e83c1158060e356246fa39f302d529fcd7097eb0a252bf'
 c=json.loads(cap);assert c['point']==206 and c['relay']==657 and c['protocol']==11 and c['metadata_count']==77
 assert c['current_admission']==False and c['pmt_complete']==False and c['actual_source_and_requests_verified']==True
 def var(b,i):
  v=0
  for k in range(10):
   x=b[i];i+=1;v|=(x&127)<<(7*k)
   if x<128:return v,i
  raise AssertionError('varint bound')
 chunks=[]
 for e in c['events']:
  if e['field']!=66:continue
  assert e['direction']=='recv' and e['request_id']==e['response_id']==0
  b=hx(e['wire_hex']);assert len(b)==e['bytes'] and sha(b)==e['sha256'];tag,i=var(b,0);n,i=var(b,i);assert tag==(66<<3)|2 and i+n==len(b);chunks.append(b[i:])
 assert len(chunks)==3 and [sha(x)for x in chunks]==z['test_cases'][0]['chunk_hashes']
 wp=sha(b'KBTCW001'+le(len(chunks))+b''.join(map(blob,chunks)))
 assert wp==c['pins']['chunk_pin']==z['test_cases'][0]['wire_pin']
 assert c['pins']['metadata_sha']==reports[0]['metadata_digest'] and c['pins']['cover_sha']==reports[0]['cover_digest']
 observed=dict(actual_capture_sha256=sha(cap),point=206,metadata_chunks=3,inner_chunk_sha256=[sha(x)for x in chunks],inner_pin=wp,original_historical_peer=False,current_admission=False)
 return dict(observed_archival_transport=observed,scope='actual original selected Rust trusted-data method under complete original retained skip-PoW source and explicit single-relay virtual perspective, not current proof or observed actual historical node',rows=len(h),ordinary_rows=len(h)-1,source_pin=z['archive_pin'],archive_sha256=z['source_sha256'],prior_blood_receipt_sha256=PINS['trusted-pruning-window-cover/source-receipt.json'],bounded_traversal_refusals=2,cases=reports,outputs={q:sha((out/q).read_bytes())for q in ['rows.bin','report.bin']},historical_status_authenticated=False,current_import_allowed=False)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--rustc',type=Path);a.add_argument('--fixture-only',action='store_true');a.add_argument('--compare-only',action='store_true');x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 if not x.compare_only:
  p=fixture(o/'input.txt');print('input',p,flush=True)
  if x.fixture_only:quit()
  stage(R,o);subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
  subprocess.run([str(o/'reference'),str(o/'input.txt'),str(o)],check=True)
 r=compare(o);r['input_sha256']=sha((o/'input.txt').read_bytes());(o/'report.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r,indent=2,sort_keys=True))

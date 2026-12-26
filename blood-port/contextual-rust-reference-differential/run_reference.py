#!/usr/bin/env python3
"""Build deterministic original archive inputs, execute original methods, compare
against independently validated Blood receipts. No actual current admission.
"""
from pathlib import Path
import argparse,base64,gzip,hashlib,json,os,struct,subprocess,sys
from stage_reference import stage,PINS
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
INPUTS={
'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz':'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970',
'blood-port/archive-context-windows/source-receipt.json':'f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4',
'blood-port/archive-continuous-pruning-full/source-receipt.json':'c35890da9251bfd124fb30cf6ed1ba7f9045db09db949ca6319aad2d4968050e',
'blood-port/archive-contextual-depth-pruning/source-receipt.json':'a696e4719898612468e1ff9447e8921611df38375867d730005085a3517ae050',
'blood-port/tn10-header-bundle-context/source-receipt.json':'f05fe16a039f20568d129dd8cc7f7f94f45c9aac307035035200a92893bdec1e',
'blood-port/tn10-header-bundle-context/public-header-bundle.json.gz':'6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac'}
def load(rel):
 # These two older receipts can be absent as raw files on a clean clone.
 # Read the exact hash-pinned compressed bytes without modifying any prior package.
 if rel=='blood-port/archive-context-windows/source-receipt.json':
  z=(H/'prior-context320.json.gz.b64').read_bytes()
  assert sha(z)=='9ea3667ec2d7c6d339d6b108628fa3babce4c4db1ace4726835b7c26745216f5'
  b=gzip.decompress(base64.b64decode(b''.join(z.split()),validate=True));assert len(b)==1902641
  if (R/rel).exists():assert b==(R/rel).read_bytes()
 elif rel=='blood-port/archive-continuous-pruning-full/source-receipt.json':
  c=(R/rel).parent/'checkpoints';m=(c/'manifest.json').read_bytes();assert sha(m)=='c38a126de135d96819f2c16cee9c01027d51f69858128f8f50091afa8e3b945f'
  m=json.loads(m)['files']['source-receipt.json'];parts=[]
  for x in m['chunks']:
   q=(c/x['file']).read_bytes();assert sha(q)==x['sha256'] and len(q)==x['bytes'];parts.append(b''.join(q.split()))
  z=base64.b64decode(b''.join(parts),validate=True);assert len(z)==m['compressed_bytes'] and sha(z)==m['compressed_sha256']
  b=gzip.decompress(z);assert len(b)==m['bytes']
  if (R/rel).exists():assert b==(R/rel).read_bytes()
 else:b=(R/rel).read_bytes()
 assert sha(b)==INPUTS[rel],rel
 return gzip.decompress(b) if rel.endswith('.gz') else b
def load_inputs():
 vals=[json.loads(x)for x in load(list(INPUTS)[0]).splitlines()]
 cfg=vals[0];h=[row['header']for row in vals[1:]]
 br=cfg['blockrate'];assert cfg['skip_proof_of_work']
 assert (cfg['difficulty_window_size'],cfg['min_difficulty_window_size'],cfg['past_median_time_window_size'],br['target_time_per_block'],br['difficulty_sample_rate'],br['past_median_time_sample_rate'],br['merge_depth'],br['finality_depth'],br['pruning_depth'])==(32,16,27,1000,2,10,128,200,450)
 a,b,dp,cur,proj=[json.loads(load(k))for k in list(INPUTS)[1:]]
 assert len(h)==5001 and len(a['frames'])==320 and len(b['frames'])==4680
 expected=[None]
 for f in a['frames']:
  x=f['window'];assert x['row']==len(expected)
  expected.append(dict(row=x['row'],selected=x['selected'],blue=x['blues'],red=x['reds'],bits=x['target']['bits'],daa=x['daa_score'],pmt=x['pmt'],daa_samples=x['difficulty_samples'],pmt_samples=x['pmt_samples'],nd=x['non_daa']))
 for f in b['frames']:
  assert f['row']==len(expected)
  expected.append(dict(row=f['row'],selected=f['selected'],blue=f['merges'],red=[],bits=f['bits'],daa=f['daa'],pmt=f['pmt'],daa_samples=f['daa_samples'],pmt_samples=f['pmt_samples']))
 return h,expected,b,dp,cur,proj
MISS=[1,20,320,657,1052,3055,5000]
def synthetic():
 # Explicit modeled 10-BPS rule inputs. Membership already supplied,
 # no current graph or live history. Hash/work ties test deterministic min.
 cases=[]
 for n,p,selected,parent,t0,style in [(0,0,0,0x1e7fffff,100000,'empty'),(149,12,1,0x1d00ffff,200000,'min-minus-one'),(150,11,1,0x1d00ffff,300000,'full-min-tie'),(661,27,1,0x207fffff,400000,'max-clamp'),(661,26,1,0x1e00ffff,500000,'full-varied'),(150,2,1,0x1e7fffff,600000,'min-fast'),(3,1,1,0x1e7fffff,700000,'partial'),(150,27,1,0x1e7fffff,800000,'min-slow')]:
  rows=[]
  for i in range(n+p):
   # IDs distinct but sequence reversed in part, work ties every 7
   ident=(1+n+p-i).to_bytes(32,'big').hex()
   if style=='max-clamp':bits=0x207fffff;ts=t0+i*100000
   elif style in ['full-min-tie','min-fast']:bits=[0x1e7fffff,0x1d00ffff,0x1e00ffff][i%3];ts=t0 if i<n else t0+i
   elif style=='min-slow':bits=0x1e7fffff;ts=t0+i*7000
   else:bits=[0x1e7fffff,0x1d00ffff,0x1e00ffff][i%3];ts=t0+(i*7919)%100000
   rows.append(dict(id=ident,bits=bits,ts=ts,work=(i//7+1).to_bytes(24,'big').hex()))
  cases.append(dict(n=n,p=p,selected=selected,parent=parent,t0=t0,style=style,rows=rows))
 return cases
def fixture(out):
 h,e,b,dp,c,p=load_inputs();ix={v['hash']:i for i,v in enumerate(h)};n=len(h)
 lines=['KBCDIF01',str(n)]
 v=lambda x:' '.join(map(str,[len(x)]+list(x)))
 for i,g in enumerate(h):
  direct=[ix[x]for x in g['parentsByLevel'][0]]if i else []
  q=e[i];sp=q['selected']if i else n;blue=q['blue']if i else [];red=q['red']if i else []
  pp=ix[g['pruningPoint']]if i else n
  if i:
   assert [g['bits'],g['daaScore']]==[q['bits'],q['daa']]
   assert sp==direct[0] and sp==blue[0]
   assert set(blue).isdisjoint(red)
  lines.append(' '.join(map(str,[g['hash'],g['bits'],g['timestamp'],g['blueScore'],g['blueWork'].zfill(48),g['daaScore'],pp,sp,v(direct),v(blue),v(red)])))
 lines.append(v(MISS));changes=b['changes'];assert len(changes)==22;lines.append(str(len(changes)))
 for x in changes:lines.append(f"{x['row']} {x['old']} {x['point']}")
 lines.append(f"{changes[-1]['row']} {changes[-1]['point']}")
 fin=dp['finality'];lines.append(str(len(fin)))
 for x in fin:lines.append(f"{x['tip']} {x['point']}")
 proofs=c['fixtures']['actual_full']['proofs'];assert len(proofs)==len(p['rows'])==251
 lines.append(str(len(proofs)))
 for x,y in zip(proofs,p['rows']):
  assert x['hash']==y['id']
  lines.append(f"{y['header']['bits']} {x['pow']}")
 cases=synthetic();lines.append(str(len(cases)))
 for x in cases:
  lines.append(' '.join(map(str,[x[k]for k in ['n','p','selected','parent','t0']])))
  for y in x['rows']:lines.append(' '.join(map(str,[y[k]for k in ['id','bits','ts','work']])))
 raw=('\n'.join(lines)+'\n').encode();out.write_bytes(raw)
 return sha(raw)
class Read:
 def __init__(self,p,magic):self.data=p.read_bytes();self.pos=0;assert self.take(8)==magic
 def take(self,n):
  assert self.pos+n<=len(self.data)
  b=self.data[self.pos:self.pos+n];self.pos+=n;return b
 def u(self):return int.from_bytes(self.take(8),'little')
 def v(self):return [self.u()for _ in range(self.u())]
 def end(self):assert self.pos==len(self.data)
le=lambda x:struct.pack('<Q',x)
def rv(v):return le(len(v))+b''.join(map(le,v))
def compare(out):
 h,e,b,dp,c,p=load_inputs();ix={v['hash']:i for i,v in enumerate(h)};n=len(h)
 r=Read(out/'archive.bin',b'KBCOUT01');assert r.u()==n
 N=dp['rows'];payload=bytearray(b'KBADPT01'+bytes.fromhex(dp['source'])+le(N));nr=0;retarget=0;refs=0;mrs=0;fps=0;prev=None
 def depthwire(i,s,pv,pt,process,mr,fp,blue,red):
  z=h[i];raw=bytes.fromhex(z['hash']);direct=[ix[q]for q in z['parentsByLevel'][0]]if i else []
  payload.extend(le(i)+raw+le(s)+le(z['blueScore'])+bytes.fromhex(z['blueWork'].zfill(48)))
  payload.extend(b''.join(map(le,[pv,pt,process,mr,fp]))+rv(direct)+rv(blue)+rv(red))
 depthwire(0,N,0,0,0,N,N,[],[])
 for i in range(1,n):
  row,bits,daa,pmt,sample,point,process,mr,fp=[r.u()for _ in range(9)];ad,ap,nd=r.v(),r.v(),r.v();q=e[i]
  assert row==i and (bits,daa,pmt)==(q['bits'],q['daa'],q['pmt']),(i,'numeric')
  assert ad==q['daa_samples'] and ap==q['pmt_samples'],(i,'windows',ad,q['daa_samples'],ap,q['pmt_samples'])
  nde=q.get('nd',[x for x in q['blue']+q['red']if x==0 or h[x]['blueScore']<max(h[i]['blueScore'],64)-64])
  assert nd==sorted(nde),(i,'non-daa')
  assert point==ix[h[i]['pruningPoint']]
  nr+=len(nd);refs+=len(ad)+len(ap);retarget+=bits!=h[q['selected']]['bits']
  if i<N:
   mrs+=mr not in (0,n);fps+=fp not in (0,n)
   depthwire(i,q['selected'],sample,point,process,mr if mr!=n else N,fp if fp!=n else N,q['blue'],q['red'])
 r.end();d=sha(payload);assert d==dp['digest'],(d,dp['digest']);assert (mrs,fps)==(dp['merge_roots'],dp['finality_points'])
 r=Read(out/'miss.bin',b'KBCMISS1');assert r.u()==len(MISS)
 for i in MISS:
  row,bits,daa,pmt=[r.u()for _ in range(4)];ad,ap=r.v(),r.v();q=e[i]
  assert (row,bits,daa,pmt,ad,ap)==(i,q['bits'],q['daa'],q['pmt'],q['daa_samples'],q['pmt_samples'])
 r.end()
 r=Read(out/'prune.bin',b'KBCPRUN1');assert r.u()==len(b['changes'])
 for x in b['changes']:
  assert [r.u()for _ in range(3)]==[x['row'],x['old'],x['point']]
  assert r.v()==[x['point']]
  assert r.take(2)==b'\x01\x01'
 assert r.take(1)==b'\x01';r.end()
 r=Read(out/'finality.bin',b'KBCFIN01');assert r.u()==len(dp['finality'])
 for x in dp['finality']:assert [r.u()for _ in range(4)]==[x['tip'],x['point'],x['vf'],x['vff']]
 r.end();r=Read(out/'current.bin',b'KBCCUR01');proofs=c['fixtures']['actual_full']['proofs'];assert r.u()==len(proofs)
 current=[]
 for x,row in zip(proofs,p['rows']):
  bit=r.u();work=r.take(24).hex();target=r.take(32).hex();passed,level=r.take(2)
  assert bit==row['header']['bits'] and passed==1 and level==x['level']
  current.append(dict(id=x['hash'],bits=bit,work=work,target=target,pow=x['pow'],level=level))
 r.end()
 cases=synthetic();r=Read(out/'synthetic.bin',b'KBCSYN01');assert r.u()==len(cases)
 syn=[]
 for i,x in enumerate(cases):
  assert r.u()==i;bits=r.u();pmt=r.u();syn.append(dict(style=x['style'],bits=bits,pmt=pmt,size=x['n'],pmt_size=x['p']))
 missing_controls=r.u();assert missing_controls==2;r.end()
 report=dict(original_header_rows=n,ordinary_rows=n-1,windows_exact=n-1,retarget_changes=retarget,combined_window_references=refs,non_daa_rows_references=nr,
  depth_digest=d,depth_rows=N,merge_roots=mrs,finality_points=fps,cold_cache_rows=MISS,actual_pruning_advances=len(b['changes']),reordered_history_refused=True,modeled_virtual_finalities=len(dp['finality']),
  current_fixed_targets=len(current),current_context_authenticated=False,current_current_admission=False,synthetic=syn,incomplete_origin_controls=missing_controls,outputs={x:sha((out/x).read_bytes()) for x in ['archive.bin','miss.bin','finality.bin','prune.bin','current.bin','synthetic.bin']})
 return report,current,cases
def main():
 a=argparse.ArgumentParser()
 a.add_argument('--stage',type=Path,required=True)
 a.add_argument('--rustc',type=Path)
 a.add_argument('--fixture-only',action='store_true')
 a.add_argument('--compare-only',action='store_true')
 x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 if not x.compare_only:
  pin=fixture(o/'input.txt');print('input',pin,flush=True)
  if x.fixture_only:return
  stage(R,o);(o/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
  env=dict(os.environ,RUSTC_BOOTSTRAP='1')
  subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],check=True,env=env)
  subprocess.run([str(o/'reference'),str(o/'input.txt'),str(o)],check=True)
 else:pin=sha((o/'input.txt').read_bytes())
 report,current,cases=compare(o);report['input_sha256']=pin
 (o/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 (o/'blood-vectors.json').write_text(json.dumps(dict(current=current,cases=cases,expected=report['synthetic']),separators=(',',':'))+'\n')
 print(json.dumps(report,indent=2,sort_keys=True))
if __name__=='__main__':main()

#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,gzip,base64,os,subprocess,struct
from stage_reference import stage
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda x,n=8:int(x).to_bytes(n,'little');hx=bytes.fromhex
ORIGINAL='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
SOURCE='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'
DESC='33b716e06979b9cc8489be4b9f3081523ba7901611b74745fe0564322ec00cc3'
def load():
 s=P/'scalable-pruning-proof-context';c=s/'checkpoints';m=(c/'manifest.json').read_bytes()
 assert sha(m)=='3c9f27180f065e9f11b58188a94eeedb22a5409285883e89c018a931caca90a5';m=json.loads(m)
 parts=[]
 for x in m['chunks']:
  b=(c/x['file']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'];parts.append(b''.join(b.split()))
 b=gzip.decompress(base64.b64decode(b''.join(parts),validate=True))
 assert len(b)==m['raw_bytes'] and sha(b)==SOURCE==m['raw_sha256'];assert b[:8]==b'KBSPS001'
 if (s/'archive-source.bin').exists():assert (s/'archive-source.bin').read_bytes()==b
 n=int.from_bytes(b[8:16],'little');assert n==3056
 src=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';z=src.read_bytes();assert sha(z)==ORIGINAL
 lines=gzip.decompress(z).splitlines();cfg=json.loads(lines[0]);assert cfg['skip_proof_of_work'] and cfg['max_block_level']==254 and cfg['pruning_proof_m']==16 and cfg['blockrate']['ghostdag_k']==20 and cfg['blockrate']['max_block_parents']==81
 hs=[json.loads(q)['header']for q in lines[1:n+1]]
 def raw(h):
  r=le(h['version'],2)+le(len(h['parentsByLevel']))+b''.join(le(len(q))+b''.join(map(hx,q))for q in h['parentsByLevel'])
  r+=b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
  r+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
  w=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0');return r+le(len(w))+w+hx(h['pruningPoint'])
 p=16;levels=[]
 for i,h in enumerate(hs):
  id=b[p:p+32];lv=b[p+32];size=int.from_bytes(b[p+33:p+37],'little');p+=37;pre=b[p:p+size];p+=size
  assert pre==raw(h) and hx(h['hash'])==id==hashlib.blake2b(pre,digest_size=32,key=b'BlockHash').digest()
  levels.append(lv)
 assert p==len(b)
 d=(P/'archive-pruning-proof-descriptor-builder/source-receipt.json').read_bytes();assert sha(d)==DESC
 r=json.loads(d);assert r['source_pin']==SOURCE and r['source_archive_sha256']==ORIGINAL
 return hs,levels,r
def fixture(out):
 hs,levels,r=load();n=len(hs);ix={h['hash']:i for i,h in enumerate(hs)};lines=['KBPRST01',str(n)]
 for i,h in enumerate(hs):
  pp=ix[h['pruningPoint']]if i else n; parents=[[ix[x]for x in p]for p in h['parentsByLevel']]
  line=' '.join(map(str,[h['hash'],h['blueScore'],h['blueWork'].zfill(48),h['bits'],h['daaScore'],levels[i],pp,len(parents)]))
  for p in parents:line+=' '+' '.join(map(str,[len(p)]+p))
  lines.append(line)
 seq=r['sequence'];lines.append(str(len(seq)))
 for x in seq:lines.append(f"{x['point']} {x['relay']}")
 pairs=[(i,i+1)for i in range(len(seq)-1)]+[(i+1,i)for i in range(len(seq)-1)]+[(1,1),(2,2),(0,2),(2,0)]
 lines.append(str(len(pairs)));lines.extend(f'{d} {c}'for d,c in pairs)
 raw=('\n'.join(lines)+'\n').encode();out.write_bytes(raw);return sha(raw)
class Read:
 def __init__(self,path,magic):self.b=path.read_bytes();self.p=0;assert self.take(8)==magic
 def take(self,n):assert self.p+n<=len(self.b);r=self.b[self.p:self.p+n];self.p+=n;return r
 def u(self):return int.from_bytes(self.take(8),'little')
 def v(self):return [self.u()for _ in range(self.u())]
 def end(self):assert self.p==len(self.b)
def compare(out):
 hs,levels,orig=load();r=Read(out/'descriptors.bin',b'KBPRDO01');seq=orig['sequence'];assert r.u()==len(seq)
 results=[];alllevels=[];allrefs=0;allattempts=0
 for x in seq:
  point,relay,nlev=[r.u()for _ in range(3)];assert (point,relay,nlev)==(x['point'],x['relay'],255)
  rows=[];roster=set()
  for l in range(254,-1,-1):
   meta=[r.u()for _ in range(8)];level,tip,root,count,required,anchor,score,attempts=meta;assert level==l
   work=int.from_bytes(r.take(24),'big');xlev=x['nontrivial_levels'][l]if l<len(x['nontrivial_levels'])else dict(level=l,**x['singleton_genesis_levels']['metadata'])
   assert [xlev[k]for k in ['level','tip','root','count','required','anchor','score','attempts','work']]==meta+[work],(point,l,meta,work,xlev)
   ds=[];wire=bytearray()
   for _ in range(count):
    row,sp,sc=[r.u()for _ in range(3)];w=r.take(24);blue,red=r.v(),r.v()
    wire+=le(row)+le(sp)+le(sc)+w+le(len(blue))+b''.join(map(le,blue))+le(len(red))+b''.join(map(le,red))
    ds.append(dict(row=row,sp=sp,score=sc,work=int.from_bytes(w,'big'),blue=blue,red=red));roster.add(row)
   assert sha(wire)==xlev['color_digest'],(point,l,sha(wire),xlev['color_digest'])
   assert ds[0]['row']==root and ds[-1]['row']==tip
   rows.append(dict(level=l,tip=tip,root=root,count=count,required=required,anchor=anchor,score=score,attempts=attempts,work=work,color_digest=sha(wire),rows=ds))
   allrefs+=count;allattempts+=attempts
  rows.reverse();assert len(roster)==x['unique'] and sum(z['count']for z in rows)==x['references']
  alllevels.append(rows);results.append(dict(point=point,relay=relay,references=x['references'],unique=x['unique'],root0=rows[0]['root'],count0=rows[0]['count'],score0=rows[0]['score'],anchor0=rows[0]['anchor'],blood_prior_full_audit_digest=x['digest'],exact_core_levels=255))
 r.end()
 rc=Read(out/'comparison.bin',b'KBPRCMP1');pairs=rc.u();cmp=[]
 for _ in range(pairs):
  d,c=rc.u(),rc.u();v=rc.take(1)[0];present=rc.take(1)[0];detail=None
  if present:
   l=rc.take(1)[0];a=rc.u();w=[int.from_bytes(rc.take(24),'big')for _ in range(6)]
   detail=dict(level=l,common=a,defender_delta=w[0],challenger_delta=w[1],defender_period=w[2],challenger_period=w[3],defender_total=w[4],challenger_total=w[5])
  cmp.append(dict(defender=d,challenger=c,result=v,detail=detail))
 rc.end()
 controls=(out/'controls.bin').read_bytes();assert controls==b'KBPRNEG1'+b'\x01'*11
 return dict(original_validator_controls=7,genesis_controls=4,control_digest=sha(controls),source=SOURCE,original_source=ORIGINAL,blood_descriptor_receipt=DESC,source_rows=len(hs),descriptors=results,level_references=allrefs,level_count=255*len(seq),attempts=allattempts,comparisons=cmp,output_descriptor_sha256=sha((out/'descriptors.bin').read_bytes()),output_comparison_sha256=sha((out/'comparison.bin').read_bytes())),alllevels
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--rustc',type=Path);a.add_argument('--fixture-only',action='store_true');a.add_argument('--compare-only',action='store_true');x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 if not x.compare_only:
  p=fixture(o/'input.txt');print('input',p,flush=True)
  if x.fixture_only:quit()
  stage(R,o);(o/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
  subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
  subprocess.run([str(o/'reference'),str(o/'input.txt'),str(o)],check=True)
 r,_=compare(o);r['input_sha256']=sha((o/'input.txt').read_bytes());(o/'report.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r,indent=2,sort_keys=True))

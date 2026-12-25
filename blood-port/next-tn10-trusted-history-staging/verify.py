#!/usr/bin/env python3
"""Original archive point206 ordered reconstruction, exact local WAL proof.
Only original source header/body/selected/merge content, not captured wire
or actual authority. Official schema emits the header bytes.
"""
import argparse,gzip,hashlib,itertools,json,os,shutil,subprocess,tempfile,zlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def sha(b):return hashlib.sha256(b).digest()
def le(n,w=8):return int(n).to_bytes(w,'little')
def pin(p,h):
 b=p.read_bytes();assert sha(b).hex()==h,p;return b
def var(n):
 b=bytearray()
 while n>127:b.append((n&127)|128);n>>=7
 b.append(n);return bytes(b)
def field(n,b):return var(n*8+2)+var(len(b))+b
def vfield(n,v):return var(n*8)+var(v) if v else b''
def hashfield(n,b):return field(n,field(1,b))
def fields(b):
 p=0
 def read():
  nonlocal p
  n=0
  for i in range(10):
   c=b[p];p+=1;n|=(c&127)<<(7*i)
   if c<128:return n
  raise ValueError('varint')
 while p<len(b):
  k=read();assert k%8==2
  n=read();assert p+n<=len(b);yield k//8,b[p:p+n];p+=n
def img(val,rev):
 b=b'KBP10DB!'+b'\1'+le(rev)+le(1,4)+le(2,2)+le(len(val),4)+b'\x1c\x01'+val
 return b+le(zlib.crc32(b),4)
def fx(source,upstream):
 for n,h in [
 ('protocol/flows/src/ibd/flow.rs','c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7'),
 ('protocol/flows/src/ibd/trusted_data.rs','05bfa33a2ed7e6b84256141e4967ec06310d617f39ff024caf3647bd26b9a425'),
 ('protocol/flows/src/ibd/streams.rs','3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8'),
 ('consensus/src/processes/pruning_proof/apply.rs','f37466ddc447d27c9d8cad759af156a4e5ddb4597d436c41ee8a168d26f04ebb'),
 ('protocol/p2p/proto/p2p.proto','6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4'),
 ('protocol/p2p/proto/messages.proto','d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3')]:pin(upstream/n,h)
 a=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 src=sha(pin(a,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'))
 old=json.loads(pin(source/'blood-port/archive-pruning-finality-authority/source-receipt.json','d972056c5c0224412b607ed05d77f6adccdf38299b71f3eb3c31516b4109d178'))
 data=json.loads(pin(source/'blood-port/archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'))
 with gzip.open(a,'rt')as f:
  cfg=json.loads(next(f));hs=[json.loads(next(f))['header']for _ in range(1200)]
 assert cfg['skip_proof_of_work'] and cfg['blockrate']['finality_depth']==200 and cfg['blockrate']['ghostdag_k']==20
 h=hs[206];hx=bytes.fromhex
 ids=[hx(x['hash'])for x in hs];idx={x:i for i,x in enumerate(ids)};works=[int(x['blueWork'],16)for x in hs]
 def canonical(h):
  lv=h['parentsByLevel'];w=hx(h['blueWork']).lstrip(b'\0')
  return le(h['version'],2)+le(len(lv))+b''.join(le(len(l))+b''.join(hx(y)for y in l)for l in lv)+b''.join(hx(h[k])for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(w))+w+hx(h['pruningPoint'])
 raws=[canonical(x)for x in hs];assert all(hashlib.blake2b(x,key=b'BlockHash',digest_size=32).digest()==y for x,y in zip(raws,ids))
 source_pin=sha(b'KBPFAU01'+le(len(ids))+b''.join(i+le(len(r))+r for i,r in zip(ids,raws)));assert source_pin.hex()==old['pins']['1200']
 scenario=old['scenarios'][0];assert scenario['point']==206 and scenario['history']==[0,206]
 seg=scenario['segment'];assert seg[0]==206 and seg[-1]==0 and len(seg)==68
 parents=[[]if i==0 else [idx[hx(y)]for y in x['parentsByLevel'][0]]for i,x in enumerate(hs)]
 ranks=lambda i:(works[i],ids[i]);selected=[None if not p else max(p,key=ranks)for p in parents]
 assert seg[1:]==[selected[i]for i in seg[:-1]]
 # Independently derive the original complete past and all-blue merge
 # projections from the fixed public source (no claim complete anticone map).
 past=[]
 for i,p in enumerate(parents):
  z={i}
  for j in p:z|=past[j]
  past.append(z)
 def gd(i):
  j=selected[i];assert j is not None
  merges=[j]+sorted(past[i]-past[j]-{i},key=ranks)
  assert hs[i]['blueScore']==hs[j]['blueScore']+len(merges) and len(past[i])-1==hs[i]['blueScore']
  return vfield(1,hs[i]['blueScore'])+field(2,hx(hs[i]['blueWork']).lstrip(b'\0'))+hashfield(3,ids[j])+b''.join(hashfield(4,ids[k])for k in merges)
 protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
 schema=upstream/'protocol/p2p/proto'
 def q(b):return '"'+''.join('\\%03o'%x for x in b)+'"'
 def packhead(i):
  h=hs[i];text=[f'{k}: {h[k]}'for k in ['version','timestamp','bits','nonce','daaScore','blueScore']]
  text.append('blueWork: '+q(hx(h['blueWork'])))
  text.extend(k+' { bytes: '+q(hx(h[k]))+' }'for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint'])
  cum=0
  for lv,g in itertools.groupby(h['parentsByLevel']):
   cum+=sum(1 for _ in g);text.append(f'parents {{ cumulativeLevel: {cum} '+' '.join('parentHashes { bytes: '+q(hx(x))+' }'for x in lv)+' }')
  return subprocess.check_output([protoc,f'-I{schema}','--encode=protowire.BlockHeader','p2p.proto'],input=' '.join(text).encode())
 heads={i:packhead(i)for i in set(seg)}
 body=bytes.fromhex(data['source_rows'][205]['body_wire']);assert data['source_rows'][205]['id']==ids[206].hex()
 assert bytes.fromhex(data['source_rows'][205]['header_preimage'])==raws[206]
 tx=list(fields(body));assert tx and all(n==1 for n,b in tx)
 full=field(1,heads[206])+b''.join(field(2,b) for _,b in tx)
 hist=field(47,field(1,heads[0])+field(1,heads[206]))
 # Point + actual selected parent as metadata. Anticone-size map is not
 # reconstructed here; this is an explicitly incomplete metadata projection.
 meta=field(66,b''.join(field(1,field(1,heads[i])+field(2,gd(i)))for i in seg[:2]))
 mdone=field(67,b'');entry=field(51,field(1,full));done=field(37,b'')
 tails=[field(51,field(1,field(1,heads[i])))for i in seg[2:]]
 scope=[src,source_pin,ids[0],ids[206],hx(h['utxoCommitment']),hx(h['acceptedIdMerkleRoot'])]
 def mk(frames):
  batches=[len(frames[i:i+12])for i in range(0,len(frames),12)]
  pins=[sha(f)for f in frames]
  p=sha(b'KBTHMNF1'+b''.join(scope)+le(len(frames))+b''.join(pins)+le(len(batches))+b''.join(le(n)for n in batches))
  tr=sha(b'KBTHT001'+p)
  for x in frames:tr=sha(b'KBTHTF01'+tr+sha(x))
  marker=b'KBTHJ001'+p+b'\4'+tr+le(len(frames))+b''.join(le(len(f))+f for f in frames)
  image=sha(img(marker,len(batches)))
  return p,batches,pins,tr,image
 s=['namespace kaspa.tn10_trusted_journal','fn hx(v:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..v.len()/2{let a=v[i*2];let b=v[i*2+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move o}']
 lit=lambda b:'hx(b"'+b.hex()+'")'
 args=['source','generation','genesis','point','root','sequence']
 for name,fr in [('short',[hist,meta,mdone,entry]+tails[:2]+[done]),('long',[hist,meta,mdone,entry]+tails+[done])]:
  p,batches,pins,tr,image=mk(fr)
  print(name,len(fr),'frames',len(batches),'batches','source',src.hex(),'manifest',p.hex(),'transcript',tr.hex(),'image',image.hex(),flush=True)
  s.append(f'fn {name}_frames()->Vec<Vec<u8>>{{['+','.join(lit(f)for f in fr)+']}')
  s.append(f'fn {name}_manifest()->Manifest{{Manifest{{'+','.join(k+':'+lit(v)for k,v in zip(args,scope))+',frame_pins:['+','.join(lit(v)for v in pins)+'],batches:['+','.join(map(str,batches))+']}}')
  for suffix,value in [('pin',p),('transcript',tr),('image',image)]:s.append(f'fn {name}_{suffix}()->Vec<u8>{{{lit(value)}}}')
 s.extend(['''fn complete(m:Manifest,p:[u8],frames:[Vec<u8>])->Option<LocalPlan>{
 let .Ok(s)=begin(m,p) else{return .None}
 let off:u64=0
 for i in 0..m.batches.len(){
   let part:Vec<Vec<u8>>=[]
   for j in 0..m.batches[i]{part.push(frames[off+j].clone())}
   let .Ok(t)=append(s,generation(s),i,part) else{return .None}
   s=t;off+=m.batches[i]
 }
 let .Ok(plan)=finish(s,generation(s)) else{return .None}
 .Some(move plan)
}''',
'''fn repin(m:Manifest,frames:[Vec<u8>])->Manifest{
 let n=m.clone();n.frame_pins=[];for f in frames{n.frame_pins.push(sha(f))};move n
}''',
'''test "short original archival projection exact complete local WAL and restart with rollback controls" {
 let m=short_manifest();let f=short_frames();assert manifest_pin(m)==.Some(short_pin())
 let .Some(p)=complete(m,short_pin(),f) else{assert false;return}
 let r=report(p)
 assert r.transcript==short_transcript()&&r.image==short_image()&&r.metadata==2&&r.bodies==1&&r.tails==2&&r.frames==7&&r.revisions==1
 assert r.content_only&&!r.current_adoption_allowed&&!adoption_allowed(p)
 let .Ok(q)=reopen(m,short_pin(),base(p),wal(p)) else{assert false;return}
 assert image(q)==image(p)&&wal(q)==wal(p)
 let .Ok(s)=begin(m,short_pin()) else{assert false;return}
 assert finish(s,generation(s)) is .Err(.Incomplete)
 assert append(s,[0],0,f) is .Err(.Generation)
 let w=wal(p);w[w.len()-1]=w[w.len()-1]^1
 assert reopen(m,short_pin(),base(p),w) is .Err
 // Phase/interleave checks even after a newly computed malicious pin.
 let re=f.clone();re.swap(3,4);let n=repin(m,re)
 let .Some(pin)=manifest_pin(n) else{assert false;return}
 let .Ok(t)=begin(n,pin) else{assert false;return}
 assert append(t,generation(t),0,re) is .Err(.Body)
 let dup=f.clone();dup[5]=dup[4].clone();let a=repin(m,dup)
 let .Some(ap)=manifest_pin(a) else{assert false;return}
 let .Ok(c)=begin(a,ap) else{assert false;return}
 assert append(c,generation(c),0,dup) is .Err(.Body)
 let z=m.clone();z.root[0]=z.root[0]^1
 let .Some(zp)=manifest_pin(z) else{assert false;return}
 let .Ok(k)=begin(z,zp) else{assert false;return}
 assert append(k,generation(k),0,f) is .Err(.Binding)
 let no=f.clone();no[6]=no[5].clone();let nm=repin(m,no)
 let .Some(np)=manifest_pin(nm) else{assert false;return}
 let .Ok(n)=begin(nm,np) else{assert false;return}
 assert append(n,generation(n),0,no) is .Err
}''',
'''test "full original point206 threshold-chain archival projection exact multi-batch journal restart"{
 let m=long_manifest();let f=long_frames()
 let .Some(p)=complete(m,long_pin(),f) else{assert false;return}
 let r=report(p)
 assert r.transcript==long_transcript()&&r.image==long_image()&&r.metadata==2&&r.bodies==1&&r.tails==66&&r.frames==71&&r.revisions==6
 let .Ok(q)=reopen(m,long_pin(),base(p),wal(p)) else{assert false;return}
 assert image(q)==image(p)&&wal(q)==wal(p)&&!adoption_allowed(q)
 let w=wal(p);assert reopen(m,long_pin(),base(p),w[0..w.len()-1]) is .Err(.Incomplete)
 let .Ok(s)=begin(m,long_pin()) else{assert false;return}
 let batch:Vec<Vec<u8>>=[];for i in 0..12{batch.push(f[i].clone())}
 let .Ok(t)=append(s,generation(s),0,batch) else{assert false;return}
 assert finish(t,generation(t)) is .Err(.Incomplete)
 assert append(t,generation(s),1,batch) is .Err(.Generation)
}'''])
 return '\n'.join(s)+'\n'
def run(a):
 for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ');pin(P/n,h)
 tests=fx(a.source,a.upstream)
 with tempfile.TemporaryDirectory(prefix='tn10-trusted-history-journal-')as tmp:
  d=Path(tmp);names=['storage-codec','storage-value','utxo-persistence','storage-journal','peer-block-body-transport/body',
   'peer-block-body-transport/deps/transaction-codec','peer-block-body-transport/deps/merkle','peer-block-body-transport/deps/peer-header/transport',
   'peer-block-body-transport/deps/peer-header/deps/header-parser','peer-message-stream/deps/grpc-record','pruning-trusted-data-transport']
  for n in names:
   p=d/n;p.mkdir(parents=True)
   for f in (P/n).glob('*.blood'):
    if f.name=='package.blood'or f.name in ('wire.blood','session.blood','record.blood','key.blood','value.blood','codec.blood','fs.blood','journal.blood','disk.blood','header.blood','hash.blood','parse.blood','merkle.blood','tx.blood','transaction.blood','types.blood'):shutil.copyfile(f,p/f.name)
    elif not ('test'in f.name or 'fixture'in f.name or 'vector'in f.name or 'oracle'in f.name):shutil.copyfile(f,p/f.name)
  p=d/'envelope';p.mkdir();names.append('envelope')
  (p/'package.blood').write_text('Package{name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
  shutil.copyfile(P/'peer-message-stream/stream/envelope.blood',p/'envelope.blood')
  p=d/'stage';p.mkdir();names.append('stage')
  for n in ['package.blood','staging.blood']:shutil.copyfile(H/n,p/n)
  (p/'tests.blood').write_text(tests)
  def ws():(d/'workspace.blood').write_text('Workspace{members:'+json.dumps(names)+',toolchain:"0.0.22"}\n')
  ws();env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  def execute(*c):subprocess.run([a.blood,*c],cwd=d,env=env,check=True)
  execute('check');execute('lint','stage')
  if a.engine in ('vm','both'):execute('test','stage','--engine','vm','-k','short','--timeout','240')
  if a.engine in ('native','both'):execute('test','stage','--engine','native','--timeout','300')
  p=d/'rogue';p.mkdir();names.append('rogue')
  (p/'package.blood').write_text('Package{name:"rogue_trusted_journal",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_trusted_history_staging",caps:[.Fs]}]}')
  (p/'probe.blood').write_text('namespace other.consumer\npub fn forge(x:kaspa.tn10_trusted_journal.LocalPlan)->kaspa.tn10_trusted_journal.LocalPlan{kaspa.tn10_trusted_journal.LocalPlan{report:x.report,base:[],wal:[],image:[]}}')
  ws();r=subprocess.run([a.blood,'check'],cwd=d,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
  assert r.returncode!=0 and 'privacy_violation:' in r.stdout,r.stdout
  print('external LocalPlan forge refused')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--upstream',required=True,type=Path);p.add_argument('--blood',default='blood')
 p.add_argument('--engine',choices=['vm','native','both'],default='both');run(p.parse_args())

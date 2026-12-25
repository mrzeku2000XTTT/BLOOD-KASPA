#!/usr/bin/env python3
"""Original recovered archive selected-only index + compiled Rust locator."""
import argparse,gzip,hashlib,json,os,re,runpy,shutil,subprocess,tempfile,zlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def sha(b):return hashlib.sha256(b).digest()
def le(n,w=8):return int(n).to_bytes(w,'little')
def pin(p,h):
 b=p.read_bytes();assert sha(b).hex()==h,p;return b
def fixture(source,upstream,root,temp):
 prior=runpy.run_path(str(P/'next-tn10-atomic-pruning-stage-review/verify.py'))
 src=prior['fixture'](source,upstream).split('test "pure exact original historical proof',1)[0]
 # Exact independent prior pair oracle and immutable source fixtures,
 # generated test helper functions only, not previous test duplication.
 src=src.replace('namespace kaspa.tn10_atomic_pruning','namespace kaspa.tn10_archive_index',1)
 src=src.replace('fn spec()->PairSpec{PairSpec{','fn spec()->kaspa.tn10_atomic_pruning.PairSpec{kaspa.tn10_atomic_pruning.PairSpec{',1)
 src+='\nfn hex(v:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..v.len()/2{let a=v[i*2];let b=v[i*2+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move o}\n'
 hx=bytes.fromhex
 # Exact original archived canonical inputs, separately verify source,
 # every actual original BlockHash and selected chain.
 archive=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 archive_pin=sha(pin(archive,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'))
 rec=json.loads(pin(source/'blood-port/archive-pruning-finality-authority/source-receipt.json','d972056c5c0224412b607ed05d77f6adccdf38299b71f3eb3c31516b4109d178'))
 pr=json.loads(pin(source/'blood-port/archive-pruning-startup-plan/source-receipt.json','86f6390bfaeb67b637ef56431debd9233e31ee4ab4386e622f2e12578846a188'))
 with gzip.open(archive,'rt')as f:
  cfg=json.loads(next(f));hs=[json.loads(next(f))['header']for _ in range(1200)]
 assert cfg['skip_proof_of_work']
 def canonical(h):
  lv=h['parentsByLevel'];w=hx(h['blueWork']).lstrip(b'\0')
  return le(h['version'],2)+le(len(lv))+b''.join(le(len(l))+b''.join(hx(y)for y in l)for l in lv)+b''.join(hx(h[k])for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(w))+w+hx(h['pruningPoint'])
 raws=[canonical(h)for h in hs];ids=[hx(h['hash'])for h in hs];imap={x:i for i,x in enumerate(ids)}
 assert all(hashlib.blake2b(x,key=b'BlockHash',digest_size=32).digest()==i for x,i in zip(raws,ids))
 source_pin=sha(b'KBPFAU01'+le(1200)+b''.join(i+le(len(r))+r for i,r in zip(ids,raws)))
 assert source_pin.hex()==rec['pins']['1200']==pr['source']
 segment=list(reversed(rec['scenarios'][0]['segment']));assert len(segment)==68 and segment[0]==0 and segment[-1]==206
 for a,b in zip(segment,segment[1:]):
  # already validated archived roster, recheck exact first parent chosen by
  # genuine original highest blue work/hash, not current DAG election.
  ps=[imap[hx(p)]for p in hs[b]['parentsByLevel'][0]]
  assert ps[0]==a==max(ps,key=lambda x:(int(hs[x]['blueWork'],16),ids[x]))
 chain=[ids[i]for i in segment];header=[raws[i]for i in segment]
 assert len(set(chain))==68
 sid=sha(b'KBAPSEL1'+le(68)+b''.join(reversed(chain)))
 gen=sha(b'KBAPGEN1'+archive_pin+source_pin+hx(pr['checkpoint_pin'])+hx(pr['window_pin'])+chain[0]+chain[-1]+hx(pr['root'])+hx(pr['sequence'])+sid)
 def named(n):
  q=re.search(r'fn '+n+r'\(\)->Vec<u8>\{hex\(b"([0-9a-f]+)"\)\}',src);assert q,n;return hx(q[1])
 pair_pin=named('expected_pair');assert gen==named('generation_pin') and sid==named('expected_selected')
 anchor=b'KBAXIDX1'+gen+pair_pin+archive_pin+source_pin+hx(pr['checkpoint_pin'])+sid+chain[-1]+hx(pr['root'])+hx(pr['sequence'])
 body=anchor+le(len(chain))+b''.join(i+le(len(r))+r for i,r in zip(chain,header))
 mark=body+sha(body);digest=sha(mark)
 rows=[(b'\x14'+le(i),h)for i,h in enumerate(chain)]+[(b'\x15'+h,le(i))for i,h in enumerate(chain)]+[(b'\x16',le(67)),(b'\x1c\x01',mark)]
 img=b'KBP10DB!'+b'\1'+le(0)+le(len(rows),4)+b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(rows));img+=le(zlib.crc32(img),4)
 wal=b'KBPWAL01'+le(0)+le(zlib.crc32(img[:-4]),4);wal+=le(zlib.crc32(wal),4)
 print('archive chain selected',len(chain),'key rows',len(rows),'marker bytes',len(mark),'index',digest.hex(),'image',sha(img).hex(),'WAL',sha(wal).hex(),flush=True)
 # Exact pinned method, compiled with minimal typed store double of
 # original selected IDs. Capacity-only logarithm trait implemented here.
 sync=pin(upstream/'consensus/src/processes/sync/mod.rs','6fd4c4e8ff27381ffcf31dc93523443f9ab25d57b4e397fe297fa7b9b79c31fc').decode()
 pin(upstream/'consensus/src/model/stores/selected_chain.rs','cc6d6ec4e8d4790c62bd7e844b5cadf044b6a7c32bb679930f6518b99815070f')
 pin(upstream/'consensus/src/model/stores/mod.rs','eb09898a2c48b9d0dd3caff18a3df98ea94f7453915108beb4ecf04b6d004fd4')
 fn=sync[sync.index('    pub fn create_virtual_selected_chain_block_locator('):sync.index('    pub fn get_missing_block_body_hashes(',sync.index('    pub fn create_virtual_selected_chain_block_locator('))]
 rust='''use std::io::{self,BufRead};
type Hash=[u8;32];
#[allow(dead_code)]
#[derive(Debug)] enum SyncManagerError{BlockNotInSelectedParentChain(Hash),LowHashHigherThanHighHash(Hash,Hash)}
type SyncManagerResult<T>=Result<T,SyncManagerError>;
struct Store{ids:Vec<Hash>}
impl Store{fn read(&self)->&Self{self}fn get_by_hash(&self,h:Hash)->Result<u64,()>{self.ids.iter().position(|x|*x==h).map(|x|x as u64).ok_or(())}
 fn get_by_index(&self,i:u64)->Result<Hash,()>{self.ids.get(i as usize).copied().ok_or(())}
 fn get_tip(&self)->Result<(u64,Hash),()>{Ok((self.ids.len() as u64-1,*self.ids.last().unwrap()))}}
struct Pruning{h:Hash}impl Pruning{fn read(&self)->&Self{self}fn pruning_point(&self)->Result<Hash,()>{Ok(self.h)}}
struct SyncManager{pruning_point_store:Pruning,selected_chain_store:Store}
trait Optional<T>{fn optional(self)->Result<Option<T>,()>;}impl<T> Optional<T> for Result<T,()>{fn optional(self)->Result<Option<T>,()>{Ok(self.ok())}}
trait Cap{fn ceiling_log_base_2(self)->u32;}impl Cap for u64{fn ceiling_log_base_2(self)->u32{if self<=1{0}else{64-(self-1).leading_zeros()}}}
impl SyncManager{METHOD}
fn main(){let ids:Vec<Hash>=vec![IDS];let m=SyncManager{pruning_point_store:Pruning{h:ids[0]},selected_chain_store:Store{ids:ids.clone()}};
 for line in io::stdin().lock().lines(){let l=line.unwrap();let mut s=l.split_whitespace().map(|v|v.parse::<usize>().unwrap());let low=s.next().unwrap();let high=s.next().unwrap();
 match m.create_virtual_selected_chain_block_locator(Some(ids[low]),Some(ids[high])){
 Ok(r)=>println!("{}",r.iter().map(|h|ids.iter().position(|x|x==h).unwrap().to_string()).collect::<Vec<_>>().join(",")),
 Err(SyncManagerError::LowHashHigherThanHighHash(..))=>println!("R"),Err(_)=>println!("U")}}}
'''.replace('METHOD',fn).replace('IDS',','.join('['+','.join(map(str,h))+']'for h in chain))
 (temp/'locator.rs').write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition=2024',str(temp/'locator.rs'),'-o',str(temp/'locator')],check=True)
 pairs=[(l,h)for l in range(68)for h in range(68)]
 oracle=subprocess.run([str(temp/'locator')],input=''.join(f'{l} {h}\n'for l,h in pairs),text=True,capture_output=True,check=True).stdout.splitlines()
 def py(l,h):
  if l>h:return None
  out=[];step=1;cur=h
  while cur>l:
   out.append(cur)
   if cur<step:break
   cur-=step;step*=2
  return out+[l]
 assert oracle==[','.join(map(str,py(l,h))) if l<=h else 'R'for l,h in pairs]
 print('compiled exact Rust locator on all',len(pairs),'known ordered endpoint pairs; independent locator matches, reversed errors',flush=True)
 # Compare broad, bounded sample over actual native query; VM pure path
 # only because actual durable Recovered needs host filesystem.
 sample=sorted({(i,i)for i in range(68)}|{(0,i)for i in range(68)}|{(i,67)for i in range(68)}|{(i,i+7)for i in range(61)}|{(67,0),(20,19)})
 print('native Blood locator sample',len(sample),'cases,',sum(l<=h for l,h in sample),'success',flush=True)
 lit=lambda b:'hex(b"'+b.hex()+'")'
 src+=f'fn isolated_root()->str{{"{root}"}}\n'
 for n,v in [('expected_index',digest),('expected_image_sha',sha(img)),('expected_wal_sha',sha(wal)),('unknown_archive',ids[1]if 1 not in segment else ids[2])]:
  src+=f'fn {n}()->Vec<u8>{{{lit(v)}}}\n'
 assert ids[1] not in chain or ids[2]not in chain
 src+='fn archive_records()->Vec<Raw>{['+','.join('Raw{id:'+lit(i)+',canonical:'+lit(r)+'}'for i,r in zip(chain,header))+']}\n'
 # Exact compiled Rust output translated only to known index rows;
 # actual Blood locator returns hashes, compare whole bytes.
 src+='fn oracle_cases()->Vec<Case>{['+','.join(f'Case{{low:{l},high:{h},path:['+','.join(map(str,py(l,h)or[]))+']}'for l,h in sample)+']}\n'
 src+='''
struct Case{low:u64,high:u64,path:Vec<u64>}
test "pure archive index path uses existing disposable-root guard" {
 assert paths(isolated_root()).is_some()&&paths("/tmp/real-kaspa").is_none()
}
test "native recovered actual archive index exact lookup and locator, cold restart and corrupt refusal"{
 provide {std.sys.Host}{
  let root=isolated_root()
  let .Some(ar)=kaspa.tn10_atomic_recovery.paths(root) else{assert false;return}
  let .Ok(c)=kaspa.tn10_atomic_pruning.open_archival(archive_wire(),archive_pin()) else{assert false;return}
  let s=spec();let hm=history_manifest();let um=snapshot_manifest()
  let .Some(h)=make_history(hm) else{assert false;return};let .Some(u)=make_snapshot(um) else{assert false;return}
  let .Ok(j)=kaspa.tn10_atomic_pruning.prepare(c,s,expected_pair(),hm,h,um,u) else{assert false;return}
  let .Ok(p)=kaspa.tn10_atomic_recovery.begin(ar,c,s,expected_pair(),h,u,j) else{assert false;return}
  assert kaspa.tn10_atomic_recovery.commit(p) is .Ok
  let .Ok(recovered)=kaspa.tn10_atomic_recovery.reopen(ar,c,s,expected_pair(),hm,um,chunks()) else{assert false;return}
  let raw=archive_records()
  let .Ok(plan)=prepare(recovered,raw,expected_index()) else{assert false;return}
  assert index_pin(plan)==expected_index()&&sha(image(plan))==expected_image_sha()
  let foreign=raw.clone();foreign[0].id=hex(b"f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370")
  assert prepare(recovered,foreign,expected_index()) is .Err(.Binding)
  let wrong=raw.clone();wrong[5].canonical[10]=wrong[5].canonical[10]^1
  assert prepare(recovered,wrong,expected_index()) is .Err(.Identity)
  let .Some(path)=paths(root) else{assert false;return}
  let .Ok(_)=initialize(path,recovered,plan) else{assert false;return}
  assert initialize(path,recovered,plan) is .Err(.Existing)
  let diskbase=std.sys.Fs.read(path.checkpoint)?;let diskwal=std.sys.Fs.read(path.wal)?
  assert diskbase==image(plan)&&sha(diskwal)==expected_wal_sha()
  // No original Raw/Plan or prior index view passed to disk reopen.
  let .Ok(v)=reopen(path,recovered,expected_index()) else{assert false;return}
  let r=inspect(v)
  assert r.archival_only&&!r.current_chain_authenticated&&!r.current_sync_allowed&&r.paired_generation==generation_pin()&&r.header_count==68
  for i in 0..68{
    let .Some(e)=by_hash(v,raw[i].id) else{assert false;return}
    assert e.index==i&&e.canonical==raw[i].canonical&&e.id==raw[i].id&&e.archival_only
    let .Some(q)=at(v,i) else{assert false;return};assert q.id==e.id
  }
  assert by_hash(v,unknown_archive()).is_none()&&at(v,68).is_none()&&by_hash(v,[1,2]).is_none()
  let tn=hex(b"f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370")
  assert by_hash(v,tn).is_none()&&locator(v,tn,tn) is .Err(.Unavailable)&&locator(v,tn,raw[67].id) is .Err(.Unavailable)
  for x in oracle_cases(){
    let res=locator(v,raw[x.low].id,raw[x.high].id)
    if x.low>x.high{assert res is .Err(.Reversed)}
    else{
      let .Ok(ids)=res else{assert false;return}
      assert ids.len()==x.path.len()
      for i in 0..ids.len(){assert ids[i]==raw[x.path[i]].id}
    }
  }
  assert reopen(path,recovered,[1]) is .Err(.Binding)
  // Coherent valid codec and WAL anchor, but mismatched reverse index.
  let rows=plan.rows.clone()
  for i in 0..rows.len(){if rows[i].key==rkey(raw[5].id){rows[i].value=idx(6)}}
  let .Ok(foreign)=kaspa.persist.initial(rows) else{assert false;return}
  let im=kaspa.persist.encode(foreign);let wal=kaspa.journal.wal_header(foreign)
  std.sys.Fs.write_durable(path.checkpoint,im,std.os.SyncMode.Stable)?;std.sys.Fs.write_durable(path.wal,wal,std.os.SyncMode.Stable)?
  assert kaspa.journal.recover(path.checkpoint,path.wal) is .Ok
  assert reopen(path,recovered,expected_index()) is .Err(.Corrupt)
  assert std.sys.Fs.read(path.checkpoint)?==im&&std.sys.Fs.read(path.wal)?==wal
  std.sys.Fs.write_durable(path.checkpoint,diskbase,std.os.SyncMode.Stable)?
  std.sys.Fs.write_durable(path.wal,diskwal[0..diskwal.len()-1],std.os.SyncMode.Stable)?
  assert reopen(path,recovered,expected_index()) is .Err
  std.sys.Fs.write_durable(path.wal,diskwal,std.os.SyncMode.Stable)?
  assert reopen(path,recovered,expected_index()) is .Ok
 }
}
'''
 return src
def run(a):
 for row in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=row.split('  ');pin(P/n,h)
 with tempfile.TemporaryDirectory(prefix='blood-archive-pair-',dir='/tmp')as root,tempfile.TemporaryDirectory(prefix='tn10-archive-index-recovery-')as tmp:
  d=Path(tmp);names=['storage-codec','storage-value','utxo-state','utxo-persistence','utxo-commitment','storage-journal','pruning-utxo-import',
   'peer-block-body-transport/body','peer-block-body-transport/deps/transaction-codec','peer-block-body-transport/deps/merkle',
   'peer-block-body-transport/deps/peer-header/transport','peer-block-body-transport/deps/peer-header/deps/header-parser',
   'peer-message-stream/deps/grpc-record','pruning-trusted-data-transport']
  for n in names:
   p=d/n;p.mkdir(parents=True)
   for f in (P/n).glob('*.blood'):
    if not any(x in f.name for x in ['test','fixture','vector','oracle']):shutil.copyfile(f,p/f.name)
  for n,prior,src in [('trusted-stage','next-tn10-trusted-history-staging','staging.blood'),
                       ('snapshot-stage','next-tn10-pruning-snapshot-staging','staging.blood'),
                       ('combined','next-tn10-atomic-pruning-stage-review','atomic.blood'),
                       ('durable','next-tn10-atomic-pruning-recovery','recovery.blood')]:
   p=d/n;p.mkdir();names.append(n)
   for f in ('package.blood',src):shutil.copyfile(P/prior/f,p/f)
  p=d/'envelope';p.mkdir();names.append('envelope')
  (p/'package.blood').write_text('Package{name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
  shutil.copyfile(P/'peer-message-stream/stream/envelope.blood',p/'envelope.blood')
  p=d/'index';p.mkdir();names.append('index')
  for f in ('package.blood','index.blood'):shutil.copyfile(H/f,p/f)
  (p/'tests.blood').write_text(fixture(a.source,a.upstream,root,d))
  def ws():(d/'workspace.blood').write_text('Workspace {members:'+json.dumps(names)+',toolchain:"0.0.22"}\n')
  ws();env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  def execute(*c):subprocess.run([a.blood,*c],cwd=d,env=env,check=True)
  execute('check');execute('lint','index')
  if a.engine in ('vm','both'):execute('test','index','--engine','vm','-k','pure','--timeout','120')
  if a.engine in ('native','both'):
   execute('test','index','--engine','native','--timeout','360')
   files=sorted(Path(root).iterdir());assert len(files)==10 and all(f.is_file()and not f.is_symlink()for f in files)
   for f in files:
    if f.name.startswith('archive-chain-index'):print(f.name,len(f.read_bytes()),sha(f.read_bytes()).hex(),flush=True)
  p=d/'rogue';p.mkdir();names.append('rogue')
  (p/'package.blood').write_text('Package{name:"rogue_archive_index",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_archive_index_recovery",caps:[.Fs]}]}')
  (p/'forge.blood').write_text('namespace unrelated.consumer\npub fn forge(v:kaspa.tn10_archive_index.View)->kaspa.tn10_archive_index.View{kaspa.tn10_archive_index.View{digest:[],pair:v.pair,entries:[],snapshot:v.snapshot}}')
  ws();z=subprocess.run([a.blood,'check'],cwd=d,env=env,capture_output=True,text=True)
  assert z.returncode!=0 and 'privacy_violation:' in z.stdout+z.stderr,z.stdout+z.stderr
  print('external archive-index View forge refused')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--upstream',required=True,type=Path);p.add_argument('--blood',default='blood');p.add_argument('--engine',choices=['vm','native','both'],default='both');run(p.parse_args())

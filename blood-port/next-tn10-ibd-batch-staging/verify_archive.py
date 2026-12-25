#!/usr/bin/env python3
"""Exact archived current-unauthorized header index batch journal oracle."""
import argparse,hashlib,json,os,random,shutil,struct,subprocess,tempfile,zlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def h(b):return hashlib.sha256(b).digest()
def pin(p,d):b=p.read_bytes();assert h(b).hex()==d,p;return b
def le(n,w=8):return int(n).to_bytes(w,'little')
def crc(b):return le(zlib.crc32(b)&0xffffffff,4)
def row(r):k,v=r;return le(len(k),2)+le(len(v),4)+k+v
def snapshot(rows,rev):
 x=b'KBP10DB!'+b'\1'+le(rev)+le(len(rows),4)+b''.join(row(r)for r in sorted(rows));return x+crc(x)
def wal_header(b,rev):x=b'KBPWAL01'+le(rev)+crc(b[:-4]);return x+crc(x)
def frame(r0,r1,rev):
 before,after=snapshot(r0,rev),snapshot(r1,rev+1);rem=[r for r in r0 if r not in r1];add=[r for r in r1 if r not in r0]
 b=le(rev)+le(rev+1)+crc(before[:-4])+crc(after[:-4])+le(len(rem),2)+le(len(add),2)+le(len(after),4)+b''.join(map(row,rem+add))+after
 a=b'FRM1'+le(len(b),4);x=a+crc(a)+b;x+=crc(x)
 return bytes(c for x in x for c in (160|(x>>4),160|(x&15)))
def fixture(source,upstream,d):
 prev=source/'blood-port/archive-persistent-chain-index/generate.py';s=pin(prev,'263ef60ff269c8d1fbeacfaa7ed91f01f8bee8bc3aa6c4334b40944d46865a55').decode()
 for n,p in [('archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'),('historical-transaction-replay-extended/source-receipt.json','b1c75eaf914e8d3078ea53e3a6b0380086064689cf6168fcf32e21831d90601a'),('archive-ordinary-replay-extended/fixture-manifest.json','8a6b351961794057befa52cd76f45c3176c8df7509b4bad41ad8b5f8dbcae787')]:pin(source/'blood-port'/n,p)
 # Checked exact prior independent oracle prefix only, before outputs/writes.
 v={'__file__':str(prev)};exec(compile(s.split('tips=[211,212',1)[0],str(prev),'exec'),v)
 old=json.loads(pin(P/'archive-persistent-chain-index/index-receipt.json','2630de53a1bf2302d0c90f963e148a5df280ccd9d90c488090f9bbd799cb7a63'))
 cat=v['cat'];cd=v['catalog_digest'];sd=v['sd'];arch=v['arc_hash'];g=v['genesis'];frames=v['frames'];rows=v['source'];chain=v['chain']
 assert len(cat)==88299 and h(cat).hex()=='d21eb6180130b4e90d03688c3ccd0466b3c97e5fb2ab5a867f19dbc9bb0ad1b7' and cd.hex()==old['catalogue_digest'] and sd.hex()==old['source_digest']
 assert all(h(r['header_preimage'])==v['blocks'][i][136:168] and hashlib.blake2b(r['header_preimage'],key=b'BlockHash',digest_size=32).digest()==r['id'] for i,r in enumerate(rows))
 gen=h(b'KBIBDGEN'+cd+sd+arch+h(cat));ids=[g]+[r['id']for r in rows]
 def common(a,b):
  a=chain(a);b=chain(b);n=0
  while n<min(len(a),len(b)) and a[n]==b[n]:n+=1
  return a[n-1],a[n:][::-1],b[n:]
 # Exact pinned Rust method against typed in-memory parent-store service;
 # no upstream consensus or reachability tree emulation claim.
 rust=pin(upstream/'consensus/src/processes/traversal_manager.rs','f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae').decode();method=rust[rust.index('    pub fn calculate_chain_path('):rust.index('    pub fn anticone(')]
 parents=[0]+[r['window']['selected']for r in frames]
 src='''use std::io::{self,BufRead}; type Hash=u64; struct ChainPath{added:Vec<Hash>,removed:Vec<Hash>}
trait CollectVec:Iterator+Sized{fn collect_vec(self)->Vec<Self::Item>{self.collect()}}impl<T:Iterator>CollectVec for T{}
struct Service{p:Vec<Hash>}impl Service{
 fn default_backward_chain_iterator(&self,from:Hash)->std::vec::IntoIter<Hash>{let mut x=from;let mut o=vec![x];while x!=0{x=self.p[x as usize];o.push(x)}o.into_iter()}
 fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool{self.default_backward_chain_iterator(b).any(|x|x==a)}
 fn backward_chain_iterator(&self,to:Hash,common:Hash,include:bool)->std::vec::IntoIter<Hash>{let mut v:Vec<Hash>=self.default_backward_chain_iterator(to).take_while(|x|*x!=common).collect();if include{v.push(common)}v.into_iter()}
 fn forward_chain_iterator(&self,common:Hash,to:Hash,include:bool)->std::vec::IntoIter<Hash>{let mut v:Vec<Hash>=self.backward_chain_iterator(to,common,include).collect();v.reverse();v.into_iter()}}
struct Manager{reachability_service:Service}impl Manager{METHOD}
fn main(){let m=Manager{reachability_service:Service{p:vec![PARENTS]}};for x in io::stdin().lock().lines(){let x=x.unwrap();let mut q=x.split_whitespace().map(|x|x.parse::<u64>().unwrap());let r=m.calculate_chain_path(q.next().unwrap(),q.next().unwrap(),None);println!("{:?}|{:?}",r.removed,r.added)}}
'''.replace('METHOD',method).replace('PARENTS',','.join(map(str,parents)))
 (d/'oracle.rs').write_text(src);subprocess.run(['rustc','--edition=2024',str(d/'oracle.rs'),'-o',str(d/'oracle')],check=True)
 tips=old['tips'];r=random.Random(6010);pairs=list(zip(tips,tips[1:]))+[(r.randrange(222),r.randrange(222))for _ in range(256)]
 q=subprocess.check_output([str(d/'oracle')],input=''.join(f'{a} {b}\n'for a,b in pairs).encode()).decode().splitlines()
 assert all([json.loads(x)for x in z.split('|')]==list(common(a,b)[1:])for z,(a,b)in zip(q,pairs));assert len(q)==264
 print('exact Rust traversal method: 264 path differentials',flush=True)
 def make(t):
  p=chain(t);b=v['blocks'][t-1];marker=b'KBIBDARC'+b'\1'+gen+cd+sd+arch+le(t)+b[8:40]+b[40:72]+b[72:104]+b[104:136]+b[136:168]+b[168:200]+v['chain_hash'](t)
  roster=b'KBIBDROW'+le(len(p));rr=[]
  for n,i in enumerate(p):
   rid=ids[i];roster+=le(i)+rid
   if n:
    x=v['blocks'][i-1];roster+=x[136:168]+x[168:200]+x[40:72]+x[72:104]+x[104:136]
   rr += [(b'\x14'+le(n),rid),(b'\x15'+rid,le(n))]
  rr += [(b'\x16',le(len(p)-1)),(b'\x1c\x01',marker+h(roster))];return rr
 base=snapshot(make(tips[0]),0);wal=wal_header(base,0);stages=[]
 for j,(a,b)in enumerate(zip(tips,tips[1:])):
  com,removed,added=common(a,b);f=frame(make(a),make(b),j);wal+=f
  assert old['paths'][j]==dict(old=a,new=b,common=com,removed=removed,added=added)
  stages.append(dict(from_id=ids[a],to_id=ids[b],common=ids[com],remove=[ids[x]for x in removed],add=[ids[x]for x in added],im=h(snapshot(make(b),j+1)),frame=h(f),path=v['chain_hash'](b),prefix=len(wal)))
 print('prior catalogue',len(cat),h(cat).hex(),'generation',gen.hex(),'base',h(base).hex(),'WAL',len(wal),h(wal).hex(),flush=True)
 for j,e in enumerate(stages):print('stage',j,tips[j],tips[j+1],len(e['remove']),len(e['add']),e['im'].hex(),e['frame'].hex(),flush=True)
 lit=lambda b:'hx(b"'+b.hex()+'")';vec=lambda xs:'['+','.join(lit(x)for x in xs)+']'
 s='''namespace kaspa.tn10_ibd_batch
fn hx(s:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..s.len()/2{let a=s[2*i];let b=s[2*i+1];o.push(((if a<58{a-48}else{a-87})<<4)|(if b<58{b-48}else{b-87}))};move o}
'''
 for n,b in [('source_raw',cat),('expected_gen',gen),('first_tip',ids[tips[0]]),('base_sha',h(base)),('wal_sha',h(wal)),('final_sha',stages[-1]['im'])]:s+=f'fn {n}()->Vec<u8>{{{lit(b)}}}\n'
 s+='fn intents()->Vec<Intent>{['+','.join(f'Intent{{generation:expected_gen(),catalog:{lit(cd)},before_revision:{j},before_tip:{lit(e["from_id"])},after_tip:{lit(e["to_id"])},common:{lit(e["common"])},removed:{vec(e["remove"])},added:{vec(e["add"])}}}'for j,e in enumerate(stages))+']}\n'
 for name,k in [('images','im'),('frames','frame'),('path_pins','path')]:s+=f'fn {name}()->Vec<Vec<u8>>{{{vec([e[k]for e in stages])}}}\n'
 s+='fn prefixes()->Vec<u64>{['+','.join(str(e['prefix'])for e in stages)+']}\n'
 return s+'''
test "pure scope rejects missing malformed pinned catalogue"{
 assert kaspa.archiveindex.open_batch_archive([]).is_none()
 assert kaspa.archiveindex.open_batch_archive([75,66,65,73,68,88,48,49,1]).is_none()
}
test "native original archive selected header batch reorg, exact full journal replay and partial refusal"{
 let raw=source_raw();let .Some(a)=kaspa.archiveindex.open_batch_archive(raw) else{assert false;return}
 let wrong=raw.clone();wrong[30]=wrong[30]^1;assert kaspa.archiveindex.open_batch_archive(wrong).is_none()
 let .Ok(s)=initialize(a,first_tip()) else{assert false;return};assert sha(image(s))==base_sha()&&archive_scope(a).generation==expected_gen()
 let base=image(s);let wal=header(s);let p=s.clone();let req=intents()
 let im=images();let fr=frames();let pins=path_pins();let pr=prefixes()
 // Entire two-remove/three-add first true archive divergence is one WAL frame.
 let bad=req[0].clone();bad.removed.swap(0,1);assert prepare(a,p,bad) is .Err(.Path)
 let cross=req[0].clone();cross.added.swap(0,1);assert prepare(a,p,cross) is .Err(.Path)
 let wronggen=req[0].clone();wronggen.generation[0]=wronggen.generation[0]^1;assert prepare(a,p,wronggen) is .Err(.Generation)
 let stale=req[0].clone();stale.before_revision=1;assert prepare(a,p,stale) is .Err(.Revision)
 for i in 0..req.len(){
  let .Ok(t)=prepare(a,p,req[i]) else{assert false;return}
  let q=receipt(t);assert q.scope.archival_only&&!q.state_written&&!q.current_authority&&q.before_revision==i&&q.after_revision==i+1
  assert q.removed==req[i].removed&&q.added==req[i].added&&q.common==req[i].common&&q.after_image_pin==im[i]&&q.frame_pin==fr[i]&&q.path_pin==pins[i]
  wal.push_bytes(frame(t));assert wal.len()==pr[i];p=next(t);assert sha(image(p))==im[i]
 }
 assert sha(wal)==wal_sha()&&sha(image(p))==final_sha()
 let .Ok(r)=review_replay(a,first_tip(),req,base,wal) else{assert false;return}
 assert image(recovered_projection(r))==image(p)&&recovered_receipts(r).len()==8&&recovered_wal_pin(r)==wal_sha()&&!current_admission_allowed(r)
 // Actual underlying WAL replay preserves only the complete old state
 // through the first multi-header physical frame and final branch tears.
 let .Ok(anchor)=kaspa.persist.decode(base) else{assert false;return}
 for cut in [25u64,100,pr[0]-1]{let .Ok(z)=kaspa.journal.replay(anchor,wal[0..cut]) else{assert false;return};assert z.incomplete_tail&&z.frames==0&&sha(kaspa.persist.encode(z.snapshot))==base_sha()}
 let .Ok(done)=kaspa.journal.replay(anchor,wal[0..pr[0]]) else{assert false;return};assert !done.incomplete_tail&&done.frames==1&&sha(kaspa.persist.encode(done.snapshot))==im[0]
 let .Ok(torn)=kaspa.journal.replay(anchor,wal[0..pr[0]+1]) else{assert false;return};assert torn.incomplete_tail&&torn.frames==1&&sha(kaspa.persist.encode(torn.snapshot))==im[0]
 let .Ok(last)=kaspa.journal.replay(anchor,wal[0..wal.len()-1]) else{assert false;return};assert last.incomplete_tail&&last.frames==7&&sha(kaspa.persist.encode(last.snapshot))==im[6]
 // Neither complete prefix nor partial final frame yields a full receipt.
 assert review_replay(a,first_tip(),req,base,wal[0..24]) is .Err(.Incomplete)
 assert review_replay(a,first_tip(),req,base,wal[0..pr[0]]) is .Err(.Incomplete)
 assert review_replay(a,first_tip(),req,base,wal[0..pr[0]+1]) is .Err(.Incomplete)
 assert review_replay(a,first_tip(),req,base,wal[0..wal.len()-1]) is .Err(.Incomplete)
 let corrupt=wal.clone();corrupt[pr[0]+10]=corrupt[pr[0]+10]^1;assert review_replay(a,first_tip(),req,base,corrupt) is .Err(.Corrupt)
}
'''
def run(a):
 for r in (H/'SOURCE-SHA256.txt').read_text().splitlines():d,n=r.split('  ');pin(P/n,d)
 with tempfile.TemporaryDirectory(prefix='tn10-ibd-batch-')as tmp:
  d=Path(tmp);names=['storage-codec','storage-value','utxo-state','utxo-persistence','storage-journal']
  for n in names:
   p=d/n;p.mkdir()
   for f in (P/n).glob('*.blood'):
    if not any(x in f.name for x in ['test','fixture','vector','oracle']):shutil.copyfile(f,p/f.name)
  p=d/'index';p.mkdir();names.append('index');shutil.copyfile(P/'archive-persistent-chain-index/index.blood',p/'index.blood');shutil.copyfile(H/'pinned-archive.blood',p/'pinned.blood')
  (p/'package.blood').write_text('Package{name:"kaspa_archive_persistent_chain_index_snapshot",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_value_codec"},Dep{name:"kaspa_utxo_persistence",caps:[.Fs]}]}\n')
  p=d/'batch';p.mkdir();names.append('batch');shutil.copyfile(H/'archive.blood',p/'archive.blood');shutil.copyfile(H/'archive-package.blood.txt',p/'package.blood');(p/'tests.blood').write_text(fixture(a.source,a.upstream,d))
  (d/'workspace.blood').write_text('Workspace{members:'+json.dumps(names)+',toolchain:"0.0.22"}\n')
  env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  def exe(*c):subprocess.run([a.blood,*c],cwd=d,env=env,check=True,timeout=360)
  exe('check');exe('lint','batch');exe('test','batch','--engine','vm','-k','pure','--timeout','120');exe('test','batch','--engine','native','--timeout','240')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--upstream',required=True,type=Path);p.add_argument('--blood',default='blood');run(p.parse_args())

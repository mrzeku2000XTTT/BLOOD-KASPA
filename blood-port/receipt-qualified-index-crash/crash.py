"""Actual native process-kill barriers on the existing private index/WAL.
The complete snapshots are compared to an independent original-data oracle;
the WAL framing, CRCs, revisions, row-diff and byte images are parsed independently.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,signal,struct,subprocess as S,time,zlib
def sha(b):return hashlib.sha256(b).hexdigest()
def crc(b):return zlib.crc32(b)&0xffffffff
def u(b,a,w):return int.from_bytes(b[a:a+w],'little')
def checked_crc(b):
 assert len(b)>=4 and crc(b[:-4])==u(b,len(b)-4,4)
 return b[:-4]
def header(image):
 x=b"KBPWAL01"+image[9:17]+struct.pack('<I',crc(image[:-4]))
 return x+struct.pack('<I',crc(x))
def rows(data,pos,n):
 r={}
 for _ in range(n):
  k=u(data,pos,2);v=u(data,pos+2,4);pos+=6
  key=data[pos:pos+k];val=data[pos+k:pos+k+v];pos+=k+v
  assert len(key)==k and len(val)==v and key not in r
  r[key]=val
 return r,pos
def image_map(image):
 x=checked_crc(image);assert x[:9]==b"KBP10DB!\x01"
 r,p=rows(x,21,u(x,17,4));assert p==len(x) and sorted(r)==list(r)
 return r
def frames(wal,base,images,idx=0):
 assert wal[:24]==header(base)
 data=wal[24:];assert len(data)%2==0 and all(160<=b<=175 for b in data)
 raw=bytes(((data[j]&15)<<4)|(data[j+1]&15) for j in range(0,len(data),2))
 p=0;current=base;result=[]
 while p<len(raw):
  pre=raw[p:p+12];assert pre[:4]==b"FRM1";checked_crc(pre)
  n=u(pre,4,4);end=p+12+n+4
  frame=raw[p:end];assert len(frame)==12+n+4;checked_crc(frame)
  body=frame[12:-4];rev=u(body,0,8);target=u(body,8,8)
  assert rev==u(current,9,8) and target==rev+1
  assert crc(current[:-4])==u(body,16,4)
  count_remove=u(body,24,2);count_add=u(body,26,2);image_bytes=u(body,28,4)
  remove,a=rows(body,32,count_remove);add,b=rows(body,a,count_add)
  next_image=body[b:];assert len(next_image)==image_bytes and u(next_image,9,8)==target
  assert crc(next_image[:-4])==u(body,20,4)
  assert sha(next_image)==images[idx+len(result)+1]
  old=image_map(current);new=image_map(next_image)
  assert remove=={k:v for k,v in old.items() if new.get(k)!=v}
  assert add=={k:v for k,v in new.items() if old.get(k)!=v}
  actual=old.copy()
  for k,v in remove.items():assert actual.pop(k)==v
  for k,v in add.items():assert k not in actual;actual[k]=v
  assert actual==new
  result.append(dict(before=rev,after=target,physical_bytes=len(frame)*2,remove=len(remove),add=len(add),
      utxo_remove=sum(k[0]==27 for k in remove),utxo_add=sum(k[0]==27 for k in add),
      image_sha=sha(next_image),raw_frame_sha=sha(frame)))
  current=next_image;p=end
 return result,current
def run(exe,base,oracle,outer):
 assert os.readlink('/proc/self/ns/net')!=outer
 # Namespace identity checked above. No interfaces configured by the harness.
 base.mkdir();cat=base/'qualified.idx';cp=base/'active.cp';wal=base/'active.wal'
 checks=[];cat_original=None
 def state():
  return cat.read_bytes(),cp.read_bytes(),wal.read_bytes()
 def rec(case,d=None):
  a,b,c=state()
  assert a==cat_original
  out=dict(case=case,cat_sha=sha(a),cp_sha=sha(b),wal_sha=sha(c),wal_bytes=len(c))
  if d:out.update(d)
  checks.append(out);print(case,out,flush=True)
 def kill(mode,arm):
  ready=base/'fault.ready';release=base/'fault.release';armed=base/'fault.arm'
  assert not ready.exists() and not release.exists()
  armed.write_bytes(arm)
  t=time.monotonic()
  p=S.Popen([str(exe),mode],cwd=base,stdout=S.PIPE,stderr=S.PIPE)
  try:
   while not ready.exists():
    if p.poll() is not None:raise RuntimeError((mode,p.returncode,p.communicate()))
    if time.monotonic()-t>240:raise TimeoutError(mode)
    time.sleep(.02)
   assert ready.read_bytes()==arm
   # Marker exists only after actual stable journal operation in child;
   # kill its real PID without any further instruction to it.
   p.kill();out,err=p.communicate(timeout=10)
   assert p.returncode==-signal.SIGKILL and not out and not err,(mode,p.returncode,out,err)
  finally:
   if p.poll() is None:p.kill();p.communicate(timeout=10)
  # Remove only our test-harness barrier markers, never journal/index files.
  armed.unlink();ready.unlink()
  return dict(signal=p.returncode,pid=p.pid,barrier=arm.decode(),elapsed=round(time.monotonic()-t,3))
 def call(mode,expected,cwd=base,code=0):
  p=S.run([str(exe),mode],cwd=cwd,capture_output=True,timeout=240)
  assert p.returncode==code and p.stdout==expected and not p.stderr,(mode,p.returncode,p.stdout,p.stderr)
  return p.returncode
 # 1. real partial append. Verify exact old CP and a 1024-byte WAL
 # containing two stable physical sector writes after old 24-byte anchor.
 t=kill('start',b'partial')
 cat_original,cp0,partial=state()
 assert len(cat_original)==oracle['catalogue_bytes'] and sha(cat_original[:-32])==oracle['catalogue_digest']
 assert sha(cp0)==oracle['images'][0] and partial[:24]==header(cp0)
 assert len(partial)==1024 and all(160<=x<=175 for x in partial[24:])
 rec('actual SIGKILL after 2 stable append sectors; prior root only',t)
 # A copied lab directory receives a single different nibble in the
 # already-written payload, not original user data; explicit refusal.
 bad=base.parent/'foreign-tail';bad.mkdir()
 for n in ('qualified.idx','active.cp','active.wal'):shutil.copyfile(base/n,bad/n)
 hostile=bytearray(partial);hostile[-1]^=1;(bad/'active.wal').write_bytes(hostile)
 before={p.name:p.read_bytes() for p in bad.iterdir()}
 call('resume',b'',bad,6)
 assert before=={p.name:p.read_bytes() for p in bad.iterdir()}
 rec('foreign partial payload copied negative refuses; exact original files untouched')
 # 2. Fresh process must diagnose incomplete, refuse implicit append,
 # explicitly reconcile same sealed plan, discard, commit and retry.
 call('resume',b'RESUMED_220_TO_222_EXACT\n')
 a,b,first=state();assert a==cat_original and b==cp0 and first[:len(partial)]==partial
 f1,im1=frames(first,cp0,oracle['images'])
 assert len(f1)==1 and f1[0]['utxo_remove']==oracle['remove'] and f1[0]['utxo_add']==oracle['add']
 rec('fresh partial-tail reconciliation, explicit discard, exact retry row 222',dict(frames=f1))
 # 3. real sibling frame stable before commit acknowledges. Equal UTXO
 # commitment cannot authorize the previous row/path at next revision.
 t=kill('sibling',b'complete')
 a,b,two=state();assert a==cat_original and b==cp0 and two.startswith(first)
 ff,im2=frames(two,cp0,oracle['images'])
 assert len(ff)==2 and ff[1]['utxo_remove']==0 and ff[1]['utxo_add']==0
 assert sha(im2)==oracle['images'][2] and image_map(im1)!=image_map(im2)
 rec('actual SIGKILL after complete stable sibling frame; exact row221 redo',dict(frames=ff,**t))
 # 4. actual fresh process reopens sibling, retries without writes,
 # refuses stale same-root row222, then kills between stable cp and WAL.
 t=kill('roll',b'rollover')
 a,b,c=state();assert a==cat_original and b==im2 and c==two
 rec('actual SIGKILL between stable checkpoint and WAL header rollover',t)
 # 5. fresh process validates obsolete WAL against exact after-image,
 # retries and safely rotates. Verify exact original after-image bytes.
 call('finish',b'FINISHED_221_ROLLOVER_EXACT\n')
 a,b,c=state();assert a==cat_original and b==im2 and c==header(im2)
 rec('fresh process idempotent retry and clean WAL rotation')
 saved=state();call('verify',b'FRESH_221_CHECKPOINT_EXACT\n');assert state()==saved
 rec('independent final fresh process verifies exact row221 image and no writes')
 return dict(scope='historical sealed row220->222->221 only; one private writer; no current sync/authority, no power-loss/torn-device claim',native_processes=7,actual_Sigkill=3,independent_image_checks=3,checks=checks,isolated_network_namespace=True,
     immutable_catalogue_unchanged=True,source_original_root=oracle['original_next_root'],source_original_sequence=oracle['original_next_sequence'],
     original_equal_root_path_switch=oracle['path_digests'][1:3],final_original_checkpoint_sha=oracle['images'][2],final_wal_sha=sha(header(im2)),final_file_count=3)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--oracle',type=Path,required=True);p.add_argument('--outer',required=True);a=p.parse_args()
 r=run(a.exe.resolve(),a.out.resolve(),json.loads(a.oracle.read_text()),a.outer);(a.out.parent/'crash-receipt.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')

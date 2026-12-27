"""Fresh independent native query processes. Assert exact original typed
body, selected paths and every UTXO value, plus byte-identical disk state."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess as S
from oracle import build
def sha(b):return hashlib.sha256(b).hexdigest()
def run(query,writer,base,oracle,outer):
 assert os.readlink('/proc/self/ns/net')!=outer
 base.mkdir();files=['qualified.idx','active.cp','active.wal'];checks=[];calls=0
 def saved(p=base):return {n:(p/n).read_bytes() for n in files if (p/n).is_file()}
 def invoke(exe,args,cwd=base,err=None,readonly=True):
  nonlocal calls
  prev=saved(cwd);p=S.run([str(exe),*args],cwd=cwd,capture_output=True,timeout=120);calls+=1
  if readonly:assert prev==saved(cwd),args
  if err is not None:
   assert p.returncode==2 and not p.stdout and p.stderr.decode().strip()==err,(args,p.returncode,p.stdout,p.stderr)
   checks.append(dict(case='refused '+str(args),reason=err,files_unchanged=True))
   return
  assert p.returncode==0 and not p.stderr,(args,p.returncode,p.stdout[:300],p.stderr)
  return p.stdout
 def call(args,gen=None,err=None,cwd=base):
  raw=invoke(query,args,cwd=cwd,err=err)
  if raw is not None:
   result=json.loads(raw)
   if gen is not None:assert result['view']==gen['view'],(args,result['view'],gen['view'])
   checks.append(dict(case='read '+str(args),response_sha=sha(raw),files_unchanged=True))
   return result
 def write(mode):
  out=invoke(writer,[mode],readonly=False);assert out==b'OK_PRIVATE_WRITER\n'
  checks.append(dict(case='separate fixture writer '+mode,files={n:sha(b) for n,b in saved().items()}))
 def entries(a):return sorted(a,key=lambda t:(t['id'],t['index']))
 stages=oracle['generations'];blocks=oracle['blocks']
 for j,mode in enumerate(('init','advance','sibling')):
  write(mode);g=stages[j];current=g['view']['readIdentity']
  if j:
   stale=stages[j-1]['view']['readIdentity']
   call(['GetChainState',stale],err='stale read identity')
   call(['GetBlock',stale,blocks['222']['hash']],err='stale read identity')
  assert call(['status'],g)==dict(kind='status',view=g['view'])
  chain=call(['GetChainState',current],g)
  assert chain['kind']=='GetChainState' and chain['selectedRows']==g['selectedRows'] and chain['selectedHashes']==g['selectedHashes']
  assert entries(chain['entries'])==entries(g['entries'])
  for row in (220,221,222):
   b=blocks[str(row)];x=call(['GetBlock',current,b['hash']],g)
   on=row in g['selectedRows'];height=g['selectedRows'].index(row) if on else None
   assert x==dict(kind='GetBlock',view=g['view'],block=b|dict(onSelectedChain=on,selectedHeight=height)),(j,row)
  assert call(['status'],g)==dict(kind='status',view=g['view'])
 assert stages[1]['view']['root']==stages[2]['view']['root'] and stages[1]['view']['sequence']==stages[2]['view']['sequence'] and stages[1]['view']['readIdentity']!=stages[2]['view']['readIdentity']
 current=stages[2]['view']['readIdentity']
 call(['GetBlock',current,oracle['genesis']],err='block refused')
 call(['GetBlock',current,'00'*32],err='block refused')
 call(['GetBlock','x'*64,blocks['221']['hash']],err='identity')
 call(['current'],err='unsupported')
 call(['advance'],err='unsupported')
 # Negative copied files (not user state): catalogue checksum corruption
 # and a valid physical incomplete append suffix. No disk repair permitted.
 for name,target in (('bad-index','qualified.idx'),('incomplete-tail','active.wal')):
  d=base.parent/name;d.mkdir()
  for n in files:shutil.copyfile(base/n,d/n)
  if target=='qualified.idx':
   raw=bytearray((d/target).read_bytes());raw[-1]^=1
  else:
   # A canonical physical frame prefix from actual existing record.
   # The journal treats the short final suffix as incomplete.
   raw=bytearray((d/target).read_bytes());raw.extend(raw[24:36])
  (d/target).write_bytes(raw)
  call(['GetChainState',current],err='read refused',cwd=d)
  call(['status'],err='read refused',cwd=d)
 return dict(scope='qualified Custom450 archive selected rows 220/222/221 only, local read interface; no current RPC/network or spendability',actual_native_processes=calls,read_only_native_calls=calls-3,
   verified_block_responses=9,verified_transaction_projections=18,verified_complete_state_rows=sum(len(g['entries']) for g in stages),
   tested_equal_root_sibling=True,read_identities=[g['view'] for g in stages],checks=checks,network_isolated=True,query_disk_mutations=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--query',type=Path,required=True);p.add_argument('--writer',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--blood-port',type=Path,required=True);p.add_argument('--rust',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--outer',required=True);a=p.parse_args()
 r=run(a.query.resolve(),a.writer.resolve(),a.out.resolve(),build(a.blood_port.resolve(),a.rust.resolve(),a.prior.resolve()),a.outer)
 (a.out.parent/'read-receipt.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('PASS exact historical cold reads',r['actual_native_processes'],'native processes,',r['verified_complete_state_rows'],'UTXO records')

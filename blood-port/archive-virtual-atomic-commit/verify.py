#!/usr/bin/env python3
"""Actual native single-pointer generation from only the original recorded
candidate + local source files. No old joint/meta/body/accepted store input.
Real stable-write SIGKILLs; exact independent complete physical bytes."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,selectors,signal,time,sys,shutil,runpy
from oracle import build,sha
H=Path(__file__).resolve().parent;P=H.parent
ZERO='00'*32
def raw_tree(dir):
 return {str(x.relative_to(dir)):x.read_bytes()for x in dir.rglob('*')if x.is_file()and not x.is_symlink()}
def tree(dir):
 return {str(x.relative_to(dir)):(('link',str(x.readlink()))if x.is_symlink()else('file',sha(x.read_bytes())))for x in dir.rglob('*')if x.is_file()or x.is_symlink()}
def prefix_tree(prefix):
 return {x.name.removeprefix(prefix.name+'-'):sha(x.read_bytes())for x in prefix.parent.glob(prefix.name+'-*')if x.is_file()and not x.is_symlink()}
def main():
 a=argparse.ArgumentParser()
 for n in ('binary','legacy-reader','local','supplement','actual-candidate','run-root','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args()
 assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=o.outer_namespace and len(Path('/proc/net/route').read_text().splitlines())<=1
 assert {x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()if ':'in x}=={'lo'}
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 start=time.monotonic();D,T=build();assert D==json.loads((H/'oracle.json').read_text());r=D['reports'];pins=[x['virtualGeneration']for x in r]
 C=json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text());cpin=C['generations'][-1]['digest'];original=prefix_tree(o.actual_candidate);assert len(original)==157 and original==C['final_file_hashes']
 local=o.local.read_bytes();comp=o.supplement.read_bytes();b=json.loads((P/'archive-dynamic-body-index/oracle.json').read_text());assert sha(local)==b['source_local_sha256']and sha(comp)==b['source_complement_sha256']
 o.run_root.mkdir();cases=[]
 def newdir(label,files={}):
  p=o.run_root/('virtual-commit-lab-'+label);p.mkdir()
  for n in ('block-catalog-lab-index','body-index-lab-index','accepted-index-lab-index'):(p/n).mkdir()
  for name,raw in files.items():(p/name).write_bytes(raw)
  return p
 data=newdir('primary')
 def original_check():
  assert prefix_tree(o.actual_candidate)==original and o.local.read_bytes()==local and o.supplement.read_bytes()==comp and len(Path('/proc/net/route').read_text().splitlines())<=1
 def eq(dir,want):
  assert raw_tree(dir)==want and tree(dir)=={k:('file',sha(v))for k,v in want.items()},(dir,len(raw_tree(dir)),len(want),sorted(set(raw_tree(dir))-set(want))[:3],sorted(set(want)-set(raw_tree(dir)))[:3])
 def status(rev):
  return dict(active=ZERO if rev<0 else pins[rev],history=r[:rev+1],exactInverse=rev==2,archivalOnly=True,currentAdmission=False,currentStateWrite=False)
 def run(label,mode,rev,previous=None,target=None,dir=data,want=None,error=None,barrier=None,level=None,cp=o.actual_candidate):
  p=o.run_root/('case-'+label);p.mkdir()
  previous=previous if previous is not None else ZERO if rev==0 else pins[rev-1]
  target=target if target is not None else pins[rev]
  if mode=='status'and error is None:previous=target
  cmd=[str(o.binary),mode,str(dir),str(cp),str(o.local),str(o.supplement),cpin,previous,str(rev),target,'--archive-virtual-atomic-only']
  old=tree(dir);source=prefix_tree(cp);env={'PATH':'/usr/bin:/bin','HOME':str(p),'TMPDIR':str(p),'LANG':'C'};t=time.monotonic()
  if barrier:
   ch=subprocess.Popen(cmd,cwd=p,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);out=b''
   try:
    with selectors.DefaultSelector()as sel:
     sel.register(ch.stdout,selectors.EVENT_READ);deadline=time.monotonic()+900
     while b'\n'not in out:
      assert time.monotonic()<deadline and ch.poll()is None,(label,ch.returncode)
      if sel.select(.25):out+=os.read(ch.stdout.fileno(),65536);assert len(out)<100000
    expected=status(rev)if mode=='commit-stop'else dict(old=previous,target=target,revision=rev,level=level)
    assert out.startswith(barrier) and json.loads(out[len(barrier):])==expected and ch.poll()is None,(label,out[:4000])
    eq(dir,want);os.kill(ch.pid,signal.SIGKILL);ch.wait(15);assert ch.returncode==-signal.SIGKILL;rc=ch.returncode
   finally:
    if ch.poll()is None:ch.kill();ch.wait()
    err=ch.stderr.read();ch.stdin.close()
   assert err==b'',err
  else:
   z=subprocess.run(cmd,cwd=p,env=env,input=b'',capture_output=True,timeout=900);rc=z.returncode
   if error:
    assert z.returncode==2 and z.stdout==b'' and z.stderr.strip()==error.encode(),(label,z.returncode,z.stdout[:1500],z.stderr)
    assert tree(dir)==old
   else:
    assert z.returncode==0 and z.stderr==b'' and json.loads(z.stdout)==status(-1 if target==ZERO else rev),(label,z.returncode,z.stdout[:4000],z.stderr)
   if want is not None:eq(dir,want)
  assert prefix_tree(cp)==source;original_check();now=tree(dir)
  cases.append(dict(case=label,mode=mode,revision=rev,expected_failure=error,actual_sigkill=bool(barrier),returncode=rc,source_unchanged=True,files=len(now),files_unchanged=old==now,seconds=round(time.monotonic()-t,3)))
  print('PASS',label,rc,len(now),cases[-1]['seconds'],flush=True)
 # Fresh process sees no current marker; a crash before writing anything
 # and another after the first actual immutable UTXO shard are both safe.
 run('initial-empty','status',0,target=ZERO,want={})
 run('kill-before-any-write','before-stop',0,want={},barrier=b'VIRTUAL STAGE BARRIER ',level=0)
 first={D['first_shards'][0]:T[0][D['first_shards'][0]]}
 run('kill-after-first-shard','one-stop',0,want=first,barrier=b'VIRTUAL STAGE BARRIER ',level=1)
 run('orphan-shard-no-active-visibility','status',0,target=ZERO,want=first)
 run('uncommitted-initial-pin-refused','status',0,previous=pins[0],target=pins[0],error='Reopen',want=first)
 run('resume-commit-low-all-components','commit',0,want=T[0])
 # Exact staged high artifact set including new immutable virtual manifest;
 # old joint pointer remains the only active visible generation.
 highstaged=dict(T[1],**{'joint-active.manifest':T[0]['joint-active.manifest']})
 run('stale-previous-before-writes','commit',1,previous=ZERO,error='Commit',want=T[0])
 run('kill-after-all-high-immutable-writes','all-stop',1,want=highstaged,barrier=b'VIRTUAL STAGE BARRIER ',level=2)
 run('cold-old-still-active-after-full-stage','status',0,target=pins[0],want=highstaged)
 run('staged-high-not-active','status',1,previous=pins[1],target=pins[1],error='Reopen',want=highstaged)
 # Corrupt already staged high accepted index in a private copy. Old view
 # remains valid, and publication refuses before replacing the old pointer.
 bad=newdir('corrupt-unpublished-high',highstaged);p=bad/('accepted-index-lab-index/accepted-selected-object-'+r[1]['selectedObject']);z=p.read_bytes();p.write_bytes(z[:-1]+bytes([z[-1]^1]))
 run('corrupt-future-object-no-old-view-change','status',0,target=pins[0],dir=bad)
 run('corrupt-future-commit-refused','commit',1,dir=bad,error='Commit')
 run('resume-high-all-components-one-pointer','commit',1,want=T[1])
 run('stale-previous-after-high','commit',2,previous=pins[0],error='Commit',want=T[1])
 # Actual inverse publication followed by supervised process death.
 run('kill-after-inverse-sole-pointer','commit-stop',2,want=T[2],barrier=b'VIRTUAL COMMIT DURABLE BARRIER ')
 run('cold-inverse-all-three-checkpoints','status',2,target=pins[2],want=T[2])
 run('exact-inverse-idempotent-retry','commit',2,want=T[2])
 # Marker/immutable-generation ancestor/source failures cannot expose any
 # partial active state. New private copies only.
 bad=newdir('missing-active-virtual-manifest',{k:v for k,v in T[2].items()if k!='joint-virtual-manifest-'+pins[2]})
 run('missing-virtual-manifest-refused','status',2,previous=pins[2],target=pins[2],dir=bad,error='Reopen')
 g='body-index-lab-index/body-ref-object-'+r[2]['bodyRefObject'];bad=newdir('missing-body-reference',{k:v for k,v in T[2].items()if k!=g})
 run('missing-actual-body-reference-refused','status',2,previous=pins[2],target=pins[2],dir=bad,error='Reopen')
 # High-only acceptance selected object remains required by committed
 # lineage even when inverse currently active.
 g='accepted-index-lab-index/accepted-selected-object-'+r[1]['selectedObject'];bad=newdir('corrupt-prior-accepted',T[2]);p=bad/g;z=p.read_bytes();p.write_bytes(z[:-1]+bytes([z[-1]^1]))
 run('corrupt-committed-prior-accepted-refused','status',2,previous=pins[2],target=pins[2],dir=bad,error='Reopen')
 # Self-consistent but wrong root under new marker cannot be re-authorized.
 bad=newdir('forged-pointer',T[2]);p=bad/'joint-active.manifest';z=bytearray(p.read_bytes());z[24+6*32]^=1;z[-32:]=hashlib.sha256(z[:-32]).digest();p.write_bytes(z);forged=sha(z)
 run('self-consistent-forged-marker-refused','status',2,previous=forged,target=forged,dir=bad,error='Reopen')
 # Existing original joint pointer and state-only marker formats cannot
 # become the virtual pointer at the same path.
 bad=newdir('legacy-joint-marker',dict(T[0],**{'joint-active.manifest':T[0]['joint-joint-manifest-'+r[0]['jointGeneration']]}))
 run('valid-legacy-joint-pointer-refused','commit',0,dir=bad,error='Commit')
 bad=newdir('legacy-state-marker',dict(T[0],**{'joint-active.manifest':T[0]['joint-manifest-'+r[0]['stateGeneration']]}))
 run('valid-legacy-state-pointer-refused','commit',0,dir=bad,error='Commit')
 # Actual previous independently compiled native cold acceptance reader
 # cannot interpret new marker at the old joint address.
 old_run=o.run_root/'case-legacy-native-reader';old_run.mkdir()
 A=json.loads((P/'archive-dynamic-accepted-index/oracle.json').read_text())['reports'][2]
 raw=b'KBDACQR1'+b''.join(bytes.fromhex(z)for z in [cpin,r[2]['jointGeneration'],r[2]['jointGeneration'],r[2]['stateGeneration'],r[2]['checkpointPin'],r[2]['catalogPin'],r[2]['bodyIndexPin'],r[2]['acceptedIndexPin']])+bytes([0,2,1,0,1])
 tape=old_run/'query.bin';tape.write_bytes(raw)
 old=tree(data);env={'PATH':'/usr/bin:/bin','HOME':str(old_run),'TMPDIR':str(old_run),'LANG':'C'};t=time.monotonic()
 cmd=[str(o.legacy_reader),'query',str(o.actual_candidate),str(data/'joint'),str(data/'block-catalog-lab-index'),str(data/'body-index-lab-index'),str(data/'accepted-index-lab-index'),str(o.local),str(o.supplement),str(tape),'--archive-accepted-index-only']
 z=subprocess.run(cmd,cwd=old_run,env=env,capture_output=True,timeout=600,input=b'');assert z.returncode==2 and z.stdout==b'' and z.stderr.strip()==b'JointProof',(z.returncode,z.stdout,z.stderr)
 assert tree(data)==old;original_check();cases.append(dict(case='actual-legacy-native-reader-refused-same-path',mode='legacy-query',revision=2,expected_failure='JointProof',actual_sigkill=False,returncode=z.returncode,source_unchanged=True,files=len(old),files_unchanged=True,seconds=round(time.monotonic()-t,3)));print('PASS legacy native reader refused same path',flush=True)
 # No missing source body can be healed by combined on-disk references.
 bad_source=o.run_root/'candidate-bad';bad_source.mkdir();obj=next(k for k in C['edges']if k['incoming'] and k['field']==2)['object']
 for x in o.actual_candidate.parent.glob(o.actual_candidate.name+'-*'):
  if x.name.endswith('candidate-object-'+obj):continue
  shutil.copyfile(x,bad_source/('record-'+x.name.removeprefix(o.actual_candidate.name+'-')))
 run('missing-recorded-source-object-refuses-recovery','status',2,previous=pins[2],target=pins[2],cp=bad_source/'record',error='Proof',want=T[2])
 eq(data,T[2]);original_check()
 out=dict(scope='Actual native bounded archive virtual state transaction, only original recorded/source proof input, one incompatible same-path active pointer',native_binary_sha256=sha(o.binary.read_bytes()),legacy_native_reader_sha256=sha(o.legacy_reader.read_bytes()),case_count=len(cases),cases=cases,actual_sigkills=sum(x['actual_sigkill']for x in cases),negative_cases=sum(x['expected_failure']is not None for x in cases),file_counts=D['file_counts'],final_file_hashes={k:sha(v)for k,v in sorted(raw_tree(data).items())},source_candidate_files=157,original_source_bytes_unchanged=True,no_previous_joint_metadata_body_accepted_store_input=True,sole_existing_joint_active_path=True,utxo_counts=[203,422,203],selected_counts=[69,109,69],accepted_counts=[68,215,68],original_exact_inverse=True,isolated_network_namespace=True,currentAdmission=False,currentStateWrite=False,elapsed_seconds=round(time.monotonic()-start,3))
 o.receipt.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS all',len(cases),'actual native virtual atomic commit cases',flush=True)
if __name__=='__main__':main()

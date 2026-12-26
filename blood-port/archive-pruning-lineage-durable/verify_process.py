"""Actual native independent process cold restart, kill/recovery and
corruption tests. No network, no consensus/joint state paths."""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,signal,subprocess,sys,time
H=Path(__file__).resolve().parent;sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--binary',type=Path,required=True);a.add_argument('--inputs',type=Path,required=True);a.add_argument('--run-root',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 d=json.load(open(H/'FIXTURES.json'));p=d['source_pins'];o.run_root.mkdir(exist_ok=True)
 expected={x:(o.inputs/('expected-'+x+'.bin')).read_bytes()for x in ('base','next','base-marker','next-marker')}
 assert [sha(expected[x])for x in ('base','next','base-marker','next-marker')]==[d['base_generation'],d['next_generation'],d['base_marker'],d['next_marker']]
 records=[];pids=set();kills=[]
 def files(prefix):
  return {suffix:sha(Path(str(prefix)+'-'+suffix+'.bin').read_bytes())for suffix in ('base','next','head')if Path(str(prefix)+'-'+suffix+'.bin').is_file() and not Path(str(prefix)+'-'+suffix+'.bin').is_symlink()}
 def exact(prefix,nextg,step=True):
  assert Path(str(prefix)+'-base.bin').read_bytes()==expected['base']
  assert Path(str(prefix)+'-head.bin').read_bytes()==expected['next-marker'if nextg else 'base-marker']
  target=Path(str(prefix)+'-next.bin')
  if step:assert target.read_bytes()==expected['next']
  else:assert not target.exists()
 def out(rev,active=True,selected=None):
  nextg=rev==1
  return f'LINEAGE VERIFIED revision={rev} point={602 if nextg else 402} head={p["head602"if nextg else "head402"]} generation={d["next_generation"if nextg else "base_generation"]} marker={d["next_marker"if (nextg if selected is None else selected)else "base_marker"]} active={str(active).lower()} reauthenticated=true current=false'
 def run(label,cmd,prefix,exp='base',want=None,refuse=None,inputs=None,nochange=False):
  old=files(prefix)
  r=subprocess.Popen([str(o.binary),cmd,str(prefix),str(inputs or o.inputs),exp],cwd=o.run_root,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  stdout,stderr=r.communicate(timeout=180);pids.add(r.pid);line=stdout.decode().strip()
  if refuse:
   assert r.returncode==4 and not stderr and line==f'LINEAGE REFUSED {refuse} current=false',(label,r.returncode,line,stderr)
  else:
   assert r.returncode==0 and not stderr and line==want,(label,r.returncode,line,stderr,want)
  after=files(prefix)
  if nochange:assert old==after,(label,old,after)
  records.append(dict(case=label,command=cmd,expected_selection=exp,pid=r.pid,rc=r.returncode,output=line,files_before=old,files_after=after,negative=bool(refuse),unchanged=nochange))
  print('native cold lineage',label,r.returncode,line,flush=True)
 def hold(label,cmd,prefix,expected_line,marker_expect):
  r=subprocess.Popen([str(o.binary),cmd,str(prefix),str(o.inputs),'base'],cwd=o.run_root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  pids.add(r.pid);raw=b'';sel=selectors.DefaultSelector();sel.register(r.stdout,selectors.EVENT_READ)
  try:
   end=time.monotonic()+180
   while time.monotonic()<end and expected_line.encode() not in raw:
    if r.poll()is not None:raise AssertionError((label,r.returncode,raw,r.stderr.read()))
    if sel.select(.2):raw+=os.read(r.stdout.fileno(),4096);assert len(raw)<8192
   assert expected_line.encode()in raw and r.poll()is None,(label,raw)
   exact(prefix,marker_expect);before=files(prefix)
   os.kill(r.pid,signal.SIGKILL);tail,err=r.communicate(timeout=30);assert r.returncode==-signal.SIGKILL and not err,(label,r.returncode,raw,err)
   assert files(prefix)==before;exact(prefix,marker_expect)
   rec=dict(case=label,command=cmd,pid=r.pid,rc=r.returncode,output=(raw+tail).decode().strip(),files_after=before,actual_sigkill=True,marker_selected='next'if marker_expect else 'base')
   records.append(rec);kills.append(rec);print('actual SIGKILL',label,'after stable marker',rec['marker_selected'],flush=True)
  finally:
   sel.close()
   if r.poll()is None:r.kill();r.wait(timeout=30)
 def prefix(tag):
  f=o.run_root/tag;f.mkdir();return f/'lineage'
 def copy(src,tag):
  dst=prefix(tag)
  for n in ('base','next','head'):
   f=Path(str(src)+'-'+n+'.bin')
   if f.exists():shutil.copyfile(f,Path(str(dst)+'-'+n+'.bin'))
  return dst
 def change(prefix,n,edit):
  f=Path(str(prefix)+'-'+n+'.bin');b=bytearray(f.read_bytes());f.write_bytes(edit(b))
 # Primary interruption before selection. Independent cold process sees old
 # marker, orphan is not active or historical, and exact recovery requires
 # complete lineage reauthentication.
 main=prefix('primary')
 run('initial_base_publish','init',main,want=out(0));exact(main,False,False)
 run('fresh_base_reauthenticate','inspect',main,want=out(0),nochange=True)
 run('missing_successor_recovery','recover',main,refuse='Missing',nochange=True)
 run('missing_successor_history','history-next',main,refuse='Historical',nochange=True)
 hold('killed_after_step_before_selection','hold-stage',main,'LINEAGE STAGED DURABLE',False)
 orphan=copy(main,'orphan-tamper')
 run('cold_orphan_keeps_base','inspect',main,want=out(0),nochange=True)
 run('cold_orphan_not_next','inspect',main,'next',refuse='Stale',nochange=True)
 run('cold_orphan_not_history','history-next',main,refuse='Historical',nochange=True)
 change(orphan,'next',lambda x:bytes(x[:-1])+bytes([x[-1]^1]))
 run('orphan_divergent_recovery_refused','recover',orphan,refuse='Corrupt',nochange=True)
 run('orphan_divergent_stage_refused','stage',orphan,refuse='Existing',nochange=True)
 run('cold_recover_exact_staged_successor','recover',main,want=out(1));exact(main,True)
 run('cold_advanced_reauthenticate','inspect',main,'next',want=out(1),nochange=True)
 run('cold_prior_history_readonly','history-base',main,'next',want=out(0,False,True),nochange=True)
 run('cold_current_history_readonly','history-next',main,'next',want=out(1,False),nochange=True)
 run('stale_advance_after_commit','advance',main,refuse='Stale',nochange=True)
 run('stale_recover_after_commit','recover',main,refuse='Stale',nochange=True)
 run('stale_initialization_after_commit','init',main,refuse='Stale',nochange=True)
 run('unknown_marker_pin_refused','inspect',main,'unknown',refuse='Pin',nochange=True)
 run('stale_expected_old_pin_refused','inspect',main,refuse='Stale',nochange=True)
 # Corrupt copies; do not alter the proved primary lineage.
 for n in ('base','next'):
  q=copy(main,f'{n}-tamper')
  change(q,n,lambda x:bytes(x[:-1])+bytes([x[-1]^1]))
  run(f'{n}_immutable_tamper','inspect',q,'next',refuse='Corrupt',nochange=True)
  q=copy(main,f'{n}-missing');Path(str(q)+'-'+n+'.bin').unlink()
  run(f'{n}_immutable_missing','inspect',q,'next',refuse='Missing',nochange=True)
 q=copy(main,'marker-tamper')
 change(q,'head',lambda x:bytes(x[:-1])+bytes([x[-1]^1]))
 run('marker_checksum_tamper','inspect',q,'next',refuse='Corrupt',nochange=True)
 q=copy(main,'marker-rechecksum')
 def rechecksum(x):
  x[95]^=1;x[112:]=bytes.fromhex(sha(x[:112]));return bytes(x)
 change(q,'head',rechecksum)
 run('marker_rechecksummed_forgery','inspect',q,'next',refuse='Corrupt',nochange=True)
 q=copy(main,'marker-rollback');Path(str(q)+'-head.bin').write_bytes(expected['base-marker'])
 run('exact_old_marker_rollback_refused_with_external_next_pin','inspect',q,'next',refuse='Stale',nochange=True)
 q=copy(main,'marker-missing');Path(str(q)+'-head.bin').unlink()
 run('lost_marker_does_not_guess_or_revert','init',q,refuse='Existing',nochange=True)
 q=copy(main,'successor-truncated');change(q,'next',lambda x:bytes(x[:len(x)//2]))
 run('short_generation_refused','inspect',q,'next',refuse='Corrupt',nochange=True)
 q=copy(main,'marker-symlink');f=Path(str(q)+'-head.bin');f.unlink();f.symlink_to(Path(str(main)+'-head.bin'))
 run('marker_nofollow_refused','inspect',q,'next',refuse='Missing',nochange=True)
 assert f.is_symlink() and f.resolve()==Path(str(main)+'-head.bin').resolve()
 q=o.run_root/'input-tamper';shutil.copytree(o.inputs,q)
 f=q/'candidate.bin';b=bytearray(f.read_bytes());b[-1]^=1;f.write_bytes(b)
 run('cold_reauthentication_source_tamper','inspect',main,'next',refuse='Pin',inputs=q,nochange=True)
 (q/'defender.bin').unlink()
 run('cold_reauthentication_source_missing','inspect',main,'next',refuse='Missing',inputs=q,nochange=True)
 # Actual process killed after selection marker was already durably published.
 q=prefix('commit-kill');run('base_for_commit_kill','init',q,want=out(0));exact(q,False,False)
 hold('killed_after_next_selection','hold-commit',q,'LINEAGE COMMITTED DURABLE',True)
 run('cold_after_selected_commit_kill','inspect',q,'next',want=out(1),nochange=True)
 exact(main,True);exact(q,True)
 assert len(kills)==2 and len(pids)==len(records)
 v=dict(scope='Actual independent native process cold reauthentication of archive-only lineage receipt and exact selection; two real SIGKILL interruptions, no current state authority or writer',binary_sha256=sha(o.binary.read_bytes()),fixture_sha256=sha((H/'FIXTURES.json').read_bytes()),processes=len(records),distinct_pids=len(pids),positive=sum(int(x['rc']==0)for x in records),negative=sum(int(x['rc']==4)for x in records),actual_sigkills=len(kills),records=records,
 old_generation=d['base_generation'],new_generation=d['next_generation'],old_marker=d['base_marker'],new_marker=d['next_marker'],no_serialized_trust_flags=True,external_expected_marker_required=True,single_writer_only=True,persistent_consensus_write=False,current_activation=False,network=False)
 o.receipt.write_text(json.dumps(v,indent=2)+'\n')
if __name__=='__main__':main()

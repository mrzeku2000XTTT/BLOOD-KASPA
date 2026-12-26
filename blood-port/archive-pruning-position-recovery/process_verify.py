#!/usr/bin/env python3
"""Actual isolated cold native process and pre-/post-publication kill controls."""
from pathlib import Path
import argparse,hashlib,json,os,signal,subprocess,selectors,time,struct
H=Path(__file__).resolve().parent;sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--binary',type=Path,required=True);p.add_argument('--inputs',type=Path,required=True);p.add_argument('--root',type=Path,required=True);x=p.parse_args();root=x.root.resolve();root.mkdir();prefix=root/'recovery';data=json.loads((H/'ORACLE.json').read_text())['archive'];marks=data['markers'];records=[];pids=set()
 def inventory():
  return {f.name:sha(f.read_bytes())for f in sorted(root.glob('recovery-*'))if f.is_file()}
 def verify(rev,staged=None):
  files=inventory();expected={f'recovery-source-{data["binding"]}':data['binding']}
  n=rev if staged is None else staged
  for m in marks[:n+1]:
   expected['recovery-manifest-'+m['marker']]=m['marker'];expected['recovery-position-'+m['image']]=m['image']
  pointer=b'KBPPRP01'+bytes.fromhex(marks[rev]['marker']);pointer+=hashlib.sha256(pointer).digest();expected['recovery-active']=sha(pointer)
  assert files==expected,(rev,staged,len(files),len(expected),files.keys()^expected.keys())
  return files
 def line(rev):
  m=marks[rev];wait='position'if m['point']!=m['position']else 'none'
  return f'RECOVERY VERIFIED revision={rev} point={m["point"]} position={m["position"]} generation={m["marker"]} wait={wait} current=false prune=false'
 def run(label,cmd,rev,result=None,refusal=None,unchanged=False,staged=None):
  before=inventory();r=subprocess.Popen([str(x.binary.resolve()),cmd,str(prefix),str(x.inputs.resolve()),marks[rev]['marker']],cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);pids.add(r.pid);o,e=r.communicate(timeout=180);out=o.decode().strip()
  assert not e,(label,e)
  if refusal:assert r.returncode==4 and out==f'RECOVERY REFUSED {refusal} current=false prune=false',(label,r.returncode,out)
  else:assert r.returncode==0 and out==line(result),(label,r.returncode,out,line(result))
  after=inventory()
  if unchanged:assert before==after
  if result is not None:verify(result,staged)
  records.append(dict(case=label,command=cmd,expected_revision=rev,rc=r.returncode,output=out,unchanged=unchanged,files=len(after)));print(label,r.returncode,out,flush=True)
 def hold(label,cmd,rev,result,staged=None):
  r=subprocess.Popen([str(x.binary.resolve()),cmd,str(prefix),str(x.inputs.resolve()),marks[rev]['marker']],cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);pids.add(r.pid);sel=selectors.DefaultSelector();sel.register(r.stdout,selectors.EVENT_READ);raw=b''
  expected=b'RECOVERY STAGED DURABLE'if cmd=='hold-stage'else b'RECOVERY COMMITTED DURABLE'
  try:
   end=time.monotonic()+180
   while time.monotonic()<end and expected not in raw:
    assert r.poll()is None,(label,r.returncode,raw,r.stderr.read())
    if sel.select(.2):raw+=os.read(r.stdout.fileno(),4096)
   assert expected in raw and r.poll()is None and line(result).encode() in raw,(label,raw)
   before=verify(result,staged);os.kill(r.pid,signal.SIGKILL);tail,e=r.communicate(timeout=30);assert r.returncode==-signal.SIGKILL and not e and verify(result,staged)==before
   records.append(dict(case=label,command=cmd,expected_revision=rev,rc=r.returncode,output=(raw+tail).decode().strip(),actual_sigkill=True,selected_revision=result,files=len(before)));print('SIGKILL',label,result,len(before),flush=True)
  finally:
   sel.close()
   if r.poll()is None:r.kill();r.wait(timeout=30)
 run('cold_initial_root_bound_import','init',0,0)
 hold('kill_staged_point_metadata','hold-stage',0,0,1)
 run('cold_old_before_metadata_publish','inspect',0,0,unchanged=True,staged=1)
 run('orphan_point_not_active','inspect',1,refusal='Stale',unchanged=True)
 run('cold_recover_exact_point_metadata','advance',0,1)
 hold('kill_staged_first_selected_diff','hold-stage',1,1,2)
 run('cold_point_ahead_of_position','inspect',1,1,unchanged=True,staged=2)
 run('orphan_position_not_selected','inspect',2,refusal='Stale',unchanged=True)
 run('cold_recover_exact_selected_diff','advance',1,2)
 hold('kill_after_next_position_published','hold-commit',2,3)
 run('cold_next_position_reauthenticated','inspect',3,3,unchanged=True)
 run('stale_old_plan_expected_revision','advance',2,refusal='Stale',unchanged=True)
 r=dict(scope='Actual separate native processes and 3 controlled SIGKILL at stable archival recovery evidence boundaries; not real consensus DB/power-loss/concurrency/global current authority',binary_sha256=sha(x.binary.read_bytes()),cases=records,total=len(records),distinct_processes=len(pids),positive=sum(q['rc']==0 for q in records),refused=sum(q['rc']==4 for q in records),actual_sigkill=sum(q.get('actual_sigkill',False)for q in records),final_revision=3,final_position=marks[3]['position'],final_point=marks[3]['point'],final_files=verify(3),current_allowed=False,physical_prune_allowed=False)
 assert len(pids)==len(records)==12
 (H/'PROCESS-VERIFICATION.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()

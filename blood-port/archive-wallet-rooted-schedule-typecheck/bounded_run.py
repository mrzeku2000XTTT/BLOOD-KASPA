#!/usr/bin/env python3
"""Bound one owned subprocess; hard conservative stop below requested 100 MB."""
from pathlib import Path
import sys,subprocess,os,time,signal,shutil,json
d=Path(sys.argv[1]).resolve();name=sys.argv[2];argv=sys.argv[3:]
limit=90_000_000; minimum=int(1.23*1024**3)
def size():return int(subprocess.check_output(['du','-sB1',str(d)]).split()[0])
def free():return shutil.disk_usage(d).free
start=size();peak=start;minfree=free();flag=None
with (d/(name+'.log')).open('wb') as f:
 if start>=limit or minfree<=minimum:
  flag='before_start_capacity';rc=125
 else:
  p=subprocess.Popen(argv,stdout=f,stderr=subprocess.STDOUT,cwd=d/'ws',start_new_session=True)
  while p.poll() is None:
   s=size();v=free();peak=max(s,peak);minfree=min(v,minfree)
   if s>=limit or v<=minimum:
    flag='private_stage_budget' if s>=limit else 'shared_free_floor'
    os.killpg(p.pid,signal.SIGTERM)
    try:p.wait(timeout=.25)
    except subprocess.TimeoutExpired:
     os.killpg(p.pid,signal.SIGKILL);p.wait()
    break
   time.sleep(.05)
  rc=p.wait()
  if flag:rc=125
peak=max(peak,size());minfree=min(minfree,free())
r={'name':name,'exit':rc,'capacity_stop':flag,'start_allocated_bytes':start,'peak_allocated_bytes':peak,'current_allocated_bytes':size(),'minimum_shared_free_bytes':minfree,'budget_stop_allocated_bytes':limit,'minimum_free_floor_bytes':minimum}
(d/(name+'.capacity.json')).write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
sys.exit(rc)

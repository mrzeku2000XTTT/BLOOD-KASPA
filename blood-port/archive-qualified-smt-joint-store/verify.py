"""Offline test harness. Use a new private --work directory on each invocation."""
import argparse,hashlib,json,os,signal,subprocess,sys,runpy,time
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
def verify(root,w,blood,receipt):
 root=root.resolve();w=w.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False)
 ws=w/'ws';fix=w/'fixture';db=w/'tool-db';logs=w/'logs';logs.mkdir();p=root/'blood-port'
 h=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
 runpy.run_path(str(p/'archive-utxo-relative-anchor/fixture.py'),run_name='archive_source')['gen'](fix,False)
 runpy.run_path(str(here/'stage.py'),run_name='sealed_plan')['stage'](root,ws,fix)
 runpy.run_path(str(here/'oracle.py'),run_name='independent_images')['oracle'](root,ws,fix)
 env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(db)]
 report={'node_base': 'af165877c1a14147f301f0ef1d7136371c74806b','upstream':'2607c4629fe3eddad4e957247c6955358fc96e04',
 'fixture':'skip-PoW archival Custom450','current_authority':False,'filesystem':'one write_durable Stable replacement; serialized writer in trusted private directory','runs':[]}
 def run(label,args,t=700):
  proc=subprocess.run(cmd+args,cwd=ws,capture_output=True,text=True,env=env,timeout=t)
  out=proc.stdout+proc.stderr;(logs/(label+'.txt')).write_text(out)
  assert proc.returncode==0,(label,proc.returncode,out)
  if args[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out,(label,out)
  report['runs'].append(dict(case=label,code=proc.returncode,arguments=args,output=out.replace(str(w),'<private-work>')));print('PASS',label,flush=True)
 def args(name,vm=False):
  return ['test','virtual','--engine','vm'if vm else'native']+([]if vm else['--release','--show-output'])+['-k',name,'--timeout','600']
 run('check',['check','virtual']);run('lint',['lint','virtual'])
 run('vm-real-smt-bytes',args('joint archive pure',True));run('native-real-smt-bytes',args('joint archive pure'))
 run('native-sealed-writer',args('joint archive native sealed'));run('native-fresh-cold-reader',args('joint archive native separate cold'))
 base=ws/'joint-base-reference.test';final=ws/'joint-physical.current';oracle0=fix/'expected-657.bin';oracle1=fix/'expected-660.bin'
 assert base.read_bytes()==oracle0.read_bytes() and final.read_bytes()==oracle1.read_bytes()
 os.mkfifo(ws/'archive-kill.fifo',mode=0o600);flag=ws/'archive-base.stable';crash=ws/'joint-kill.current'
 with (logs/'kill.txt').open('wb')as out:
  child=subprocess.Popen(cmd+args('joint archive crash barrier'),cwd=ws,stdout=out,stderr=out,env=env,start_new_session=True)
  try:
   start=time.monotonic()
   while not flag.exists():
    assert child.poll() is None and time.monotonic()-start<600,('waiting for writer',child.poll())
    time.sleep(.02)
   assert flag.read_bytes()==b'657' and crash.read_bytes()==oracle0.read_bytes()
   os.killpg(child.pid,signal.SIGKILL);rc=child.wait(timeout=10);assert rc==-signal.SIGKILL
  finally:
   if child.poll() is None:os.killpg(child.pid,signal.SIGKILL);child.wait()
 (ws/'restart-mode.test').write_text('local-test-restart');run('fresh-native-resume',args('joint archive crash barrier'))
 assert crash.read_bytes()==oracle1.read_bytes()
 report['kill']={'writer_group_exit':rc,'barrier':'post 657 stable, before 660 commit; not mid-filesystem-write or power cut',
 'after_restart_exact':True};report['states']=[dict(row=row,size=x.stat().st_size,sha256=h(x),count=c,smt_rows=n)for row,x,c,n in [(657,base,1096,10),(660,final,1102,20)]]
 report['reproduced_inputs']={str(x.relative_to(p)):h(x)for x in (p/'archive-qualified-smt-batch/STAGED-SHA256.txt',p/'archive-qualified-smt-batch/FIXTURES.json',p/'smt-incremental-batch/RUST-REFERENCE.json')}
 receipt.write_text(json.dumps(report,indent=2)+'\n');print('PASS complete independent images and archive post-publication SIGKILL',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--work',type=Path,required=True);a.add_argument('--blood',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);x=a.parse_args();verify(x.repo,x.work,x.blood,x.receipt)

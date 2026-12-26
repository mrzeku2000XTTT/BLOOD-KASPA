#!/usr/bin/env python3
"""Actual discovered endpoint in BOTH native durable seed and fresh resume.
Uses prior exact archive and journal oracle; no target port CLI or body fixture."""
from pathlib import Path
import runpy,sys
D=Path(__file__).resolve().parent;P=D.parent;R=P/'archive-dynamic-restart-resume';A=P/'peer-discovery-reconnect-loopback';sys.dont_write_bytecode=True
sys.path.insert(0,str(R))
try:prior=runpy.run_path(str(R/'verify_live.py'),run_name='prior_native_restart_harness')
finally:sys.path.pop(0)
s=prior['s'];build=prior['build'];discovery_build=runpy.run_path(str(A/'discovery_oracle.py'),run_name='prior_address_oracle')['build']
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
replace("('producer','server','requester','inputs','plans','run-root','receipt','capture')","('producer','server','requester','discovery','inputs','plans','run-root','receipt','capture')")
replace("(D/'ORACLE.json').read_text()","(P/'archive-dynamic-restart-resume/ORACLE.json').read_text()")
replace("sha((D/'ORACLE.json').read_bytes())","sha((P/'archive-dynamic-restart-resume/ORACLE.json').read_bytes())")
replace("s=c=None","s=c=ds=None")
replace("  result=[];all_actual=[];loc=o.plans/",r'''  addr_oracle,prior_archive=discovery_build(port);assert prior_archive==j
  # The preceding discovery package had four metadata-positive flows.
  # This joint package needs eight independent positive exchanges, plus
  # the exact previously encoded nine invalid metadata cases.
  plan=[dict(addr_oracle['plans'][0],protocol=10 if i%2==0 else 11)for i in range(8)]+addr_oracle['plans'][4:]
  dseed=o.run_root/'discovery';denv=iso.isolated_env(dseed);dl=dseed/'stdout';de=dseed/'stderr'
  ds=subprocess.Popen([str(o.discovery),str(port)],cwd=dseed,env=denv,stdin=subprocess.DEVNULL,stdout=dl.open('wb'),stderr=de.open('wb'),start_new_session=True)
  v=wait_line(ds,dl,r'DISCOVERY SEED READY 127\.0\.0\.1 (\d+) target=(\d+) PID (\d+) labOnly=true',check,45);seed=int(v[1]);assert seed!=port and int(v[2])==port and int(v[3])==ds.pid and ds.pid not in(s.pid,c.pid)and two_loopback_listeners(seed,port)
  di=0;policy_negative=[]
  def verify_discovery(ls,di,pid,phase,accepted):
   x=plan[di];proto=x['protocol'];assert f'DISCOVERY HANDSHAKE protocol={proto} nonce={750+di} remote=11 metadataOnly=true PID {pid}'in ls
   devents=[];dw=[]
   for line in ls:
    if line.startswith('DISCOVERY EVENT '):e,raw=observed_event(line[len('DISCOVERY '):]);devents.append(e);dw.append(raw)
   assert len(devents)==4 and all(all(e[z]==v for z,v in w.items())for e,w in zip(devents,x['events'])),(di,devents,x)
   wait_line(ds,dl,rf'DISCOVERY SEED CLOSED {di} protocol={proto} nonce={750+di} clientAdvertised=0 PID {ds.pid}',check,60)
   observed=[]
   for line in dl.read_text().splitlines():
    if line.startswith(f'DISCOVERY SERVER EVENT {di} '):
     _,_,_,_,idx,direction,raw=line.split(' ',6);assert int(idx)==len(observed);observed.append((direction,bytes.fromhex(raw)))
   assert observed==[('send'if e['direction']=='recv'else'recv',w)for e,w in zip(devents,dw)]
   if accepted:
    assert f'RESTART DISCOVERY SELECT phase={phase} protocol={proto} seed={seed} port={port} response={sha(dw[-1])} attempts=1 candidateAuthority=false'in ls
   else:assert not any(y.startswith('RESTART DISCOVERY SELECT ')for y in ls)
   assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check()
   return dict(connection=di,process_pid=pid,discovery_pid=ds.pid,negotiated_protocol=proto,nonce=750+di,seed_port=seed,learned_target=port if accepted else None,response_pin=sha(dw[-1]),phase=phase,accepted_metadata=accepted,candidate_authority=False,exact_actual_sender_receiver=True,official_protoc_checked=True,events=devents)
  result=[];all_actual=[];loc=o.plans/''')
replace("seed_args=[str(o.requester),'seed-hold'if name=='full'else'seed',str(port),str(local),str(prefix),marker]","seed_args=[str(o.requester),'seed-hold'if name=='full'else'seed',str(seed),str(plan[di]['protocol']),str(local),str(prefix),marker]")
replace("   first_row=verify_wire(first_records,a['attempts'][0],k,challenge,first.pid);k+=1","""   discovered_first=verify_discovery(first_records,di,first.pid,'seed',True);di+=1
   assert 'RESTART DISCOVERY RESULT phase=seed attempts=1 failures=1 retired=0 completed=0 candidateAuthority=false'in first_records
   first_row=verify_wire(first_records,a['attempts'][0],k,challenge,first.pid);k+=1;first_row['discovery']=discovered_first""")
replace("[str(o.requester),'resume',str(port),str(bh/'local-prefix.bin'),str(bp),gp,aa,'full',marker]","[str(o.requester),'resume',str(seed),'11',str(bh/'local-prefix.bin'),str(bp),gp,aa,'full',marker]")
replace("   second=subprocess.Popen([str(o.requester),'resume',str(port),str(local),str(prefix),generation,ap,name,marker]","   second=subprocess.Popen([str(o.requester),'resume',str(seed),str(plan[di]['protocol']),str(local),str(prefix),generation,ap,name,marker]")
replace("   second_row=verify_wire(ls,a['attempts'][1],k,challenge+1,second.pid);k+=1","""   assert next(i for i,x in enumerate(ls)if x.startswith('RESTART PREFIX '))<next(i for i,x in enumerate(ls)if x.startswith('DISCOVERY HANDSHAKE '))
   discovered_second=verify_discovery(ls,di,second.pid,'resume',True);di+=1
   assert ('RESTART DISCOVERY RESULT phase=resume attempts=1 failures=0 retired=0 completed=1 candidateAuthority=false'if name=='full'else('RESTART DISCOVERY RESULT phase=resume attempts=1 failures=1 retired=0 completed=0 candidateAuthority=false'if name=='exhausted'else'RESTART DISCOVERY RESULT phase=resume attempts=1 failures=1 retired=1 completed=0 candidateAuthority=false'))in ls
   second_row=verify_wire(ls,a['attempts'][1],k,challenge+1,second.pid);k+=1;second_row['discovery']=discovered_second
   assert discovered_first['nonce']!=discovered_second['nonce']and discovered_first['process_pid']!=discovered_second['process_pid']""")
replace("  assert k==8 and len(local_negative)==4","""  assert k==8 and di==8 and len(local_negative)==4
  # Run nine actual invalid metadata exchanges from a valid cold recorded
  # positive prefix. The original archive listener is finished; no archive
  # connection can be initiated by invalid metadata.
  for x in plan[8:]:
   name='policy-'+x['mode'];home=o.run_root/name;env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin');prefix=home/'record'
   before=dict(old_files,**{'resume-anchor':anchors[594]});ap=sha(anchors[594])
   for n,z in before.items():(home/('record-'+n)).write_bytes(z)
   proc=subprocess.Popen([str(o.requester),'resume',str(seed),str(x['protocol']),str(home/'local-prefix.bin'),str(prefix),generation,ap,name,marker],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:stdout,err=proc.communicate(timeout=90);assert proc.returncode==0 and err==b'',(name,proc.returncode,stdout[-3000:],err)
   finally:stop(proc)
   ls=stdout.decode().splitlines();assert f'RESTART DISCOVERY POLICY REFUSED mode={name} error={x["status"]} archiveDial=false candidateAuthority=false PID {proc.pid}'in ls
   assert next(i for i,v in enumerate(ls)if v.startswith('RESTART PREFIX '))<next(i for i,v in enumerate(ls)if v.startswith('DISCOVERY HANDSHAKE '))and not any(v.startswith(('RECONNECT HANDSHAKE','RESTART RESUMED'))for v in ls)
   discovery=verify_discovery(ls,di,proc.pid,'resume',False);di+=1
   assert journal_tree(prefix)==before and len(before)==38
   policy_negative.append(dict(case=name,process_pid=proc.pid,expected_error=x['status'],verified_recorded_prefix=True,archive_dials=0,candidate_authority=False,current_admission=False,files_unchanged=38,discovery=discovery));print('actual discovered restart policy refusal',name,'no archive dial, 38+43 files unchanged',flush=True)
  assert di==17 and len(policy_negative)==9 and ds.wait(timeout=45)==0 and de.read_bytes()==b''""")
replace("scope='Actual native process restart with exact recorded structural prefix and fresh actual certified graph/body acquisition; mixed archival evidence, not all-live or current'","scope='Actual native discovered two-process durable recorded-prefix restart, fresh separate discovery and archive graph requalification; mixed archival evidence not all-live or current'")
assert s.count('local_negatives=local_negative,independent_journal=o_summary')==2
s=s.replace('local_negatives=local_negative,independent_journal=o_summary','local_negatives=local_negative,policy_negatives=policy_negative,discovery_seed_port=seed,discovered_archive_port=port,discovery_server_pid=ds.pid,independent_discovery_oracle=addr_oracle,independent_journal=o_summary')
replace("finally:stop(c);stop(s);check()","finally:stop(ds);stop(c);stop(s);check()")
def two_loopback_listeners(a,b):
 expected={f'0100007F:{a:04X}',f'0100007F:{b:04X}'}
 seen={x.split()[1]for x in Path('/proc/net/tcp').read_text().splitlines()[1:]if len(x.split())>3 and x.split()[3]=='0A'}
 assert seen==expected and not any(len(x.split())>3 and x.split()[3]=='0A'for x in Path('/proc/net/tcp6').read_text().splitlines()[1:]),seen
 return True
g={'__name__':'discovered_restart_harness','__file__':str(D/'verify_live.py'),'build':build,'discovery_build':discovery_build,'two_loopback_listeners':two_loopback_listeners};exec(compile(s,str(R/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()

#!/usr/bin/env python3
"""Native isolated actual recipient independently validates wire into archive pool."""
from pathlib import Path
import argparse,hashlib,json,os,re,runpy,selectors,shutil,subprocess,sys,time
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
old=runpy.run_path(str(P/'archive-transaction-relay-loopback/verify_live.py'),run_name='receiver_prior_helpers')
iso=old['iso'];files=old['files'];listening=old['listening'];sha=old['sha']
roots=['fcfeb969ba93937e274927a1a82a2b2e6b745c16e1f34bd2b9cee8e4c8803f48','d7df22329382de0efe38fe859c6837d8d1bcf34cfabad4fce9ebffc18bd77d36']
gens=['920c6a1b4f3b19b2b911c5b8d11e7fa520abf7a6d492ddd895445f7f9bb9232f','620eb80dc4c7d25b94df01087f25d95c64edbca6263205b09d5536ce9a4d4347']
def main():
 a=argparse.ArgumentParser();a.add_argument('--exe',type=Path,required=True);a.add_argument('--run-root',type=Path,required=True);a.add_argument('--outer-namespace',required=True);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 assert os.getpid()==1
 net,check=iso['activate'](o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 j=json.loads((H/'receiver-fixture.json').read_text());o.run_root.mkdir(parents=True,exist_ok=True)
 proto=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert proto;schema=P.parent/'protocol/p2p/proto'
 result=dict(scope='actual native isolated recipient validates only root-pinned archival candidates; negative remote inventory/body intentionally invalid',source_fixture_sha256=sha((H/'receiver-fixture.json').read_bytes()),binary_sha256=sha(o.exe.read_bytes()),loopback_only=True,external_routes=False,current_admission=False,forwarding=False,cases=[])
 for fixture in j['cases']:
  mode=fixture['mode'];idx=0 if mode=='before'else 1;row=[4996,5000][idx];p=[10,11][idx];n=len(fixture['request_ids'])
  base=o.run_root/mode;base.mkdir();sdir=base/'server';cdir=base/'client'
  se=iso['isolated_env'](sdir);ce=iso['isolated_env'](cdir)
  assert not files(cdir)
  s=c=None;prefix=b''
  try:
   check();s=subprocess.Popen([str(o.exe),'server',mode,str(sdir/'state')],cwd=sdir,env=se,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+360
   while time.monotonic()<end and b'\n'not in prefix:
    if s.poll()is not None:raise RuntimeError('producer failed '+s.stderr.read().decode(errors='replace'))
    if sel.select(.25):prefix+=os.read(s.stdout.fileno(),4096)
    assert len(prefix)<8192;check()
   sel.close()
   marker=re.fullmatch(r'READY 127\.0\.0\.1 (\d+) PID (\d+) row=(\d+) root=([a-f0-9]{64}) generation=([a-f0-9]{64}) ready=(\d+) accepted=(\d+) orphan=(\d+) current=false',prefix.split(b'\n',1)[0].decode())
   assert marker,prefix;port=int(marker[1]);assert int(marker[2])==s.pid and listening(port)
   assert int(marker[3])==row and marker[4]==roots[idx] and marker[5]==gens[idx]
   assert int(marker[6])==(3 if idx==0 else 1) and int(marker[7])==(0 if idx==0 else 2) and int(marker[8])==1
   original=files(sdir);assert original
   assert not files(cdir),'recipient must start with empty local filesystem'
   check();c=subprocess.Popen([str(o.exe),'client',mode,str(port),str(cdir/'state')],cwd=cdir,env=ce,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   out,ce2=c.communicate(timeout=180);more,se2=s.communicate(timeout=60);so=prefix+more
   assert c.returncode==s.returncode==0 and not ce2 and not se2,(c.returncode,s.returncode,out.decode(errors='replace'),so.decode(errors='replace'),ce2,se2)
   assert s.pid!=c.pid and files(sdir)==original
   local=files(cdir);assert local
   assert all(x.lstat().st_nlink==1 for x in cdir.rglob('*')if x.is_file())
   cl=out.decode().splitlines();sl=so.decode().splitlines()
   assert f'ARCHIVE RELAY CLIENT CLOSED protocol={p} mode={mode} PID {c.pid}'in cl
   assert f'ARCHIVE RELAY SERVER CLOSED protocol={p} mode={mode} sent={n} rejected=false PID {s.pid}'in sl
   events=[x.split()[1:]for x in cl if x.startswith('EVENT ')]
   expected=[['inventory',fixture['inventory']],['request',fixture['request']]]+[['reply',str(i),w]for i,w in enumerate(fixture['replies'])]
   assert events==expected
   for e in events:
    b=bytes.fromhex(e[-1]);decoded=subprocess.check_output([proto,'--experimental_allow_proto3_optional','-I',str(schema),'--decode=protowire.KaspadMessage','messages.proto'],input=b)
    assert b==subprocess.check_output([proto,'--experimental_allow_proto3_optional','-I',str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=decoded)
   ready=3 if idx==0 else 1;missing=1 if mode=='nonready'else 0;skip=2 if mode=='nonready'else 0;nf=missing
   assert f'RECIPIENT RESTORED row={row} root={roots[idx]} generation={gens[idx]} received={n} ready={ready} missing={missing} notfound={nf} known_skipped={skip} orphan=0 current=false' in cl
   recheck='RECIPIENT RECHECK oldready=3 newready=1 accepted=2 duplicate=true wrongid=true invalidsig=true stale=true restart=true current=false'
   assert (recheck in cl)==(mode=='before')
   case=dict(mode=mode,protocol=p,root=roots[idx],generation=gens[idx],original_row=row,recipient_ready=ready,missing_input_refused=missing,accepted_inventory_skipped=skip,peer_not_found=nf,orphan_pool_count=0,recipient_restarted=True,root_transition_rechecked=mode=='before',same_id_invalid_signature_refused=mode=='before',duplicate_refused=mode=='before',wrong_response_id_refused=mode=='before',stale_root_refused=mode=='before',prior_received_accepted_refused=2 if mode=='before'else 0,actual_local_state_files=len(local),producer_state_unchanged=True,producer_files=len(original),received_exact_protoc=True,wire_events=[dict(kind=e[0],sha256=sha(bytes.fromhex(e[-1])))for e in events])
   result['cases'].append(case)
   print('PASS',mode,'protocol',p,'actual recipient',ready,'ready',missing,'missing refused',skip,'accepted skipped;',len(local),'own files',flush=True)
  except BaseException:
   if prefix:print('server first marker',prefix.decode(errors='replace'),file=sys.stderr,flush=True)
   raise
  finally:
   for proc in (c,s):
    if proc and proc.poll()is None:proc.kill();proc.wait()
   check()
 o.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('3 actual native independent recipient process cases passed',flush=True)
if __name__=='__main__':main()

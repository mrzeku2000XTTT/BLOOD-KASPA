#!/usr/bin/env python3
"""Separate native processes, dedicated loopback namespace, independent wire verification."""
from pathlib import Path
import argparse,hashlib,json,os,re,runpy,selectors,shutil,subprocess,sys,time
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
iso=runpy.run_path(str(P/'peer-rust-reference-loopback/isolation.py'),run_name='relay_isolation')
sha=lambda b:hashlib.sha256(b).hexdigest()
def files(d):
 return {str(p.relative_to(d)):sha(p.read_bytes())for p in d.rglob('*')if p.is_file()}
def listening(port):
 for row in Path('/proc/net/tcp').read_text().splitlines()[1:]:
  a=row.split()
  if a[1]==f'0100007F:{port:04X}' and a[3]=='0A':return True
 return False
def main():
 a=argparse.ArgumentParser();a.add_argument('--exe',type=Path,required=True);a.add_argument('--run-root',type=Path,required=True);a.add_argument('--outer-namespace',required=True);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 assert os.getpid()==1
 net,check=iso['activate'](o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 oracle=json.loads((H/'fixture-receipt.json').read_text())
 print('isolated network; starting exact archive fixture relay',flush=True)
 o.run_root.mkdir(parents=True,exist_ok=True)
 result=dict(scope='actual isolated native P2P relay of root-pinned ready archival fixture candidates only',fixture_sha256=sha((H/'fixture-receipt.json').read_bytes()),binary_sha256=sha(o.exe.read_bytes()),network=dict(only_loopback=True,external_routes=False,separate_net_pid_namespaces=True),current_admission=False,public_network=False,cases=[])
 proto=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert proto
 schema=P.parent/'protocol/p2p/proto'
 for mode in ('before','after','duplicate'):
  idx=0 if mode=='before' else 1;p=10 if idx==0 else 11
  base=o.run_root/mode;base.mkdir();sdir=base/'server';cdir=base/'client'
  se=iso['isolated_env'](sdir);ce=iso['isolated_env'](cdir)
  fixture=oracle['cases'][idx];prefix=b'';s=c=None
  try:
   check()
   s=subprocess.Popen([str(o.exe),'server',mode,str(sdir/'state')],cwd=sdir,env=se,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ)
   end=time.monotonic()+360
   while time.monotonic()<end and b'\n' not in prefix:
    if s.poll() is not None:raise RuntimeError('server readiness failure '+s.stderr.read().decode(errors='replace'))
    if sel.select(.25):prefix+=os.read(s.stdout.fileno(),4096)
    assert len(prefix)<8192;check()
   sel.close()
   m=re.fullmatch(r'READY 127\.0\.0\.1 (\d+) PID (\d+) row=(\d+) root=([a-f0-9]{64}) generation=([a-f0-9]{64}) ready=(\d+) accepted=(\d+) orphan=(\d+) current=false',prefix.split(b'\n',1)[0].decode());assert m,prefix
   port=int(m[1]);assert int(m[2])==s.pid and listening(port) and int(m[3])==fixture['row']
   assert int(m[6])==len(fixture['ready_ids']) and int(m[7])==(0 if idx==0 else 2) and int(m[8])==1
   assert m[4]==('fcfeb969ba93937e274927a1a82a2b2e6b745c16e1f34bd2b9cee8e4c8803f48'if idx==0 else'd7df22329382de0efe38fe859c6837d8d1bcf34cfabad4fce9ebffc18bd77d36')
   assert m[5]==('920c6a1b4f3b19b2b911c5b8d11e7fa520abf7a6d492ddd895445f7f9bb9232f'if idx==0 else'620eb80dc4c7d25b94df01087f25d95c64edbca6263205b09d5536ce9a4d4347')
   initial=files(sdir);assert initial
   check();c=subprocess.Popen([str(o.exe),'client',mode,str(port)],cwd=cdir,env=ce,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   out,ce2=c.communicate(timeout=60);more,se2=s.communicate(timeout=60);so=prefix+more
   assert c.returncode==s.returncode==0 and not ce2 and not se2,(c.returncode,s.returncode,out.decode(errors='replace'),so.decode(errors='replace'),ce2,se2)
   assert c.pid!=s.pid and initial==files(sdir),'archived state changed while serving'
   cl=out.decode().splitlines();sl=so.decode().splitlines()
   assert f'ARCHIVE RELAY CLIENT CLOSED protocol={p} mode={mode} PID {c.pid}'in cl
   assert f'ARCHIVE RELAY SERVER CLOSED protocol={p} mode={mode} sent={0 if mode=="duplicate"else 5} rejected={str(mode=="duplicate").lower()} PID {s.pid}'in sl
   events=[l.split()[1:]for l in cl if l.startswith('EVENT ')]
   expected=[['inventory',fixture['inventory']]]
   if mode=='duplicate':assert 'ARCHIVE RELAY DUPLICATE REFUSED replies=0' in cl
   else:
    expected+=[['request',oracle['request']]]+[['reply',str(i),w]for i,w in enumerate(fixture['response'])]
    assert f'ARCHIVE RELAY EXACT found={len(fixture["ready_ids"])} notfound={5-len(fixture["ready_ids"])} current=false'in cl
   assert events==expected
   for e in events:
    b=bytes.fromhex(e[-1]);d=subprocess.check_output([proto,'--experimental_allow_proto3_optional','-I',str(schema),'--decode=protowire.KaspadMessage','messages.proto'],input=b)
    assert b==subprocess.check_output([proto,'--experimental_allow_proto3_optional','-I',str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=d)
   result['cases'].append(dict(mode=mode,protocol=p,row=fixture['row'],root=m[4],generation=m[5],native_distinct_processes=True,native_bidirectional_handshake_ping_pong=True,ready_count=int(m[6]),accepted_excluded=int(m[7]),orphan_excluded=int(m[8]),found=0 if mode=='duplicate' else int(m[6]),notfound=0 if mode=='duplicate' else 5-int(m[6]),duplicate_refused=(mode=='duplicate'),wire_exact=True,read_only_disk_files=len(initial),disk_unchanged=True,wire_events=[dict(kind=e[0],sha256=sha(bytes.fromhex(e[-1])))for e in events]))
   print('PASS',mode,'row',fixture['row'],'protocol',p,'wire events',len(events),'read-only evidence files',len(initial),flush=True)
  except BaseException:
   if prefix:print('server first marker',prefix.decode(errors='replace'),file=sys.stderr,flush=True)
   raise
  finally:
   for proc in (c,s):
    if proc and proc.poll() is None:proc.kill();proc.wait()
   check()
 o.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('3 native loopback cases passed; all exact ordered protobuf data and archived-only readiness',flush=True)
if __name__=='__main__':main()

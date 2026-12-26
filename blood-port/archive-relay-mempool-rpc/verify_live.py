#!/usr/bin/env python3
"""Actual relay ingress native process -> same PID root-pinned RPC; independent curl/protoc."""
from pathlib import Path
import argparse,hashlib,json,os,re,runpy,selectors,shutil,struct,subprocess,sys,time
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
prior=runpy.run_path(str(P/'archive-transaction-relay-loopback/verify_live.py'),run_name='rpc_ingress_helpers')
iso=prior['iso'];files=prior['files'];listening=prior['listening'];sha=prior['sha']
def read_until(proc,marker,timeout=180):
 data=b'';sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);end=time.monotonic()+timeout
 while time.monotonic()<end:
  if marker in data and data.endswith(b'\n'):break
  if proc.poll()is not None:
   data+=proc.stdout.read();break
  if sel.select(.2):data+=os.read(proc.stdout.fileno(),16384)
  assert len(data)<262144
 sel.close()
 assert marker in data and data.endswith(b'\n'),(data,proc.poll())
 return data
def frames(raw):
 out=[];i=0
 while i<len(raw):
  assert raw[i]==0 and i+5<=len(raw);n=int.from_bytes(raw[i+1:i+5],'big');i+=5;assert n<=len(raw)-i
  out.append(raw[i:i+n]);i+=n
 return out
def query(port,case,home,env,proto,schema,pid):
 request=bytes.fromhex(case['request']);framed=b'\0'+struct.pack('>I',len(request))+request
 name=case['name'];inp=home/(name+'.bin');hdr=home/(name+'.headers');out=home/(name+'.response')
 inp.write_bytes(framed)
 argv=['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','20','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(inp),'--dump-header',str(hdr),'--output',str(out),f'http://127.0.0.1:{port}'+case['path']]
 p=subprocess.Popen(argv,env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  a,b=p.communicate(timeout=24);assert p.returncode==0 and not a and not b and p.pid!=pid,(name,p.returncode,a,b)
 finally:
  if p.poll()is None:p.kill();p.wait()
 h=hdr.read_bytes();assert h.startswith(b'HTTP/2 200') and re.search(rb'(?im)^grpc-status:\s*'+str(case['status']).encode()+rb'\r?$',h),(name,h)
 raw=out.read_bytes();actual=frames(raw)
 expected=[bytes.fromhex(case['response'])]if case['response']else[]
 assert actual==expected,(name,[z.hex()for z in actual],case['response'])
 for z in actual:
  archive=case['path'].startswith('/blood.archive')
  kind='blood.archive.v1.ArchiveMempoolResponse'if archive else'protowire.KaspadResponse';file='archive_mempool.proto'if archive else'messages.proto'
  cmd=[proto,'--experimental_allow_proto3_optional','-I',str(H),'-I',str(schema)]
  text=subprocess.check_output(cmd+['--decode='+kind,file],input=z)
  assert subprocess.check_output(cmd+['--encode='+kind,file],input=text)==z
  if archive:assert b'historical_only: true'in text and b'current_membership:'not in text and b'verbose_omitted: true'in text
  else:assert b'Current mempool unavailable: no active authenticated current mempool'in text and b'entries {'not in text and b'entry {'not in text
 return dict(name=name,path=case['path'],status=case['status'],responses=len(actual),response_wire_sha256=sha(raw),request_wire_sha256=sha(framed),independent_protoc_exact=True)
def main():
 a=argparse.ArgumentParser();a.add_argument('--exe',type=Path,required=True);a.add_argument('--run-root',type=Path,required=True);a.add_argument('--outer-namespace',required=True);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 assert os.getpid()==1;_,check=iso['activate'](o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 j=json.loads((H/'rpc-fixtures.json').read_text());o.run_root.mkdir(parents=True,exist_ok=True)
 proto=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert proto;schema=P.parent/'rpc/grpc/core/proto'
 ingress=json.loads((P/'archive-transaction-relay-receiver/receiver-fixture.json').read_text())
 result=dict(scope='same native recipient process exposes archival-only RPC after independently verified original transaction ingress; current RPC unavailable',native_executable_sha256=sha(o.exe.read_bytes()),fixtures_sha256=sha((H/'rpc-fixtures.json').read_bytes()),current_membership=False,external_network=False,cases=[])
 for f,relay in zip(j['cases'],ingress['cases']):
  mode=f['mode'];assert mode==relay['mode']
  base=o.run_root/mode;base.mkdir();sdir=base/'producer';cdir=base/'recipient';qdir=base/'query'
  se=iso['isolated_env'](sdir);ce=iso['isolated_env'](cdir);qe=iso['isolated_env'](qdir);assert not files(cdir)
  s=c=None;prefix=rprefix=b''
  try:
   check();s=subprocess.Popen([str(o.exe),'server',mode,str(sdir/'state')],cwd=sdir,env=se,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   prefix=read_until(s,b'current=false\n')
   match=re.search(rb'READY 127\.0\.0\.1 (\d+) PID (\d+) row=(\d+) root=([0-9a-f]{64}) generation=([0-9a-f]{64})',prefix);assert match,prefix
   pport=int(match[1]);assert int(match[2])==s.pid and int(match[3])==f['row'] and match[4].decode()==f['root'] and match[5].decode()==f['generation'] and listening(pport)
   producer=files(sdir);assert producer
   c=subprocess.Popen([str(o.exe),'receive-serve',mode,str(pport),str(cdir/'state'),str(len(f['queries']))],cwd=cdir,env=ce,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   rprefix=read_until(c,b'ARCHIVE MEMPOOL RPC READY',240)
   # A read may end immediately after the marker; wait for the full line.
   rp=re.search(rb'ARCHIVE MEMPOOL RPC READY 127\.0\.0\.1 (\d+) PID (\d+) row=(\d+) root=([0-9a-f]{64}) generation=([0-9a-f]{64}) ready=(\d+) tracked=(\d+) historical=true current=false\n',rprefix)
   assert rp,rprefix
   port=int(rp[1]);assert int(rp[2])==c.pid and c.pid!=s.pid and int(rp[3])==f['row'] and rp[4].decode()==f['root'] and rp[5].decode()==f['generation'] and int(rp[6])==int(rp[7])==len(f['ready']) and listening(port)
   assert 'RECIPIENT RESTORED row='+str(f['row']) in rprefix.decode()
   # Exact preceding P2P application-layer bytes really received by same
   # PID; no static injected ready set.
   actual=[x.split()[1:]for x in rprefix.decode().splitlines()if x.startswith('EVENT ')]
   expected=[['inventory',relay['inventory']],['request',relay['request']]]+[['reply',str(i),x]for i,x in enumerate(relay['replies'])]
   assert actual==expected
   so,se2=s.communicate(timeout=60);assert s.returncode==0 and not se2,(so,se2)
   assert files(sdir)==producer
   baseline=files(cdir);assert baseline
   events=[]
   for case in f['queries']:
    check();events.append(query(port,case,qdir,qe,proto,schema,c.pid));assert files(cdir)==baseline and files(sdir)==producer
   tail,ce2=c.communicate(timeout=45);assert c.returncode==0 and not ce2,(tail,ce2)
   all_lines=(rprefix+tail).decode().splitlines()
   for i in range(1,len(f['queries'])+1):assert f'ARCHIVE MEMPOOL RPC CONNECTION {i} CLOSED PID {c.pid}'in all_lines
   assert f'ARCHIVE MEMPOOL RPC CLOSED PID {c.pid} historical=true current=false'in all_lines
   assert files(cdir)==baseline and files(sdir)==producer
   result['cases'].append(dict(mode=mode,row=f['row'],root=f['root'],generation=f['generation'],same_native_pid_after_real_relay=True,producer_distinct=True,independent_curl_protoc=True,receiver_ready=len(f['ready']),receiver_disk_files=len(baseline),all_query_disk_bytes_unchanged=True,producer_disk_unchanged=True,queries=events))
   print('PASS',mode,'same native ingress PID',len(events),'RPC queries of exact independent bytes and gRPC statuses',flush=True)
  except BaseException:
   print('producer marker',prefix.decode(errors='replace'),'recipient marker',rprefix.decode(errors='replace'),file=sys.stderr,flush=True)
   raise
  finally:
   for proc in (s,c):
    if proc and proc.poll()is None:proc.kill();proc.wait()
   check()
 o.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('PASS 3 isolated native recipient+RPC modes, 30 exact replies, 9 proper grpc errors',flush=True)
if __name__=='__main__':main()

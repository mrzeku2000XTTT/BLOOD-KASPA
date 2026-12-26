#!/usr/bin/env python3
"""Actual separate Blood archival wallet server, official curl HTTP/2 +
independent protoc custom schema checks; isolated fresh loopback only.
All archive bytes unchanged by requests. No signing/current API/writes."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,subprocess,sys,struct
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
iso=load('arcw_iso',P/'peer-rust-reference-loopback/isolation.py')
dual=load('arcw_dual',P/'node-genesis-dual-service/verify_live.py')
probe=load('arcw_probe',P/'peer-grpc-independent-loopback/verify_independent.py')
exe,provision=map(lambda x:Path(x).resolve(),sys.argv[1:3]);outer=sys.argv[3];base=Path(sys.argv[4]).resolve();protoc=sys.argv[5]
assert os.getpid()==1,'fresh PID namespace required';isolation,check=iso.activate(outer)
m=json.loads((H/'fixture-manifest.json').read_text());home=base/'home';env=iso.isolated_env(home);archive=base/'archive';archive.mkdir();prefix=archive/'state'
sha=lambda b:hashlib.sha256(b).hexdigest()
def tree(p):return {str(x.relative_to(p)):('symlink:'+str(x.readlink())if x.is_symlink()else sha(x.read_bytes()))for x in sorted(p.rglob('*'))if x.is_file()or x.is_symlink()}
def command(binary,args,rc=0):
 r=subprocess.run([str(binary),*map(str,args)],env=env,cwd=home,stdin=subprocess.DEVNULL,capture_output=True,timeout=60)
 assert r.returncode==rc,(r.returncode,r.stdout[:256],r.stderr[:256])
 if rc==0:assert not r.stderr
 else:assert not r.stdout and r.stderr
 return r
def start(row,connections,pref=prefix):
 p=subprocess.Popen([str(exe),'serve-archive',str(pref),str(row['row']),row['root'],str(connections)],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
 try:
  lines=dual.Lines(p);line=lines.line(60)
  mt=re.fullmatch(r'READY 127\.0\.0\.1 (\d+) PID (\d+) ROW (\d+) ROOT ([0-9a-f]{64}) historicalOnly=true',line)
  assert mt and int(mt[2])==p.pid and int(mt[3])==row['row'] and mt[4]==row['root'],line
  port=int(mt[1]);check();assert dual.listening([port]);return p,lines,port
 except BaseException:
  probe.terminate(p);raise

def parse_frames(b):
 i=0;vs=[]
 while i<len(b):
  assert len(b)-i>=5 and b[i]==0;n=int.from_bytes(b[i+1:i+5],'big');assert n<=65536 and i+5+n<=len(b)
  vs.append(b[i+5:i+5+n]);i+=n+5
 return vs
def query(port,label,requests,status,answers,path='/blood.archive.v1.WalletArchive/Query'):
 inp=home/(label+'.request');hdr=home/(label+'.headers');out=home/(label+'.response')
 inp.write_bytes(b''.join(b'\0'+struct.pack('>I',len(x))+x for x in map(bytes.fromhex,requests)))
 args=['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','20','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(inp),'--dump-header',str(hdr),'--output',str(out),f'http://127.0.0.1:{port}'+path]
 p=subprocess.Popen(args,env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  b,e=p.communicate(timeout=24);assert p.returncode==0 and not b and not e,(label,p.returncode,b,e)
 finally:
  if p.poll() is None:p.kill();p.wait(timeout=3)
 h=hdr.read_bytes();assert h.startswith(b'HTTP/2 200') and re.search(rb'(?im)^grpc-status:\s*'+str(status).encode()+rb'\r?$',h),(label,h)
 raw=out.read_bytes();vs=parse_frames(raw);assert [x.hex()for x in vs]==answers,(label,len(vs),len(answers))
 for v in vs:
  t=subprocess.check_output([protoc,'--experimental_allow_proto3_optional',f'-I{H}','--decode=blood.archive.v1.ArchiveReply','archive_wallet.proto'],input=v).decode()
  assert 'historical_only: true' in t and 'current_balance_available:'not in t and 'current_authority:'not in t,t
 return dict(label=label,status=status,request_count=len(requests),response_count=len(vs),wire_sha256=sha(raw),official_protoc_decoded=True,client_pid=p.pid,path=path)
results=[]
for a in m['rows']:
 row=a['row'];check();assert dual.listening([])
 command(provision,[prefix,row]);before=tree(archive)
 # Wrong startup pin and unsupported command must fail without a listener.
 command(exe,['serve-archive',prefix,row,'00'*32,1],2)
 command(exe,['current'],2)
 assert tree(archive)==before and dual.listening([])
 p=None
 try:
  p,lines,port=start(a,6);c=a['cases'];bad={x['name']:x for x in a['negative']};summary=c[0];r=[]
  plans=[
   ('exact',[x['request']for x in c],0,[x['response']for x in c],'/blood.archive.v1.WalletArchive/Query'),
   ('wrongroot',[summary['request'],bad['wrong_root']['request']],9,[summary['response']],'/blood.archive.v1.WalletArchive/Query'),
   ('malformed',[bad['duplicate_query']['request']],3,[],'/blood.archive.v1.WalletArchive/Query'),
   ('current_path',[summary['request']],12,[],'/protowire.RPC/MessageStream'),
   ('invalid',[summary['request'],bad['stale_root_cursor' if row==5000 else 'invalid_address']['request']],3,[summary['response']],'/blood.archive.v1.WalletArchive/Query'),
   ('bounded',[summary['request']]*9,8,[summary['response']]*8,'/blood.archive.v1.WalletArchive/Query')
  ]
  for i,(label,req,status,ans,path)in enumerate(plans,1):
   v=query(port,f'{row}-{label}',req,status,ans,path)
   assert v['client_pid']!=p.pid;v.pop('client_pid');r.append(v)
   lines.exact(f'ARCHIVE CONNECTION {i} CLOSED PID {p.pid}',60)
   assert tree(archive)==before;check()
  lines.exact(f'ARCHIVE CLOSED PID {p.pid} historicalOnly=true',60);lines.end(probe);assert tree(archive)==before and dual.listening([])
  results.append(dict(row=row,root=a['root'],actual_distinct_native_process=True,baseline_persisted_files=len(before),all_read_only_bytes_unchanged=True,cases=r))
 finally:
  if p:probe.terminate(p)
  check()
# Explicit separate OS-process restart on the same exact original 5000 state.
a=m['rows'][-1];before=tree(archive);p=None
try:
 p,lines,port=start(a,1)
 s=a['cases'][0];restart=query(port,'restart5000',[s['request']],0,[s['response']]);restart.pop('client_pid')
 lines.exact(f'ARCHIVE CONNECTION 1 CLOSED PID {p.pid}',60)
 lines.exact(f'ARCHIVE CLOSED PID {p.pid} historicalOnly=true',60);lines.end(probe);assert tree(archive)==before and dual.listening([])
 # The old root no longer matches the active durable prefix.
 old=m['rows'][0];command(exe,['serve-archive',prefix,old['row'],old['root'],1],2)
 assert tree(archive)==before
finally:
 if p:probe.terminate(p)
 check()
# A separately provisioned public fixture changes root while the read-only
# server is idle. The service must re-open and refuse before emitting bytes;
# only the external fixture test utility writes the disposable archive.
transition=base/'transition';transition.mkdir();tprefix=transition/'state'
old,new=m['rows'];command(provision,[tprefix,old['row']]);p=None
try:
 p,lines,port=start(old,1,tprefix)
 command(provision,[tprefix,new['row']]);after=tree(transition)
 inp=home/'transition.request';inp.write_bytes(dual.frame(bytes.fromhex(old['cases'][0]['request'])))
 out=home/'transition.response';header=home/'transition.headers'
 r=subprocess.run(['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','20','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(inp),'--dump-header',str(header),'--output',str(out),f'http://127.0.0.1:{port}/blood.archive.v1.WalletArchive/Query'],env=env,cwd=home,stdin=subprocess.DEVNULL,capture_output=True,timeout=24)
 assert r.returncode!=0 and (not out.exists() or out.stat().st_size==0) and not header.read_bytes(),(r.returncode,r.stdout,r.stderr)
 so,se,rc=probe.checked_output(p,60);assert rc==2 and not lines.data and not so and b'original archive changed'in se
 assert tree(transition)==after and dual.listening([]);check()
finally:
 if p:probe.terminate(p)
 check()
print(json.dumps(dict(native_executable_sha256=sha(exe.read_bytes()),actual_original_archive=results,same_root_separate_process_restart=restart,
 independent_exact_protobuf_replies=sum(x['response_count']for v in results for x in v['cases'])+restart['response_count'],
 independent_client_streams=sum(len(v['cases'])for v in results)+1,
 historical_only=True,current_balance_available=False,current_authority=False,no_external_routes=True,all_query_disk_bytes_unchanged=True,
 wrong_startup_roots_refused=True,changed_active_archive_while_waiting_refused_before_reply=True,prior_current_rpc_path_unimplemented=True,no_signing_or_submission=True),indent=2))

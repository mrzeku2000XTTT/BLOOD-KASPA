#!/usr/bin/env python3
"""Actual root-pinned, watch-only HD ranges through native localhost gRPC.
Genuine complete archive proofs, public key fixtures only, current RPC refused."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,subprocess,sys,struct
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
iso=load('archd_iso',P/'peer-rust-reference-loopback/isolation.py')
dual=load('archd_dual',P/'node-genesis-dual-service/verify_live.py')
probe=load('archd_probe',P/'peer-grpc-independent-loopback/verify_independent.py')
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
def start(row,connections):
 p=subprocess.Popen([str(exe),'serve-archive',str(prefix),str(row['row']),row['root'],str(connections)],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
 try:
  lines=dual.Lines(p);line=lines.line(60)
  mt=re.fullmatch(r'READY 127\.0\.0\.1 (\d+) PID (\d+) ROW (\d+) ROOT ([0-9a-f]{64}) historicalOnly=true',line)
  assert mt and int(mt[2])==p.pid and int(mt[3])==row['row'] and mt[4]==row['root'],line
  port=int(mt[1]);check();assert dual.listening([port]);return p,lines,port
 except BaseException:
  probe.terminate(p);raise
def frames(b):
 i=0;vs=[]
 while i<len(b):
  assert len(b)-i>=5 and b[i]==0;n=int.from_bytes(b[i+1:i+5],'big');assert n<=65536 and i+5+n<=len(b)
  vs.append(b[i+5:i+5+n]);i+=n+5
 return vs
def query(port,label,req,status,answers,path='/blood.archive.v1.WalletArchive/Query'):
 inp=home/(label+'.request');hdr=home/(label+'.headers');out=home/(label+'.response')
 inp.write_bytes(b''.join(b'\0'+struct.pack('>I',len(x))+x for x in map(bytes.fromhex,req)))
 args=['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','20','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(inp),'--dump-header',str(hdr),'--output',str(out),f'http://127.0.0.1:{port}'+path]
 p=subprocess.Popen(args,env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  b,e=p.communicate(timeout=24);assert p.returncode==0 and not b and not e,(label,p.returncode,b,e)
 finally:
  if p.poll()is None:p.kill();p.wait(timeout=3)
 h=hdr.read_bytes();assert h.startswith(b'HTTP/2 200') and re.search(rb'(?im)^grpc-status:\s*'+str(status).encode()+rb'\r?$',h),(label,h)
 raw=out.read_bytes();vs=frames(raw);assert [x.hex()for x in vs]==answers,(label,len(vs),len(answers))
 derived=0;known_positive=0
 for v in vs:
  txt=subprocess.check_output([protoc,'--experimental_allow_proto3_optional',f'-I{H}','--decode=blood.archive.v1.ArchiveReply','archive_wallet.proto'],input=v).decode()
  assert 'historical_only: true' in txt and 'current_authority:'not in txt and 'current_balance_available:'not in txt and 'ownership_verified:'not in txt
  if 'hd_range {'in txt:
   assert 'watch_only: true'in txt and 'address_prefix: "kaspadev"'in txt and 'extended_public_key:'not in txt
   # The exact original complete single-script archival root is known;
   # derived public fixture addresses are truly absent. No falsely
   # positive matching HD funds and no fallback current balance.
   assert 'raw_sompi:'not in txt and 'outputs:'not in txt
   derived+=txt.count('entries {')
  else:
   assert 'balances {'in txt and 'raw_sompi:'in txt;known_positive+=1
 return dict(label=label,status=status,requests=len(req),responses=len(vs),wire_sha256=sha(raw),derived_addresses=derived,known_nonempty_direct_archival_controls=known_positive,client_pid=p.pid,path=path,official_protoc_decoded=True)
results=[]
for a in m['rows']:
 row=a['row'];check();assert dual.listening([]);command(provision,[prefix,row]);before=tree(archive)
 command(exe,['serve-archive',prefix,row,'00'*32,1],2);assert tree(archive)==before and dual.listening([])
 p=None
 try:
  p,lines,port=start(a,6);c=a['cases'];old=a['known_nonempty_control'];bad={x['name']:x for x in a['negative']};r=[]
  specs=[
   ('exact_hd_and_old_nonzero',[v['request']for v in c]+[old['request']],0,[v['response']for v in c]+[old['response']],'/blood.archive.v1.WalletArchive/Query'),
   ('wrong_root_before_bad_key',[bad['wrong_root_before_bad_key']['request']],9,[],'/blood.archive.v1.WalletArchive/Query'),
   ('invalid_key',[bad['invalid_key_checksum' if row==4996 else 'invalid_point']['request']],3,[],'/blood.archive.v1.WalletArchive/Query'),
   ('invalid_range',[bad['range_cap' if row==4996 else 'range_overflow']['request']],3,[],'/blood.archive.v1.WalletArchive/Query'),
   ('malformed_oneof',[bad['duplicate_oneof']['request']],3,[],'/blood.archive.v1.WalletArchive/Query'),
   ('current_path',[c[0]['request']],12,[],'/protowire.RPC/MessageStream')
  ]
  for i,(name,req,status,answers,path)in enumerate(specs,1):
   v=query(port,f'{row}-{name}',req,status,answers,path);assert v.pop('client_pid')!=p.pid;r.append(v)
   lines.exact(f'ARCHIVE CONNECTION {i} CLOSED PID {p.pid}',60)
   assert tree(archive)==before;check()
  lines.exact(f'ARCHIVE CLOSED PID {p.pid} historicalOnly=true',60);lines.end(probe)
  assert tree(archive)==before and dual.listening([])
  results.append(dict(row=row,root=a['root'],actual_original_archival_state=True,file_count=len(before),query_bytes_unchanged=True,streams=r))
 finally:
  if p:probe.terminate(p)
  check()
# Actual separate OS-process restart at same pinned original root, and
# the formerly active root cannot be substituted for the new original state.
a=m['rows'][-1];before=tree(archive);p=None
try:
 p,lines,port=start(a,1)
 c=a['cases'][-1];restart=query(port,'restart_range64',[c['request']],0,[c['response']]);restart.pop('client_pid')
 lines.exact(f'ARCHIVE CONNECTION 1 CLOSED PID {p.pid}',60);lines.exact(f'ARCHIVE CLOSED PID {p.pid} historicalOnly=true',60);lines.end(probe)
 assert tree(archive)==before and dual.listening([])
 old=m['rows'][0];command(exe,['serve-archive',prefix,old['row'],old['root'],1],2);assert tree(archive)==before
finally:
 if p:probe.terminate(p)
 check()
print(json.dumps(dict(native_executable_sha256=sha(exe.read_bytes()),actual_original_archive=results,same_root_separate_process_restart=restart,
    independent_http2_streams=sum(len(x['streams'])for x in results)+1,independent_exact_protobuf_replies=sum(y['responses']for x in results for y in x['streams'])+restart['responses'],
    exact_derived_address_lookups=sum(y['derived_addresses']for x in results for y in x['streams'])+restart['derived_addresses'],
    known_nonempty_direct_archival_controls=sum(y['known_nonempty_direct_archival_controls']for x in results for y in x['streams']),
    historical_only=True,current_balance_available=False,watch_only=True,ownership_verified=False,matching_nonzero_hd_balance=False,
    wrong_root_before_derivation=True,all_read_only_disk_bytes_unchanged=True,prior_current_rpc_path_unimplemented=True,no_external_routes=True,no_private_keys_or_signing=True),indent=2))

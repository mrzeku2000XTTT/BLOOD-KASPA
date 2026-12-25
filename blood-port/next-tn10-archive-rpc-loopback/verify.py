#!/usr/bin/env python3
"""Pinned archive cold open + native Blood / independent HTTP2 local RPC."""
import argparse,hashlib,json,os,re,runpy,selectors,shutil,struct,subprocess,sys,tempfile,time
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;PREV=P/'next-tn10-archive-rpc-recovery'
MAGIC=b'KBARPC01';ARCHIVE='/blood.lab.Archive/Read';CURRENT='/protowire.RPC/MessageStream'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):b=p.read_bytes();assert sha(b)==h,p;return b
def source_verify():
 for f in [H/'SOURCE-SHA256.txt',PREV/'SOURCE-SHA256.txt']:
  for row in f.read_text().splitlines():
   h,n=row.split('  ');pin(P/n,h)
 runpy.run_path(str(P/'peer-grpc-transport/verify_grpc.py'))['file_manifest']()
 runpy.run_path(str(PREV/'verify.py'))['verify_codec']()
def byteslit(s):return [bytes.fromhex(x)for x in re.findall(r'unhex\(b"([0-9a-f]*)"\)',s)]
def line(src,name):return next(x for x in src.splitlines()if x.startswith('fn '+name+'('))
def vectors(src):
 # Prior freeze independently verified all 68 exact source headers and
 # 198 original physical UTXOs. This caller independently frames those
 # prior helper bytes, never queries the tested server for expected values.
 ids=byteslit(line(src,'archive_records'))[::2];headers=byteslit(line(src,'headers_pb'));assert len(ids)==len(headers)==68
 utxos=[]
 for m in re.finditer(r'OutCase\{id:unhex\(b"([0-9a-f]+)"\),idx:(\d+),amount:\d+,daa:\d+,wire:unhex\(b"([0-9a-f]+)"\)',line(src,'utxo_cases')):
  utxos.append((bytes.fromhex(m[1]),int(m[2]),bytes.fromhex(m[3])))
 assert len(utxos)==198
 gen=byteslit(line(src,'generation_pin'))[0];point=ids[-1];hm=byteslit(line(src,'history_manifest'));root=hm[4];source=hm[0]
 index=byteslit(line(src,'expected_index'))[0];pair=byteslit(line(src,'expected_pair'))[0]
 assert source.hex()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 assert root.hex()=='1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1'
 assert point.hex()=='7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860'
 assert gen.hex()=='fdb91d07360dc939d1da645207e66776f4edaa66677cb25f2d29f5a8bde4fb60'
 scope=point+root+gen+index+pair+source;assert len(scope)==192
 def req(op,arg=b''):return MAGIC+bytes([op])+arg
 def res(op,status=0,payload=b''):return MAGIC+bytes([op,status,1,0,0])+scope+payload
 pairs=[(req(0),res(0,payload=b'Custom450 Devnet skip-PoW archive'))]
 for i in [0,1,5,12,20,31,45,67]:pairs.append((req(1,ids[i]+b'\0'),res(1,payload=headers[i])))
 pairs += [(req(1,ids[-1]+b'\1'),res(1,2)),(req(1,bytes(32)+b'\0'),res(1,1))]
 foreign=bytes.fromhex('f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370')
 pairs.append((req(1,foreign+b'\0'),res(1,1)))
 loc_cases={}
 for m in re.finditer(r'Case\{low:(\d+),high:(\d+),path:\[([0-9,]*)\]\}',line(src,'oracle_cases')):
  loc_cases[int(m[1]),int(m[2])]=[int(x)for x in m[3].split(',')if x]
 for lo,hi in [(0,67),(20,19),(67,67)]:
  p=loc_cases[lo,hi];pairs.append((req(2,ids[lo]+ids[hi]),res(2,3 if lo>hi else 0,b''if lo>hi else bytes([len(p)])+b''.join(ids[n]for n in p))))
 pairs.append((req(2,foreign+foreign),res(2,1)))
 for i in [0,1,20,42,98,99,145,197]:
  t,n,wire=utxos[i];pairs.append((req(3,t+struct.pack('<I',n)),res(3,payload=wire)))
 pairs.append((req(3,bytes(32)+b'\xff'*4),res(3,4)))
 assert len(pairs)==25
 current=list(zip(byteslit(line(src,'requests')),byteslit(line(src,'responses'))));assert len(current)==18
 malformed=byteslit(line(src,'malformed_requests'));assert len(malformed)==14
 denied=byteslit(line(src,'denied_submit'))[0]
 return dict(archive=pairs,current=current,malformed=malformed,denied=denied,custom_bad=[req(0,b'\0'),req(1,ids[-1]+b'\2'),req(2,ids[-1]),req(3,bytes(32)),req(4)])
def stage(d,root,a):
 prior=runpy.run_path(str(PREV/'verify.py'));src=prior['fixture'](a.source,a.upstream,root,d)
 v=vectors(src)
 names=['storage-codec','storage-value','utxo-state','utxo-persistence','utxo-commitment','storage-journal','pruning-utxo-import',
   'peer-block-body-transport/body','peer-block-body-transport/deps/transaction-codec','peer-block-body-transport/deps/merkle',
   'peer-block-body-transport/deps/peer-header/transport','peer-block-body-transport/deps/peer-header/deps/header-parser',
   'peer-message-stream/deps/grpc-record','pruning-trusted-data-transport','core-workspace/address']
 for n in names:
  p=d/n;p.mkdir(parents=True)
  for f in (P/n).glob('*.blood'):
   if not any(x in f.name for x in ['test','fixture','vector','oracle']):shutil.copyfile(f,p/f.name)
 for n,old,code in [('trusted-stage','next-tn10-trusted-history-staging','staging.blood'),('snapshot-stage','next-tn10-pruning-snapshot-staging','staging.blood'),('combined','next-tn10-atomic-pruning-stage-review','atomic.blood'),('durable','next-tn10-atomic-pruning-recovery','recovery.blood'),('index','next-tn10-archive-index-recovery','index.blood')]:
  p=d/n;p.mkdir();names.append(n)
  for f in ('package.blood',code):shutil.copyfile(P/old/f,p/f)
 p=d/'envelope';p.mkdir();names.append('envelope')
 (p/'package.blood').write_text('Package{name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
 shutil.copyfile(P/'peer-message-stream/stream/envelope.blood',p/'envelope.blood')
 p=d/'rpc';p.mkdir();names.append('rpc')
 for f in ('package.blood','codec.blood','wallet_inspect.blood','archive.blood'):shutil.copyfile(PREV/f,p/f)
 # Reuse only earlier exact archive fixture materialization helpers;
 # remove read test vectors from production binary.
 (p/'fixture.blood').write_text(src.split('fn oracle_cases()',1)[0]+(H/'fixture-bridge.blood.txt').read_text())
 p=d/'app';p.mkdir();names.append('app')
 for f in ('package.blood','entry.blood','adapter.blood'):shutil.copyfile(H/f,p/f)
 base=P/'peer-grpc-transport'
 shutil.copytree(base/'pkg',d/'pkg');shutil.copyfile(base/'LICENSE',d/'LICENSE')
 names += ['pkg/grpc','pkg/http','pkg/proto','pkg/schedule','pkg/tls','pkg/tls/io','pkg/verify']
 (d/'workspace.blood').write_text('Workspace{members:'+json.dumps(names)+',toolchain:"0.0.22"}\n');return v
def bridge_encode(v):
 out={}
 for k in ['archive','current']:out[k]=[(a.hex(),b.hex())for a,b in v[k]]
 for k in ['malformed','custom_bad']:out[k]=[x.hex()for x in v[k]]
 out['denied']=v['denied'].hex();return out
def bridge_decode(v):
 for k in ['archive','current']:v[k]=[(bytes.fromhex(a),bytes.fromhex(b))for a,b in v[k]]
 for k in ['malformed','custom_bad']:v[k]=[bytes.fromhex(x)for x in v[k]]
 v['denied']=bytes.fromhex(v['denied']);return v
def frame(b):return b'\0'+struct.pack('>I',len(b))+b
def snapshot(root):
 f=sorted(root.iterdir());assert len(f)==10 and all(x.is_file()and not x.is_symlink()for x in f)
 return {x.name:(x.stat().st_size,sha(x.read_bytes()))for x in f}
def ready(proc):
 deadline=time.monotonic()+60;buf=b''
 with selectors.DefaultSelector()as sel:
  sel.register(proc.stdout,selectors.EVENT_READ)
  while b'\n' not in buf:
   t=deadline-time.monotonic();assert t>0 and sel.select(t),('readiness deadline',proc.poll())
   b=os.read(proc.stdout.fileno(),1024)
   if not b:raise RuntimeError(f'recovery before readiness: {proc.poll()} {proc.stderr.read()}')
   buf+=b;assert len(buf)<=8192
 line,rest=buf.split(b'\n',1);m=re.fullmatch(rb'READY 127\.0\.0\.1 ([0-9]{1,5}) PID ([0-9]+)',line);assert m,line
 port,pid=map(int,m.groups());assert 1024<=port<=65535 and pid==proc.pid;return port,pid,rest
def inner(binary,outer,root,vfile,receipt):
 assert os.getpid()==1
 iso=runpy.run_path(str(P/'peer-rust-reference-loopback/isolation.py'));isolation,check=iso['activate'](outer)
 isoenv=iso['isolated_env'](receipt.parent/'fresh-home');root=Path(root);v=bridge_decode(json.loads(vfile.read_text()))
 check();setup=subprocess.run([str(binary),'prepare-archive',str(root)],env=isoenv,capture_output=True,timeout=90)
 assert setup.returncode==0 and setup.stdout==b'ARCHIVE PREPARED\n' and not setup.stderr,setup
 before=snapshot(root)
 old={}
 for row in (PREV/'VERIFICATION.txt').read_text().splitlines():
  if row.startswith('archive-'):
   f,z,h=row.split();old[f]=(int(z),h)
 assert before==old
 def refused(name,cmd,expected,out=None):
  check();f=snapshot(root);q=subprocess.run([str(binary),*cmd],env=isoenv,capture_output=True,timeout=90)
  assert q.returncode==expected and b'READY'not in q.stdout and snapshot(root)==f,(name,q)
  if out is not None:assert out in q.stderr,name
  return dict(mode=name,returncode=q.returncode,readiness=False,unchanged=True)
 def call(name,path,req,exp,status):
  check();assert snapshot(root)==before
  s=subprocess.Popen([str(binary),'server',str(root)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=isoenv,bufsize=0)
  try:
   port,pid,rest=ready(s);f=receipt.parent/(name+'.request');f.write_bytes(b''.join(map(frame,req)))
   out=receipt.parent/(name+'.response');hdr=receipt.parent/(name+'.headers')
   curl=['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','7','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(f),'--dump-header',str(hdr),'--output',str(out),f'http://127.0.0.1:{port}{path}']
   p=subprocess.Popen(curl,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=isoenv);co,ce=p.communicate(timeout=12);assert p.returncode==0 and not co and not ce and p.pid!=pid,(p.returncode,co,ce)
   h=hdr.read_bytes();ans=out.read_bytes();expected=b''.join(map(frame,exp))
   assert h.startswith(b'HTTP/2 200')and re.search(rb'(?im)^grpc-status:\s*'+str(status).encode()+rb'\r?$',h),h
   assert ans==expected,(name,len(ans),len(expected),sha(ans),sha(expected))
   so,se=s.communicate(timeout=12);assert s.returncode==0 and not se and rest+so==f'SERVER CLOSED PID {pid}\n'.encode(),(s.returncode,so,se)
   assert snapshot(root)==before;check()
   row=dict(mode=name,path=path,server_pid=pid,client_pid=p.pid,port=port,grpc_status=status,requests=len(req),replies=len(exp),bytes=len(ans),sha256=sha(ans),unchanged=True)
   print(row,flush=True);return row
  finally:
   if s.poll()is None:s.kill();s.wait()
 rows=[]
 a,b=zip(*v['archive']);rows.append(call('archive-25',ARCHIVE,a,b,0))
 a,b=zip(*v['current']);rows.append(call('current-18',CURRENT,a,b,0))
 for i,raw in enumerate(v['custom_bad']):rows.append(call(f'archive-malformed-{i}',ARCHIVE,[raw],[],3))
 rows.append(call('current-malformed',CURRENT,[v['malformed'][-1]],[],3))
 rows.append(call('current-deny-write',CURRENT,[v['denied']],[],12))
 rows.append(call('archive-on-official',CURRENT,[v['archive'][0][0]],[],3))
 rows.append(call('official-on-archive',ARCHIVE,[v['current'][0][0]],[],3))
 rows.append(call('wrong-path','/protowire.P2P/MessageStream',[v['archive'][0][0]],[],12))
 # 32 exact scope replies then bounded resource exhaustion.
 req,res=v['archive'][0];rows.append(call('archive-budget',ARCHIVE,[req]*33,[res]*32,8))
 neg=[refused('foreign-root',['server','/tmp/real-kaspa'],1,b'archive recovery refused'),refused('duplicate-preparation',['prepare-archive',str(root)],1)]
 for n in ['archive-chain-index.snap','archive-utxo.wal','archive-pair-active.wal']:
  f=root/n;old=f.read_bytes();f.write_bytes(old[:-1]);neg.append(refused('torn-'+n,['server',str(root)],1,b'archive recovery refused'));f.write_bytes(old)
  assert snapshot(root)==before
 # Verify actual separate process restart again after corrupt-copy controls.
 rows.append(call('archive-cold-repeat',ARCHIVE,[req],[res],0));check()
 result=dict(scope='actual cold-recovered original Custom450 Devnet skip-PoW archive only, no TN10 current authorization',isolation=isolation,network_reverified=True,exe_sha256=sha(binary.read_bytes()),exe_bytes=binary.stat().st_size,read_only_cases=rows,negative_startup=neg,files={k:list(v)for k,v in before.items()},native_client='/usr/bin/curl independent HTTP/2 and gRPC frames')
 receipt.write_text(json.dumps(result,indent=2)+'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path);p.add_argument('--upstream',type=Path);p.add_argument('--blood',default='blood');p.add_argument('--check-only',action='store_true');p.add_argument('--receipt',type=Path);p.add_argument('--inner',nargs=5);a=p.parse_args()
 if a.inner:
  b,o,r,v,rec=a.inner;inner(Path(b),o,r,Path(v),Path(rec));return
 assert a.source and a.upstream;source_verify()
 with tempfile.TemporaryDirectory(prefix='blood-archive-pair-',dir='/tmp')as root,tempfile.TemporaryDirectory(prefix='tn10-archive-rpc-loopback-')as tmp:
  d=Path(tmp);v=stage(d,root,a);env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  def run(*cmd):subprocess.run([a.blood,*cmd],cwd=d,env=env,check=True,timeout=600)
  run('check');run('lint','app');run('test','app','--engine','vm','-k','pure','--timeout','120')
  if a.check_only:return
  run('build','kaspa.archive_rpc_loopback.main','-o',str(d/'node'))
  # Native test count verified only through actual process in isolation;
  # no extra large native unit build of the same code.
  vfile=d/'vectors.json';vfile.write_text(json.dumps(bridge_encode(v)));r=d/'receipt.json'
  outer=os.readlink('/proc/self/ns/net')
  subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(H/'verify.py'),'--inner',str(d/'node'),outer,root,str(vfile),str(r)],env=env,check=True,timeout=1800)
  if a.receipt:shutil.copyfile(r,a.receipt)
  print('native archive RPC and current refusal isolated actual process suite passed',flush=True)
if __name__=='__main__':main()

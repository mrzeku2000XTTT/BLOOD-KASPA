"""Actual SIGKILL of native bounded current and archive pipe senders while
kernel output is full. Captures stay in memory; only hashes/lengths/actual
process outcomes written. Fresh exact replay and native complete receiver."""
import argparse,fcntl,hashlib,json,os,re,runpy,select,signal,struct,subprocess as S,termios,time
from pathlib import Path
CURRENT='/protowire.RPC/MessageStream';PREFIX='/blood.archive.v1.ChainArchive/MessageStream_'
def sha(b):return hashlib.sha256(b).hexdigest()
def fr(b):return struct.pack('>BI',0,len(b))+b
def body(pairs):return b''.join(fr(x)for x,_ in pairs)
def answer(pairs):return b''.join(fr(x)for _,x in pairs)
def packet(data):return len(data).to_bytes(4,'big')+data
def complete_response(pairs):
 data=answer(pairs);return struct.pack('>BI',0,len(data))+data
def unread(fd):return struct.unpack('i',fcntl.ioctl(fd,termios.FIONREAD,struct.pack('i',0)))[0]
def inner_prefix(raw):
 # Count independently framed complete inner records already present in
 # the truncated captured prefix. The receiver must expose NONE of them.
 p=5;count=0
 while len(raw)-p>=5:
  flag,n=struct.unpack_from('>BI',raw,p)
  if flag or n>4096 or p+5+n>len(raw):break
  count+=1;p+=5+n
 return count
def run(exe,receiver,writer,base,root,rust,prior,query,rpc,dispatch,outer):
 assert os.readlink('/proc/self/ns/net')!=outer
 oracle=runpy.run_path(str(rpc/'verify_rpc.py'))['oracle']
 original,proto,roundtrip,block_case,chain_case,error=oracle(root,rust,prior,query)
 f=root/'node-rpc-genesis-parity/FIXTURES.json'
 p=next(x for x in (dispatch/'CURRENT-SOURCE-SHA256.txt').read_text().splitlines() if x.endswith('node-rpc-genesis-parity/FIXTURES.json'))
 raw=f.read_bytes();assert sha(raw)==p.split()[0]
 rows=json.loads(raw)['pairs'];parity=[(bytes.fromhex(x['request']),bytes.fromhex(x['response'])) for x in rows]
 assert len(parity)==14
 coinbase=next(x for x in rows if x['name']=='genesis_coinbase')
 txt=roundtrip(bytes.fromhex(coinbase['response']));assert re.search(r'^id:\s*9\s*$',txt,re.M)
 gid='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
 def real_genesis(n):
  req=proto('KaspadRequest',f'id: {n} getBlockRequest {{ hash: "{gid}" includeTransactions:true }}')
  res=proto('KaspadResponse',re.sub(r'^id:\s*9\s*$',f'id: {n}',txt,flags=re.M))
  return req,res
 assert real_genesis(9)==(bytes.fromhex(coinbase['request']),bytes.fromhex(coinbase['response']))
 base.mkdir();files=['qualified.idx','active.cp','active.wal']
 checks=[];procs=[];native_calls=0;sender_calls=0;receiver_calls=0;actual_kills=0;replayed_messages=0
 def snap():return {n:(base/n).read_bytes() for n in files if (base/n).exists()}
 def write(mode):
  nonlocal native_calls
  p=S.run([str(writer),mode],cwd=base,capture_output=True,timeout=120);native_calls+=1
  assert p.returncode==0 and p.stdout==b'OK_PRIVATE_WRITER\n' and not p.stderr,(mode,p.returncode,p.stdout,p.stderr)
  checks.append(dict(case='separate fixture writer '+mode,files={n:sha(v)for n,v in snap().items()}))
 def launch(path):
  nonlocal native_calls,sender_calls
  p=S.Popen([str(exe),path],cwd=base,stdin=S.PIPE,stdout=S.PIPE,stderr=S.PIPE,bufsize=0)
  native_calls+=1;sender_calls+=1;procs.append(p)
  for stream in (p.stdin,p.stdout):
   fcntl.fcntl(stream.fileno(),fcntl.F_SETPIPE_SZ,4096)
   assert fcntl.fcntl(stream.fileno(),fcntl.F_GETPIPE_SZ)==4096
  return p
 def put(p,data):
  fd=p.stdin.fileno();at=0
  while at<len(data):
   _,w,_=select.select([], [fd], [], 40);assert w,'input blocked'
   n=os.write(fd,data[at:]);assert n>0;at+=n
 def get_exact(p,n):
  out=b'';fd=p.stdout.fileno();deadline=time.monotonic()+60
  while len(out)<n:
   rem=deadline-time.monotonic();assert rem>0,'response timeout'
   ready,_,_=select.select([fd],[],[],rem);assert ready,'response timeout'
   part=os.read(fd,n-len(out));assert part,(p.poll(),out[:20]);out+=part
  return out
 def get_frame(p):
  head=get_exact(p,5);code,n=struct.unpack('>BI',head);assert code<=2 and n<=65616
  return head+(get_exact(p,n) if n else b'')
 def receive(name,raw,code,err=b'',expected=b''):
  nonlocal native_calls,receiver_calls
  before=snap();p=S.run([str(receiver)],input=raw,cwd=base,capture_output=True,timeout=60)
  native_calls+=1;receiver_calls+=1;assert snap()==before
  assert p.returncode==code and p.stdout==expected and p.stderr==err,(name,p.returncode,p.stdout[:30],p.stderr)
  checks.append(dict(case=name,receiver_returncode=code,input_bytes=len(raw),input_sha=sha(raw),emitted_bytes=len(p.stdout),emitted_sha=sha(p.stdout),files_unchanged=True))
 def cancel(name,path,pairs,queued):
  nonlocal actual_kills
  before=snap();p=launch(path);expected=complete_response(pairs);pending=packet(body(queued))
  assert len(expected)>4096 and len(packet(body(pairs))+pending)<4096
  put(p,packet(body(pairs))+pending)
  until=time.monotonic()+50
  while unread(p.stdout.fileno())!=4096:
   assert time.monotonic()<until and p.poll() is None,name
   time.sleep(.005)
  assert unread(p.stdin.fileno())==len(pending)
  time.sleep(.18)
  assert p.poll() is None and unread(p.stdout.fileno())==4096 and unread(p.stdin.fileno())==len(pending)
  pid=p.pid;p.kill();p.stdin.close();p.stdin=None
  out,stderr=p.communicate(timeout=30)
  assert p.returncode==-signal.SIGKILL and not stderr and out==expected[:4096] and len(out)==4096
  count=inner_prefix(out);assert count>=1 and count<len(pairs)
  assert snap()==before;actual_kills+=1
  checks.append(dict(case=name,pid=pid,signal=p.returncode,kernel_pipe_capacity=4096,queued_input_unread=len(pending),hold_ms=180,
    partial_response_bytes=len(out),complete_inner_records_already_present=count,expected_full_response_bytes=len(expected),partial_sha=sha(out),full_expected_sha=sha(expected),files_unchanged=True))
  # Native client must reject even physically valid inner messages if the
  # containing success frame is incomplete. No raw capture written.
  receive(name+' native receiver drops entire partial outer frame',out,3,b'incomplete response\n')
  return expected
 def end(p):
  p.stdin.close();p.stdin=None
  out,err=p.communicate(timeout=40);assert p.returncode==0 and not out and not err,(p.returncode,out[:20],err)
 def replay(name,path,pairs,queued,expected):
  nonlocal replayed_messages
  before=snap();p=launch(path);put(p,packet(body(pairs))+packet(body(queued)))
  full=get_frame(p);following=get_frame(p)
  assert full==expected==complete_response(pairs) and following==complete_response(queued)
  for _,b in pairs+queued:roundtrip(b)
  replayed_messages+=len(pairs)+len(queued)
  receive(name+' native receiver exact complete replay',full,0,expected=answer(pairs))
  receive(name+' native receiver exact queued read',following,0,expected=answer(queued))
  assert snap()==before
  checks.append(dict(case=name,pid=p.pid,replayed_messages=len(pairs)+len(queued),replayed_full_sha=sha(full),queued_sha=sha(following),files_unchanged=True))
  return p
 def status(name,p,pairs,code):
  before=snap();put(p,packet(body(pairs)));out=get_frame(p)
  assert out==struct.pack('>BI',code,0)
  receive(name+' native status-only receiver',out,code,b'refused malformed batch\n' if code==1 else b'refused unsupported batch\n')
  assert snap()==before
 try:
  # Independent current owner: 16 original authenticated TN10 genesis
  # body responses (same exact body, unique official request IDs).
  current=[real_genesis(1000+i)for i in range(16)]
  expected=cancel('current route: actual mid-response SIGKILL',CURRENT,current,parity)
  c=replay('fresh current genesis replay and parity',CURRENT,current,parity,expected)
  denied=(proto('KaspadRequest','id:2000 submitBlockRequest {}'),None)
  status('current late malformed duplicate batch',c,[current[0],current[0]],1)
  status('current late forbidden write batch',c,[current[0],denied],2)
  # Still-current route receives original exact parity after archive state
  # changes; no current archive authority can be inferred from local replay.
  write('init');write('advance')
  hi=original['generations'][1]['view']['readIdentity'];lo=original['generations'][2]['view']['readIdentity']
  before=snap();put(c,packet(body(parity)));resp=get_frame(c);assert resp==complete_response(parity) and snap()==before
  receive('current parity after archive initialization',resp,0,expected=answer(parity))
  archive=[block_case(3000+n,222 if n%2==0 else 221) for n in range(16)]
  queued=[chain_case(3100,221,222)]
  expected2=cancel('archival route: actual mid-response SIGKILL',PREFIX+hi,archive,queued)
  a=replay('fresh exact same historical identity replay',PREFIX+hi,archive,queued,expected2)
  status('archive late malformed duplicate batch',a,[archive[0],archive[0]],1)
  status('archive late forbidden write batch',a,[archive[0],denied],2)
  # Actual captured response bytes can never be mistaken for one complete
  # response with extra data or a corrupted status/payload framing.
  receive('complete response plus trailing byte refuses',expected2+b'\x00',4,b'invalid response\n')
  receive('unsupported status with payload refuses',b'\x02\x00\x00\x00\x01\x07',4,b'invalid response\n')
  receive('status-only response plus trailing byte refuses',b'\x01\x00\x00\x00\x00\x07',4,b'invalid response\n')
  bad=bytearray(expected2);bad[5]=1
  receive('whole outer response with compressed inner record refuses',bytes(bad),4,b'invalid response\n')
  # Sequential original equal-root sibling movement invalidates old
  # archival session, without affecting still-running current pipe.
  write('sibling')
  status('old open archival read identity refuses sibling',a,queued,2);end(a)
  before=snap();p=S.run([str(exe),PREFIX+hi],input=packet(body(archive)),cwd=base,capture_output=True,timeout=60)
  native_calls+=1;sender_calls+=1
  assert p.returncode==2 and not p.stdout and p.stderr==b'stale archive identity\n' and snap()==before
  checks.append(dict(case='fresh stale archive route refuses before output',files_unchanged=True))
  n=launch(PREFIX+lo);new=[block_case(3000,222),chain_case(3100,222,221)]
  before=snap();put(n,packet(body(new)));r=get_frame(n);assert r==complete_response(new)
  receive('new read identity exact original sibling responses',r,0,expected=answer(new));assert snap()==before;end(n)
  current_unknown=(block_case(3200,221)[0],error(3200,'getBlockResponse','No authenticated local block'))
  before=snap();put(c,packet(body(parity+[current_unknown])));r=get_frame(c);assert r==complete_response(parity+[current_unknown])
  receive('same current pipe parity and unavailable archived sibling',r,0,expected=answer(parity+[current_unknown]));assert snap()==before;end(c)
 finally:
  for p in procs:
   if p.poll() is None:p.kill();p.communicate(timeout=10)
 return dict(scope='actual process cancellation of existing local pipe sender; bounded complete response receiver; no network or current authority',
  actual_native_processes=native_calls,sender_processes=sender_calls,receiver_processes=receiver_calls,fixture_writer_processes=3,actual_SIGKILL=actual_kills,
  exact_fresh_replayed_inner_messages=replayed_messages,read_only_disk_mutations=0,raw_captures_published=False,checks=checks)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for a in ('exe','receiver','writer','out','blood-port','rust','prior','query','rpc','dispatch'):p.add_argument('--'+a,type=Path,required=True)
 p.add_argument('--outer',required=True);a=p.parse_args()
 r=run(*(getattr(a,n).resolve() for n in ('exe','receiver','writer','out','blood_port','rust','prior','query','rpc','dispatch')),a.outer)
 (a.out.parent/'cancel-receipt.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
 print('PASS',r['actual_native_processes'],'native processes',r['actual_SIGKILL'],'actual SIGKILLs',r['exact_fresh_replayed_inner_messages'],'exact fresh replay inner messages')

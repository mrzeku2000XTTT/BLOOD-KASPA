"""Actual native persistent private pipes, controlled kernel backpressure,
strict complete-batch output and same-process explicit read-only retry.
The inner messages are the existing official gRPC record/protobuf bytes."""
from pathlib import Path
import argparse,fcntl,hashlib,json,os,runpy,select,struct,subprocess as S,termios,time
def sha(b):return hashlib.sha256(b).hexdigest()
def fr(b):return struct.pack('>BI',0,len(b))+b
def batch(pairs):return b''.join(fr(a)for a,_ in pairs)
def answer(pairs):return b''.join(fr(b)for _,b in pairs)
def packet(data):return len(data).to_bytes(4,'big')+data
def readable(fd):return struct.unpack('i',fcntl.ioctl(fd,termios.FIONREAD,struct.pack('i',0)))[0]
CAP=16*(4096+5)
CURRENT='/protowire.RPC/MessageStream';PREFIX='/blood.archive.v1.ChainArchive/MessageStream_'
def run(exe,writer,base,root,rust,prior,query,rpc,dispatch,outer):
 assert os.readlink('/proc/self/ns/net')!=outer
 oracle=runpy.run_path(str(rpc/'verify_rpc.py'))['oracle'];original,proto,roundtrip,block_case,chain_case,error=oracle(root,rust,prior,query)
 src=root/'node-rpc-genesis-parity/FIXTURES.json'
 row=next(x for x in (dispatch/'CURRENT-SOURCE-SHA256.txt').read_text().splitlines() if x.endswith('node-rpc-genesis-parity/FIXTURES.json'))
 raw=src.read_bytes();assert sha(raw)==row.split()[0]
 current_pairs=[(bytes.fromhex(x['request']),bytes.fromhex(x['response'])) for x in json.loads(raw)['pairs']]
 assert len(current_pairs)==14
 base.mkdir();files=['qualified.idx','active.cp','active.wal'];checks=[];procs=[];native_calls=0;success_batches=0;refusal_batches=0;messages=0;backpressure=[]
 def snap():return {n:(base/n).read_bytes() for n in files if (base/n).exists()}
 def write(mode):
  nonlocal native_calls
  p=S.run([str(writer),mode],cwd=base,capture_output=True,timeout=120);native_calls+=1
  assert p.returncode==0 and p.stdout==b'OK_PRIVATE_WRITER\n' and not p.stderr,(mode,p.returncode,p.stdout,p.stderr)
  checks.append(dict(case='separate fixture writer '+mode,files={n:sha(v)for n,v in snap().items()}))
 def launch(path):
  nonlocal native_calls
  p=S.Popen([str(exe),path],cwd=base,stdin=S.PIPE,stdout=S.PIPE,stderr=S.PIPE,bufsize=0)
  native_calls+=1;procs.append(p)
  for stream in (p.stdin,p.stdout):
   fcntl.fcntl(stream.fileno(),fcntl.F_SETPIPE_SZ,4096)
   assert fcntl.fcntl(stream.fileno(),fcntl.F_GETPIPE_SZ)==4096
  return p
 def put(p,data):
  fd=p.stdin.fileno();at=0
  while at<len(data):
   _,ready,_=select.select([], [fd], [], 40);assert ready,'input blocked'
   n=os.write(fd,data[at:]);assert n>0;at+=n
 def get_exact(p,n):
  out=b'';fd=p.stdout.fileno();deadline=time.monotonic()+60
  while len(out)<n:
   rem=deadline-time.monotonic();assert rem>0,'response timeout'
   ready,_,_=select.select([fd],[],[],rem);assert ready,'response timeout'
   chunk=os.read(fd,n-len(out));assert chunk,(p.poll(),out[:20])
   out+=chunk
  return out
 def get(p):
  h=get_exact(p,5);code,n=struct.unpack('>BI',h);assert code in (0,1,2)
  assert 0<=n<=CAP and ((code==0 and n>0) or (code!=0 and n==0))
  return code,get_exact(p,n) if n else b''
 def record(name,p,pairs,status=0,before=None,already_sent=False):
  nonlocal success_batches,refusal_batches,messages
  if before is None:before=snap()
  data=batch(pairs)
  if not already_sent:put(p,packet(data))
  code,out=get(p);assert code==status,(name,code,status,sha(out))
  assert snap()==before,(name,'mutated files')
  if status==0:
   assert out==answer(pairs),(name,sha(out),sha(answer(pairs)))
   for _,b in pairs:roundtrip(b)
   messages+=len(pairs);success_batches+=1
  else:
   assert out==b'';refusal_batches+=1
  checks.append(dict(case=name,pid=p.pid,status=code,request_sha=sha(data),response_sha=sha(out),response_bytes=len(out),official_messages=len(pairs) if status==0 else 0,files_unchanged=True))
 def end(p,code=0,err=b'',remaining=b''):
  p.stdin.close();p.stdin=None
  out,stderr=p.communicate(timeout=40)
  assert p.returncode==code and out==remaining and stderr==err,(p.pid,p.returncode,out[:40],stderr)
 def no_output(p,seconds=.15):
  assert not select.select([p.stdout.fileno()],[],[],seconds)[0], 'premature response'
 def wait_full(p):
  until=time.monotonic()+50;outfd=p.stdout.fileno()
  while time.monotonic()<until:
   assert p.poll() is None
   if readable(outfd)==4096:return
   time.sleep(.005)
  raise TimeoutError('kernel stdout pipe never filled')
 try:
  # One actual current process lives through every archive fixture change.
  c=launch(CURRENT);record('original current parity before archive',c,current_pairs)
  denied=(proto('KaspadRequest','id: 900 submitBlockRequest {}'),None)
  record('current late unsupported batch status only',c,[current_pairs[0],denied],2)
  record('current retry identical full parity batch, same process',c,current_pairs)
  write('init');write('advance')
  # Current route ignores newly persisted Custom450 data.
  custom=(block_case(2600,222)[0],error(2600,'getBlockResponse','No authenticated local block'))
  record('current archive body refusal with original parity unchanged',c,current_pairs+[custom])
  hi=original['generations'][1]['view']['readIdentity'];lo=original['generations'][2]['view']['readIdentity']
  a=launch(PREFIX+hi)
  first=[block_case(1000+n,222 if n%2==0 else 221)for n in range(16)]
  second=[chain_case(1100,221,222)]
  exact=answer(first);assert len(exact)>8*4096 and all(len(b)<=4096 for _,b in first)
  # Send split outer length + split inner first gRPC header. Neither an
  # incomplete length nor a partial inner body may yield response bytes.
  req=packet(batch(first));before=snap()
  put(a,req[:2]);no_output(a);put(a,req[2:9]);no_output(a)
  # Complete first batch plus queue next complete batch in same stdin pipe.
  pending=packet(batch(second));put(a,req[9:]+pending)
  wait_full(a)
  in_fd=a.stdin.fileno();out_fd=a.stdout.fileno()
  # Kernel proves child has not consumed any next-batch byte while blocked
  # by the full 4096-byte pipe. No scheduling-only inference: exact bytes.
  seen=readable(in_fd);assert seen==len(pending),(seen,len(pending))
  time.sleep(.18)
  assert a.poll() is None and readable(in_fd)==len(pending) and readable(out_fd)==4096
  backpressure.append(dict(pid=a.pid,kernel_stdout_capacity=4096,kernel_stdout_unread=4096,
      exact_pending_next_batch_bytes=len(pending),kernel_stdin_unread_after_hold=readable(in_fd),hold_ms=180,response_bytes=len(exact)))
  record('archive 16 actual full replies drains after kernel backpressure',a,first,before=before,already_sent=True)
  record('queued next scoped chain response after full drain',a,second,before=before,already_sent=True)
  assert not select.select([out_fd],[],[],.12)[0], 'extra unsolicited output'
  valid=[block_case(1200,222),chain_case(1201,221,222)]
  record('late forbidden archive batch returns status without partial block',a,[valid[0],denied],2)
  record('explicit same-process exact retry after forbidden batch',a,valid)
  record('same-ID duplicate batch rejected status only',a,[valid[0],valid[0]],1)
  record('same-process retry reuses original request IDs',a,valid)
  large=[chain_case(1300,0,222)];assert len(large[0][1])>4096
  record('existing 4096-byte per-response limit status only',a,large,1)
  record('valid bounded retry after response cap refusal',a,valid)
  # Sequential mutation while child waits for a new batch. This is not a
  # concurrent writer test. Equal root cannot preserve stale read identity.
  write('sibling')
  record('old open archive pipe session refuses sibling generation',a,valid,2)
  record('stale pipe retry still refuses without fallback',a,valid,2)
  end(a)
  new=launch(PREFIX+lo)
  record('new scoped process exact sibling archive reads',new,[block_case(1200,222),chain_case(1201,222,221)])
  end(new)
  custom=(block_case(2601,221)[0],error(2601,'getBlockResponse','No authenticated local block'))
  record('same original current process still unsynced after sibling',c,current_pairs+[custom])
  end(c)
  # No valid batch emitted from an incomplete final outer header/body.
  p=launch(CURRENT);before=snap();put(p,b'\x00\x00');end(p,2,b'truncated or invalid batch\n');assert snap()==before
  checks.append(dict(case='incomplete length EOF refused with no bytes',files_unchanged=True))
  p=launch(CURRENT);before=snap();q=packet(batch([current_pairs[0]]));put(p,q[:-1]);no_output(p);end(p,2,b'truncated or invalid batch\n');assert snap()==before
  checks.append(dict(case='incomplete payload EOF refused with no bytes',files_unchanged=True))
  p=launch(CURRENT);before=snap();put(p,(CAP+1).to_bytes(4,'big'));end(p,2,b'truncated or invalid batch\n');assert snap()==before
  checks.append(dict(case='oversize batch length refused before payload allocation',files_unchanged=True))
  # Actual process lifecycle bounded independently of individual batches.
  p=launch(CURRENT);single=[current_pairs[0]]
  for i in range(32):record('bounded current batch '+str(i+1),p,single)
  before=snap();put(p,packet(batch(single)));p.stdin.close();p.stdin=None
  out,err=p.communicate(timeout=40);assert p.returncode==2 and not out and err==b'truncated or invalid batch\n';assert snap()==before
  checks.append(dict(case='33rd outer batch refuses without extra response',files_unchanged=True))
 finally:
  for p in procs:
   if p.poll() is None:p.kill();p.communicate(timeout=10)
 return dict(scope='local native persistent pipe batch transport; no network listener or current authority',actual_native_processes=native_calls,
   actual_persistent_pipe_processes=len(procs),successful_batches=success_batches,refused_status_only_batches=refusal_batches,
   exact_official_inner_response_messages=messages,backpressure=backpressure,original_per_response_limit=4096,original_inner_call_limit=16,
   outer_batch_limit=32,outer_bytes_limit=CAP,read_only_disk_mutations=0,all_refused_payload_lengths_zero=True,checks=checks)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for a in ('exe','writer','out','blood-port','rust','prior','query','rpc','dispatch'):p.add_argument('--'+a,type=Path,required=True)
 p.add_argument('--outer',required=True);a=p.parse_args()
 r=run(*(getattr(a,n).resolve() for n in ('exe','writer','out','blood_port','rust','prior','query','rpc','dispatch')),a.outer)
 (a.out.parent/'pipe-receipt.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
 print('PASS',r['actual_native_processes'],'processes',r['successful_batches'],'successful',r['refused_status_only_batches'],'status-only refusals',r['exact_official_inner_response_messages'],'exact official messages',r['backpressure'])

"""Native opt-in proof transport adversarial QA, exclusively synthetic lo alias.

A nonzero exit alone is not a pass. The harness requires explicit refusal,
observed socket/request counts, bounded elapsed time, exact namespace
confinement, and unchanged candidate/storage hashes.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,re,selectors,select,shutil,socket,struct,subprocess,time
import isolation as iso
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def packets():
 row=Path('/proc/net/dev').read_text().splitlines()[2].split(':')[1].split()
 return tuple(map(int,(row[0],row[1],row[8],row[9])))
def listener(host):
 s=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
 s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
 s.bind((host,iso.PORT));s.listen(8);s.setblocking(False);return s
def allowlist(hosts,magic=b'KBTPAL01'):
 return magic+struct.pack('<H',len(hosts))+b''.join(socket.inet_aton(h)+struct.pack('<H',iso.PORT)for h in hosts)
def h2frame(typ,flags,stream,payload=b''):
 return len(payload).to_bytes(3,'big')+bytes([typ,flags])+stream.to_bytes(4,'big')+payload
def raw_refusal(proc,ls,declared_size,expected_error=b"Opt-in proof transport refused:",stdout_label=False):
 t0=time.monotonic();rx=bytearray();processed=bytearray();sent=False;preface=False;settings=False;count=0;st=None;conn=None
 try:
  ready=select.select([ls],[],[],5)[0]
  assert ready,'native client did not connect to fixture alias'
  conn,remote=ls.accept();connected_at=time.monotonic();count=1;conn.setblocking(False)
  assert remote[0]=='127.0.0.1' or remote[0]==iso.HOST
  while proc.poll()is None and time.monotonic()-t0<23.5:
   if conn in select.select([conn],[],[],0.05)[0]:
    try:b=conn.recv(65536)
    except BlockingIOError:continue
    if not b:break
    rx.extend(b);processed.extend(b)
    assert len(rx)<=65536,'unexpected outbound data before Version authentication'
    if declared_size is None:continue
    if not preface and len(processed)>=24:
     assert processed[:24]==b'PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n'
     del processed[:24];preface=True
     conn.setblocking(True);conn.sendall(h2frame(4,0,0));conn.setblocking(False)
    if preface:
     while len(processed)>=9:
      n=int.from_bytes(processed[:3],'big')
      if len(processed)<9+n:break
      typ,flags=processed[3],processed[4]
      stream=int.from_bytes(processed[5:9],'big')&0x7fffffff
      del processed[:9+n]
      if typ==4 and flags&1==0 and not settings:
       conn.setblocking(True);conn.sendall(h2frame(4,1,0));conn.setblocking(False);settings=True
      if typ==1 and stream and not sent:
       # Correct H2 :status/content-type headers but no peer identity at all.
       # A 5-byte gRPC record header declares 1 MiB + 1; no payload follows.
       headers=b'\x88\x00\x0ccontent-type\x10application/grpc'
       oversize=b'\0'+declared_size.to_bytes(4,'big')
       conn.setblocking(True);conn.sendall(h2frame(1,4,stream,headers)+h2frame(0,0,stream,oversize));conn.setblocking(False)
       sent=True
   if ls in select.select([ls],[],[],0)[0]:
    retry,_=ls.accept();retry.close();raise AssertionError('automatic reconnect occurred')
  out,err=proc.communicate(timeout=max(0.5,24.0-(time.monotonic()-t0)))
  elapsed=time.monotonic()-t0;connected_elapsed=time.monotonic()-connected_at
  assert connected_elapsed<21.0,'deadline exceeded 20s transport limit plus 1s scheduling allowance'
  assert proc.returncode==2 and not any(l.startswith(b'{')for l in out.splitlines()),(out,err)
  assert expected_error in (out if stdout_label else err),(out,err)
  assert b'\0\0\0\0\x06\x82\x03\x00\xb0\x06\x47' not in rx,'outbound proof method before Version authentication'
  assert count==1 and elapsed<=24.1 and not select.select([ls],[],[],0)[0]
  if declared_size==1048577:
   assert (out if stdout_label else err).rstrip().endswith(b'Handshake'),(out,err)
   assert sent,'H2 oversize prefix was not sent'
   assert elapsed<8,'waited for impossible oversized gRPC payload instead of rejecting declared size'
  else:
   if declared_size is not None:
    assert sent,"under-cap control gRPC declaration not sent"
    assert (out if stdout_label else err).rstrip().endswith(b'Timeout'),(out,err)
   assert elapsed<=23.5
  return {'connections':count,'proof_request_frame_absent':True,'bytes_received_from_client':len(rx),'client_bytes_sha256':sha(rx),'grpc_record_declaration_sent':sent,'declared_record_size':declared_size,'elapsed_ms':round(elapsed*1000),'connected_elapsed_ms':round(connected_elapsed*1000),'stderr':err.decode(),'stdout':out.decode(),'exit':proc.returncode}
 finally:
  if conn:conn.close()
  if proc.poll()is None:proc.terminate();proc.wait(timeout=5)
def run(a):
 source=a.source;P=H.parent
 prior=load('prior_loopback_qa',P/'next-tn10-loopback-authority-regression/verify.py')
 isolation=iso.activate(a.outer)
 old=a.old;latest=a.latest;old_tree=prior.tree(old);latest_tree=prior.tree(latest)
 assert len(old_tree)==29 and len(latest_tree)==70
 manifest=json.loads((P/'tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 g1,g7=manifest['generations'][1],manifest['generations'][7]
 look,target=manifest['reference_pin'],manifest['target_id']
 assert (old/'node-sync-active').read_bytes()[8:40].hex()==g1['generation']
 assert (latest/'node-sync-active').read_bytes()[8:40].hex()==g7['generation']
 roster=latest/'split/consumer/expanded24.roster';rp=manifest['files'][roster.name]['sha256'];assert sha(roster.read_bytes())==rp
 oracle=json.loads((P/'tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0];declared=oracle['declared_pruning']
 capfile=P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json';assert sha(capfile.read_bytes())=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
 gen=json.loads(capfile.read_text())['configured_genesis'];assert declared!=gen
 a.work.mkdir();run=prior.copy(latest,a.work/'test-state')
 baseline=prior.tree(run)
 def f(z):return 'blockLocatorHashes {bytes:"'+''.join(chr(92)+'%03o'%b for b in bytes.fromhex(z))+'"}'
 loc=subprocess.check_output([a.protoc,'-I'+str(source/'protocol/p2p/proto'),'--encode=protowire.KaspadMessage','messages.proto'],input=('ibdChainBlockLocator {'+f(target)+f(declared)+'}').encode())
 locator=a.work/'locator.pbuf';locator.write_bytes(loc);lp=sha(loc)
 good=allowlist([iso.HOST]);allow=a.work/'allowlist.bin';allow.write_bytes(good);ap=sha(good)
 bad=a.work/'bad-allowlist.bin';bad.write_bytes(allowlist([iso.HOST],b'KBTPAL02'))
 private=a.work/'private-allowlist.bin';private.write_bytes(allowlist(['127.0.0.1']))
 rebound=a.work/'rebound-allowlist.bin';rebound.write_bytes(allowlist(['11.4.5.7']))
 approved='--approve-one-proof-request'
 cmd=[str(a.client),'--offline-acquire',str(run/'node'),str(roster),rp,'public-proof-once',look,str(locator),lp,str(allow),ap,iso.HOST,str(iso.PORT),'reference-genesis-diagnostic',approved]
 results=[]
 def verify_state(expected=baseline):
  assert prior.tree(run)==expected and prior.tree(old)==old_tree and prior.tree(latest)==latest_tree
  assert {str(p.relative_to(run)) for p in run.rglob('*')}==set(expected),'unexpected state-file or directory write'
  assert sha(roster.read_bytes())==rp and sha(locator.read_bytes())==lp and sha(allow.read_bytes())==ap
  iso.check(a.outer)
 def preflight(name,mutate,expected,*,stale=False):
  verify_state()
  case=cmd.copy();mutate(case)
  if stale:prior.replace(run,{'node-sync-active':(old/'node-sync-active').read_bytes()})
  expected_tree=prior.tree(run)
  with listener(iso.HOST)as pub,listener('127.0.0.1')as loop:
   start=packets();t0=time.monotonic()
   p=subprocess.run(case,cwd=run,env=iso.environment(a.work/'preflight-home'),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=24)
   elapsed=time.monotonic()-t0
   end=packets()
   assert not select.select([pub,loop],[],[],0)[0],(name,'actual connection attempt')
   assert start==end,(name,'loopback packet activity before refusal',start,end)
  assert p.returncode==2 and expected in p.stderr.decode()and not any(l.startswith(b'{')for l in p.stdout.splitlines()),(name,p.returncode,p.stdout,p.stderr)
  verify_state(expected_tree)
  if stale:prior.replace(run,prior.marker_snapshot(latest))
  verify_state()
  results.append({'case':name,'phase':'pre-socket','exit':p.returncode,'stderr':p.stderr.decode(),'connections':0,'loopback_packet_and_byte_counts_unchanged':True,'elapsed_ms':round(elapsed*1000)})
  print('PASS',name,'zero packets/connections',flush=True)
 def setarg(i,val):return lambda c:c.__setitem__(i,str(val))
 def replaceargs(parts):return lambda c:[c.__setitem__(i,str(v))for i,v in parts.items()]
 preflight('missing-explicit-opt-in',lambda c:c.pop(),'Expected public-proof-once')
 preflight('extra-cli-argument',lambda c:c.append('unrequested-method'),'Expected public-proof-once')
 preflight('incorrect-opt-in',setarg(14,'--yes'),'Explicit one-proof operator opt-in required')
 preflight('explicit-replay-fixture-mode-refused',setarg(13,'fixture-genesis-diagnostic'),'Only explicit pinned reference profile allowed')
 preflight('wrong-network-mode-refused',setarg(13,'kaspa-testnet-14'),'Only explicit pinned reference profile allowed')
 preflight('hostname-refused',setarg(11,'n-testnet-10.kaspa.ws'),'Explicit endpoint policy refused')
 preflight('ipv6-mapped-refused',setarg(11,'::ffff:11.4.5.6'),'Explicit endpoint policy refused')
 preflight('noncanonical-ip-refused',setarg(11,'011.4.5.6'),'Explicit endpoint policy refused')
 preflight('loopback-refused',setarg(11,'127.0.0.1'),'Explicit endpoint policy refused')
 preflight('link-local-refused',setarg(11,'169.254.169.254'),'Explicit endpoint policy refused')
 preflight('different-rebound-ip-refused',setarg(11,'11.4.5.7'),'Explicit endpoint policy refused')
 preflight('wrong-p2p-port-refused',setarg(12,'16210'),'Explicit endpoint policy refused')
 preflight('mainnet-port-refused',setarg(12,'16111'),'Explicit endpoint policy refused')
 preflight('nonnumeric-port-refused',setarg(12,'16211x'),'Invalid numeric port')
 preflight('allowlist-manipulation-refused',replaceargs({9:rebound,10:ap}),'Independently pinned allowlist refused')
 preflight('wrong-allowlist-magic-rehashed-refused',replaceargs({9:bad,10:sha(bad.read_bytes())}),'Independently pinned allowlist refused')
 preflight('private-allowlist-rehashed-refused',replaceargs({9:private,10:sha(private.read_bytes()),11:'127.0.0.1'}),'Independently pinned allowlist refused')
 preflight('wrong-roster-pin-refused',setarg(4,'00'*32),'Runtime source refused')
 preflight('incorrect-locator-pin-refused',setarg(8,'00'*32),'Pinned locator refused')
 preflight('incorrect-lookahead-pin-refused',setarg(6,'00'*32),'Persisted terminal authority refused')
 preflight('stale-persisted-generation-refused',lambda c:None,'Local authority unavailable',stale=True)
 def fixture(mode):
  verify_state();server_env=iso.environment(a.work/'fixture-home')
  server=subprocess.Popen([str(a.fixture),a.fixture_command,mode],env=server_env,cwd=run,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  sel=selectors.DefaultSelector();sel.register(server.stdout,selectors.EVENT_READ);buf=b'';child=None
  try:
   buf=prior.wait_line(server,sel,buf,r'READY [^\n]*16211',15)
   t0=time.monotonic()
   child=subprocess.run(cmd,cwd=run,env=iso.environment(a.work/'client-home'),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=24)
   elapsed=time.monotonic()-t0
   log=prior.finish_server(server,buf);stats=prior.parse_server_log(log)
   assert child.returncode==2 and 'Opt-in proof transport refused: Handshake' in child.stderr.decode()and not any(x.startswith(b'{')for x in child.stdout.splitlines()),(mode,child.returncode,child.stdout,child.stderr,log)
   assert stats=={'connections':1,'requests':0},(mode,stats,log)
   verify_state()
   results.append({'case':'isolated-fixture-'+mode,'phase':'wire','exit':child.returncode,'stderr':child.stderr.decode(),'server':stats,'server_log':log,'elapsed_ms':round(elapsed*1000)})
   print('PASS',mode,stats,flush=True)
  finally:
   sel.close()
   if server.poll()is None:server.terminate();server.wait(timeout=5)
 for m in ['normal','network','version']:fixture(m)
 for declared_size in (None,16,1048577):
  with listener(iso.HOST)as ls:
   proc=subprocess.Popen(cmd,cwd=run,env=iso.environment(a.work/'client-home'),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   r=raw_refusal(proc,ls,declared_size)
  r['phase']='wire';r['case']=('stalled-tcp-handshake' if declared_size is None else 'under-cap-incomplete-grpc-record' if declared_size==16 else 'oversized-grpc-record')
  verify_state();results.append(r);print('PASS',r['case'],r['elapsed_ms'],r['stderr'].strip(),flush=True)
 verify_state()
 # The identical H2 setup below the cap must have waited considerably longer.
 under=next(x for x in results if x['case']=='under-cap-incomplete-grpc-record')
 over=next(x for x in results if x['case']=='oversized-grpc-record')
 assert under['elapsed_ms']-over['elapsed_ms']>1000,(under,over)
 a.receipt.write_text(json.dumps({'scope':'approved numeric endpoint synthetic alias on fresh lo-only namespace, no external peer/network or state import','isolation':isolation,'client_sha256':sha(a.client.read_bytes()),'fixture_sha256':sha(a.fixture.read_bytes()),'allowlist_pin':ap,'roster_pin':rp,'locator_pin':lp,'old_original_state_files_unchanged':len(old_tree),'current_original_state_files_unchanged':len(latest_tree),'copied_state_unchanged':len(baseline),'results':results},indent=2)+'\n')
 print('PASS',len(results),'actual native opt-in isolated refusals;',len(old_tree)+len(latest_tree),'original state files unchanged',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('client','fixture','source','old','latest','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True);p.add_argument('--fixture-command',required=True)
 run(p.parse_args())

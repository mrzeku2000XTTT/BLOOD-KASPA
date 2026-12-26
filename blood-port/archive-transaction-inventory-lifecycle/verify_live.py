#!/usr/bin/env python3
"""Actual native isolated inventory batching and known category filtering."""
from pathlib import Path
import argparse,hashlib,json,os,re,runpy,selectors,shutil,subprocess,sys,time
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
iso=runpy.run_path(str(P/'peer-rust-reference-loopback/isolation.py'),run_name='inventory_isolation')
def var(n):
 b=bytearray()
 while n>=128:b.append((n&127)|128);n>>=7
 b.append(n);return bytes(b)
def fld(n,b):return var(n*8+2)+var(len(b))+b
def inv(n,ids):return fld(n,b''.join(fld(1,fld(1,bytes.fromhex(i)))for i in ids))
def expected():
 # Rederive the roster from the original archived canonical transaction
 # source, not the actual outgoing observation log.
 meta,_=runpy.run_path(str(D/'generate.py'),run_name='exact_original_inventory_oracle')['oracle']()
 assert meta==json.loads((D/'FIXTURES.json').read_text())
 prior=json.loads((P/'archive-transaction-relay-loopback/fixture-receipt.json').read_text())
 a,b,c=[inv(15,meta[k])for k in ('first_frame_ids','second_frame_ids','repeat_frame_ids')];r=inv(12,meta['request_ids']);tx=[bytes.fromhex(x['wire'])for x in prior['transactions'][:3]]
 assert [sha(x)for x in (a,b,c)]==meta['inventory_sha256']and sha(r)==meta['request_sha256']and [sha(x)for x in tx]==meta['response_sha256']
 return meta,[('recv',a),('send',r),('recv',b)]+[('recv',w)for w in tx]+[('recv',c)]
def tree(d):return {str(f.relative_to(d)):sha(f.read_bytes())for f in d.rglob('*')if f.is_file()}
def listening(ports):
 assert {s.split()[1]for s in Path('/proc/net/tcp').read_text().splitlines()[1:]if len(s.split())>3 and s.split()[3]=='0A'}=={f'0100007F:{p:04X}'for p in ports}
 assert not any(len(s.split())>3 and s.split()[3]=='0A'for s in Path('/proc/net/tcp6').read_text().splitlines()[1:])
def main():
 ap=argparse.ArgumentParser()
 for n in ('binary','run-root','receipt','private-capture'):ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--outer-namespace',required=True);o=ap.parse_args();assert os.getpid()==1
 net,check=iso['activate'](o.outer_namespace);listening([]);meta,want=expected()
 proto=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert proto;schema=P.parent/'protocol/p2p/proto'
 for d,b in want:
  decoded=subprocess.check_output([proto,'--experimental_allow_proto3_optional','-I',str(schema),'--decode=protowire.KaspadMessage','messages.proto'],input=b)
  assert b==subprocess.check_output([proto,'--experimental_allow_proto3_optional','-I',str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=decoded)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 o.run_root.mkdir();children=[]
 try:
  sh=o.run_root/'producer';se=iso['isolated_env'](sh);before=tree(sh);assert not before
  s=subprocess.Popen([str(o.binary),'server','--archive-inventory-fixture-only'],cwd=sh,env=se,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE);children.append(s)
  prefix=b'';sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+30
  while b'\n'not in prefix and time.monotonic()<end:
   if s.poll()is not None:raise RuntimeError(s.stderr.read().decode())
   if sel.select(.25):prefix+=os.read(s.stdout.fileno(),4096)
   assert len(prefix)<8192;check()
  sel.close();m=re.fullmatch(r'TX INVENTORY READY 127\.0\.0\.1 (\d+) PID (\d+) protocol=11 archiveOnly=true',prefix.split(b'\n',1)[0].decode());assert m,prefix
  port=int(m[1]);assert int(m[2])==s.pid;listening([port])
  ch=o.run_root/'requester';ce=iso['isolated_env'](ch);client_before=tree(ch);assert not client_before
  c=subprocess.Popen([str(o.binary),'client',str(port),'--archive-inventory-fixture-only'],cwd=ch,env=ce,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE);children.append(c)
  out,err=c.communicate(timeout=40);more,se2=s.communicate(timeout=40);server=prefix+more
  assert not err and not se2 and c.returncode==s.returncode==0,(c.returncode,s.returncode,out.decode(),err.decode(),server.decode(),se2.decode())
  assert c.pid!=s.pid and tree(ch)==client_before and tree(sh)==before;listening([]);check()
  ls=out.decode().splitlines();sl=server.decode().splitlines();actual=[(l.split()[1],bytes.fromhex(l.split()[2]))for l in ls if l.startswith('EVENT ')];assert actual==want
  assert 'TX SCOPE QUALIFIED role=1 protocol=11 nonce=151 pong=true'in ls
  assert 'INV FILTER first ready=10 orphan=10 accepted=9 unknown=3'in ls and 'INV FILTER second ready=0 orphan=0 accepted=2 unknown=0 request=false'in ls
  assert 'INV FILTER repeat ready=1 orphan=0 accepted=0 unknownBeforeObservationFilter=3 observedSkipped=3 request=false'in ls
  assert 'TX INVENTORY COMPLETE originalObserved=3 readyOrphanAcceptedFiltered=31 repeatSkipped=3 requests=1 currentAdmission=false broadcast=false'in ls
  assert f'TX INVENTORY CLOSED queuedIds=38 batches=3 flushes=2 lastLogicalMs=800 requests=1 pong=true broadcast=false PID {s.pid}'in sl
  send=[bytes.fromhex(l.split()[3])for l in sl if l.startswith('SERVER send ')];recv=[bytes.fromhex(l.split()[3])for l in sl if l.startswith('SERVER recv ')]
  assert send==[w for d,w in actual if d=='recv']and recv==[w for d,w in actual if d=='send']
  cap=dict(client=ls,server=sl);o.private_capture.write_text(json.dumps(cap,indent=2)+'\n')
  d=dict(scope='Actual native isolated generated inventory, original historical IDs and known fixture-only filtering',isolation=net,producer_pid=s.pid,requester_pid=c.pid,protocol=11,port=port,matched_pong=True,exact_sender_receiver=True,independent_protoc_exact=7,wire_events=[dict(direction=d,bytes=len(w),sha256=sha(w))for d,w in actual],original_unique_signed_ids=34,first_capacity_flush_ids=34,capacity_flush_chunks=[32,2],logical_capacity_flush_ms=300,logical_repeat_flush_ms=800,logical_interval_ms=500,wall_clock_timing_claim=False,first_ready_excluded=10,first_orphan_excluded=10,first_accepted_excluded=9,second_accepted_excluded=2,total_initial_known_excluded=31,actual_requests=1,actual_original_observations=3,repeated_observed_skipped=3,no_new_files=True,current_admission=False,contextual_admission=False,broadcast=False,public_network=False,private_capture_sha256=sha(o.private_capture.read_bytes()),private_capture_published=False,binary_sha256=sha(o.binary.read_bytes()))
  o.receipt.write_text(json.dumps(d,indent=2)+'\n');print('PASS native v11 local inv32+2 capacity flush, repeat logical500ms; 31 known filtered, 3 original bodies requested once, 3 repeated observations dedup; 7 exact protoc messages')
 finally:
  for p in reversed(children):
   if p.poll()is None:p.kill();p.wait()
  check()
if __name__=='__main__':main()

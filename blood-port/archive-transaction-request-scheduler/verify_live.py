#!/usr/bin/env python3
"""Actual native 2-peer archived Tx request ownership lab; no admission."""
from pathlib import Path
import argparse,hashlib,json,os,re,runpy,selectors,shutil,subprocess,sys,time
D=Path(__file__).resolve().parent;P=D.parent;R=P/'archive-transaction-relay-loopback';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
iso=runpy.run_path(str(P/'peer-rust-reference-loopback/isolation.py'),run_name='isolated_tx_request_scope')
def vi(n):
 r=bytearray()
 while n>=128:r.append((n&127)|128);n>>=7
 r.append(n);return bytes(r)
def field(f,b):return vi(f*8+2)+vi(len(b))+b
def ids_wire(f,ids):return field(f,b''.join(field(1,field(1,x))for x in ids))
def expected_events():
 raw=(R/'fixture-receipt.json').read_bytes();assert sha(raw)=='204adc4f649283d595ddffd65f7d53356ba156cfe340ddaf89fa6e420a18b231'
 x=json.loads(raw);assert x['archive_sha256']=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970';t=x['transactions'][:3];a,c,b=(bytes.fromhex(z['id'])for z in t);ta,tc,tb=(bytes.fromhex(z['wire'])for z in t);u=bytes([255])*32
 ai=ids_wire(15,[a,b]);bi=ids_wire(15,[a,b,c,u]);ar=ids_wire(12,[a,b]);br=ids_wire(12,[c,u]);again=ids_wire(15,[a,b]);retry=ids_wire(12,[a,b]);nf=ids_wire(21,[u])
 assert nf.hex()==x['cases'][0]['response'][-1]
 events=[(0,'recv',ai),(1,'recv',bi),(0,'send',ar),(1,'send',br),(1,'recv',tc),(1,'recv',nf),(1,'recv',again),(0,'recv',ta),(0,'recv',tb),(1,'send',retry),(1,'recv',ta),(1,'recv',tb)]
 return events,t
def listening(ports):
 expected={f'0100007F:{p:04X}'for p in ports};seen={s.split()[1]for s in Path('/proc/net/tcp').read_text().splitlines()[1:]if len(s.split())>3 and s.split()[3]=='0A'};assert seen==expected
 assert not any(len(s.split())>3 and s.split()[3]=='0A'for s in Path('/proc/net/tcp6').read_text().splitlines()[1:])
def tree(d):return {str(f.relative_to(d)):sha(f.read_bytes())for f in d.rglob('*')if f.is_file()}
def main():
 ap=argparse.ArgumentParser()
 for n in ('binary','run-root','receipt','private-capture'):ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--outer-namespace',required=True);o=ap.parse_args();assert os.getpid()==1
 net,check=iso['activate'](o.outer_namespace);listening([])
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 expected,tx=expected_events();schema=P.parent/'protocol/p2p/proto';proto=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert proto
 for peer,direction,b in expected:
  decoded=subprocess.check_output([proto,'--experimental_allow_proto3_optional','-I',str(schema),'--decode=protowire.KaspadMessage','messages.proto'],input=b)
  assert b==subprocess.check_output([proto,'--experimental_allow_proto3_optional','-I',str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=decoded)
 o.run_root.mkdir();children=[];servers=[];ports=[]
 try:
  for role in (0,1):
   home=o.run_root/f'peer-{role}';env=iso['isolated_env'](home);initial=tree(home);assert initial=={}
   p=subprocess.Popen([str(o.binary),'server',str(role),'--archive-tx-scope-only'],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE);children.append(p)
   prefix=b'';sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);end=time.monotonic()+30
   while b'\n'not in prefix and time.monotonic()<end:
    if p.poll()is not None:raise RuntimeError(p.stderr.read().decode())
    if sel.select(.25):prefix+=os.read(p.stdout.fileno(),4096)
    assert len(prefix)<8192;check()
   sel.close();m=re.fullmatch(rf'TX SCOPE READY role={role} 127\.0\.0\.1 (\d+) PID (\d+) protocol={10+role} archiveOnly=true',prefix.split(b'\n',1)[0].decode());assert m,prefix
   port=int(m[1]);assert int(m[2])==p.pid and port not in ports;ports.append(port);listening(ports);servers.append((p,prefix,home,initial))
  home=o.run_root/'client';env=iso['isolated_env'](home);before=tree(home);assert before=={}
  c=subprocess.Popen([str(o.binary),'client',str(ports[0]),str(ports[1]),'--archive-tx-scope-only'],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE);children.append(c);out,err=c.communicate(timeout=50)
  assert c.returncode==0 and err==b'',(c.returncode,out.decode(errors='replace'),err.decode(errors='replace'))
  ls=out.decode().splitlines();observed=[(int(l.split()[1]),l.split()[2],bytes.fromhex(l.split()[3]))for l in ls if l.startswith('EVENT ')];assert observed==expected,(len(observed),len(expected))
  for role in (0,1):assert f'TX SCOPE QUALIFIED role={role} protocol={10+role} nonce={150+role} pong=true'in ls
  assert 'SCOPE PENDING active=2 A=1 B=2 globallyDisjoint=true'in ls
  retired=[re.fullmatch(r'SCOPE OLD RETIRED epoch=1 waitedMs=(\d+) actualLateRefused=2',l)for l in ls if l.startswith('SCOPE OLD RETIRED ')];assert len(retired)==1 and retired[0] and int(retired[0][1])>1000
  assert 'TX SCOPE COMPLETE observed=3 notfound=1 completed=2 retired=1 epochs=3 wrongPeerRefused=true staleAbortRefused=true currentAdmission=false broadcast=false'in ls
  sender_logs=[];summ=[]
  for role,(p,prefix,home,initial) in enumerate(servers):
   more,err=p.communicate(timeout=30);server=prefix+more;assert p.returncode==0 and err==b''and tree(home)==initial,(role,p.returncode,server.decode(),err.decode())
   lines=server.decode().splitlines();want=[(d,w)for peer,d,w in expected if peer==role]
   req=[bytes.fromhex(l.split()[4])for l in lines if l.startswith(f'SERVER {role} recv ')];res=[bytes.fromhex(l.split()[4])for l in lines if l.startswith(f'SERVER {role} send ')]
   assert req==[w for d,w in want if d=='send']and res==[w for d,w in want if d=='recv']
   assert f'TX SCOPE CLOSED role={role} requests={len(req)} responses={len(res)} pong=true broadcast=false PID {p.pid}'in lines
   sender_logs.append(lines);summ.append(dict(role=role,pid=p.pid,protocol=10+role,port=ports[role],requests=len(req),responses_including_inventory=len(res),exact_sender_receiver=True,matched_pong=True,no_files_created=True))
  assert c.pid not in [s[0].pid for s in servers] and servers[0][0].pid!=servers[1][0].pid and tree(o.run_root/'client')==before
  check();listening([])
  capture=dict(client=ls,servers=sender_logs);o.private_capture.write_text(json.dumps(capture,indent=2)+'\n')
  d=dict(scope='Native two-peer isolated archived transaction request ownership; structural original signed body evidence only',isolation=net,peers=summ,requester_pid=c.pid,actual_wire_events=[dict(peer=peer,direction=direction,bytes=len(w),sha256=sha(w))for peer,direction,w in observed],independent_protoc_exact=12,simultaneous_outstanding_active=2,retirement_wait_ms=int(retired[0][1]),actual_late_replies_refused=2,actual_wrong_peer_refused=True,stale_abort_refused=True,original_3_ids=[x['id']for x in tx],original_3_full_hashes=[x['full']for x in tx],observed_original=3,notfound=1,completed_batches=2,retired_batch=1,local_epochs=3,new_store_files=0,contextual_admission=False,current_admission=False,broadcast=False,public_network=False,private_raw_capture_sha256=sha(o.private_capture.read_bytes()),private_raw_capture_published=False,binary_sha256=sha(o.binary.read_bytes()))
  o.receipt.write_text(json.dumps(d,indent=2)+'\n');print('PASS actual independent native v10/v11 peers, 12 exact official protobuf events, two simultaneous disjoint reservations, >1s retirement and two stale original bodies refused; B retry completes all3 without admission')
 finally:
  for p in reversed(children):
   if p.poll()is None:p.kill();p.wait()
  check()
if __name__=='__main__':main()

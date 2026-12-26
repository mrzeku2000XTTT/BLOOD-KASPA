#!/usr/bin/env python3
"""Actual one-stream native network → same-process archived state durability witness."""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,subprocess,sys,time,runpy,struct
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
h=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='live_state_isolation');iso=h['iso'];envelope=h['envelope'];listening=h['listening'];stop=h['stop']
sha=lambda a:hashlib.sha256(a).hexdigest()
C=P/'archive-complete-ibd-loopback';prior=json.loads((C/'ACTUAL-COMPLETE-IBD.json').read_text());assert sha((C/'ACTUAL-COMPLETE-IBD.json').read_bytes())=='93bee72c5d15debdd9caa30d28b53a4cf1ac1be81febdac6211cc4ff5bfa9983'
REC=P/'archive-one-stream-checkpoint-recovery';sys.path.insert(0,str(REC));import oracle as independent
from verify_recovery import tree,STATE_KEYS
def exact_disk(prefix,want):
 seen=tree(prefix);assert seen==want,(set(seen)-set(want),set(want)-set(seen),[(n,sha(seen[n]),sha(v))for n,v in want.items()if n in seen and seen[n]!=v]);return {n:sha(v)for n,v in sorted(seen.items())}
def case(o,j,label,check,expected,physical_proof,physical_state,whole,stores):
 mode='full' if label in ('full','cold-receive-again') else label
 base=o.run_root/label;base.mkdir();producer=base/'producer';consumer=base/'consumer';envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer)
 for role in (producer,consumer):
  for n in ('archive.bin','plan.bin','headers.bin','metadata.bin'):shutil.copyfile(o.inputs/n,role/n)
 for n in ('producer-trusted.bin','producer-utxo.bin','producer-bodies.bin'):shutil.copyfile(o.inputs/n,producer/n)
 shutil.copyfile(o.inputs/'local-complement.bin',consumer/'local-complement.bin')
 pp,sp=stores;before=(tree(pp),tree(sp))
 if label=='full' or mode!='full':assert before==({},{}),label
 else:assert before==(physical_proof,physical_state)
 s=c=None;prefix=out=sout=cerr=serr=b''
 started=time.monotonic()
 try:
  check();s=subprocess.Popen([str(o.server),'11',mode,*[str(producer/n)for n in ('archive.bin','plan.bin','producer-trusted.bin','producer-utxo.bin','headers.bin','metadata.bin','producer-bodies.bin')]],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+300
  while time.monotonic()<end and b'\n' not in prefix:
   check()
   if s.poll() is not None:raise RuntimeError('server failed readiness '+s.stderr.read().decode(errors='replace'))
   if sel.select(timeout=.2):prefix+=os.read(s.stdout.fileno(),4096);assert len(prefix)<8192
  sel.close();line=prefix.split(b'\n',1)[0].decode();m=re.fullmatch(r'READY ARCHIVE COMPLETE IBD 127\.0\.0\.1 (\d+) PID (\d+) plan=([0-9a-f]{64})',line);assert m,(line,prefix);port=int(m[1]);assert int(m[2])==s.pid and m[3]==prior['pins']['whole_pin'] and listening(port)
  check();c=subprocess.Popen([str(o.client),str(port),mode,*[str(consumer/n)for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')],str(pp),str(sp),'--archive-skip-pow-only'],cwd=consumer,env=envc,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  out,cerr=c.communicate(timeout=660);rest,serr=s.communicate(timeout=45);sout=prefix+rest;check()
  assert c.returncode==0 and s.returncode==0 and not cerr and not serr,(c.returncode,s.returncode,cerr,serr,sout[-1000:])
  assert len(out)+len(sout)<4*1024*1024 and s.pid!=c.pid
  cl=out.decode().splitlines();sl=sout.decode().splitlines();assert 'ARCHIVE HANDSHAKE protocol=11 matched_pong=true' in cl
  actual=[];sent=[];req=[];counts={};pro=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert pro
  pack=b'KBAWHO01'+struct.pack('<I',456)
  for line in cl:
   if not line.startswith('EVENT '):continue
   _,direction,x=line.split(' ',2);assert direction in ('send','recv');raw=bytes.fromhex(x);f,ri,rs,b=envelope(raw)
   subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
   actual.append(dict(direction=direction,field=f,request_id=ri,response_id=rs,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex()))
   pack+=bytes([0 if direction=='send'else 1])+struct.pack('<I',len(raw))+raw
   if direction=='send':sent.append(raw)
   else:counts[f]=counts.get(f,0)+1
  for line in sl:
   if line.startswith('ACTUAL REQUEST '):
    _,_,idx,x=line.split(' ',3);assert int(idx)==len(req);req.append(bytes.fromhex(x))
  assert sent==req
  drains=[int(l.split()[-1])for l in sl if l.startswith('ACTUAL DRAIN ')]
  ed=prior['events'] if mode=='full' else prior['events'][:329]+[next(e for e in prior['events'][317:] if e['direction']=='send' and e['field']==58)] if mode=='earlybody' else [prior['events'][317]]
  assert len(actual)==len(ed) and all(all(x[k]==v for k,v in e.items())for x,e in zip(actual,ed))
  report=None;proof_hashes={};state_hashes={}
  if mode=='full':
   assert pack==whole and len(pack)==341802 and sha(pack)=='52ccba6f950f16f8afd91b7a57f4d39faf1c4354e1c7f596b2355cf9a3350e3a'
   assert drains==[32]*7+[24,32,32,3]
   assert f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true proof=256 trusted=56 utxo=2 chunks=5 bodies=115 rejected=false PID {s.pid}' in sl
   assert f'LIVE WIRE COMPLETE actual_events=456 raw_bytes=341802 PID {c.pid}' in cl and f'LIVE STATE COMMITTED SAME PID {c.pid}' in cl
   lines=[l[len('LIVE STATE '):]for l in cl if l.startswith('LIVE STATE {')];assert len(lines)==1
   report=json.loads(lines[0]);assert report==expected,[(k,report.get(k),v)for k,v in expected.items()if report.get(k)!=v]
   proof_hashes=exact_disk(pp,physical_proof);state_hashes=exact_disk(sp,physical_state)
   if label=='cold-receive-again':assert before==(tree(pp),tree(sp))
  else:
   assert f'LIVE REFUSED PID {c.pid}' in cl and not any(l.startswith('LIVE STATE ')for l in cl)
   assert tree(pp)=={} and tree(sp)=={}
   if mode=='earlybody':
    assert 'ARCHIVE EARLY ORDINARY BODY REFUSED no_state=true' in cl and counts.get(41)==1 and 57 not in counts and drains==[32]*7+[24]
   else:assert 'ARCHIVE EARLY LOCATOR REFUSED no_state=true' in cl and not counts and not drains
  # No received wire transcript ever supplied/persisted as regular client
  # file; only original canonical archive/plan/metadata/local complement.
  assert sorted(x.name for x in consumer.glob('*.bin'))==['archive.bin','headers.bin','local-complement.bin','metadata.bin','plan.bin']
  return dict(mode=label,protocol=11,producer_pid=s.pid,consumer_pid=c.pid,wire_and_state_same_pid=mode=='full',one_native_bidi_stream=True,actual_events=len(actual),matched_pong=True,exact_prior_raw_and_protocol_requests_match=True,actual_producer_requests_match=True,drains=drains,whole_bytes_sha256=sha(pack)if mode=='full'else None,proof_files=len(proof_hashes),state_files=len(state_hashes),proof_hashes=proof_hashes,state_hashes=state_hashes,archival_state=report,elapsed_seconds=round(time.monotonic()-started,3),current_admission_allowed=False,active_current_state_write_allowed=False,events=actual)
 except BaseException:
  (base/'client-debug.txt').write_bytes(out+b'\n'+cerr);(base/'server-debug.txt').write_bytes(sout+b'\n'+serr);print('actual failure',label,'client tail',out[-1800:].decode(errors='replace'),'server tail',sout[-1800:].decode(errors='replace'),'err',cerr,serr,file=sys.stderr,flush=True);raise
 finally:stop(c);stop(s);check()
def main():
 a=argparse.ArgumentParser()
 for k in ('server','client','inputs','run-root','receipt','capture'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
 isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 d,whole,proof,states,*_=independent.build(C/'ACTUAL-COMPLETE-IBD.json')
 assert json.loads((REC/'oracle.json').read_text())==d and len(proof)==8 and len(states[1])==35
 j=json.loads((C/'FIXTURES.json').read_text())
 for n,k in [('archive.bin','source_pin'),('plan.bin','trust_plan_pin'),('local-complement.bin','local_pin')]:assert sha((o.inputs/n).read_bytes())==d[k]
 expected=dict(d['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:d['state_generations'][1][k]for k in STATE_KEYS}})
 result={'scope':'Actual same-native-process archive-only complete native h2c peer to existing validated durable original state; no current/public or physical pruning','isolation':isolation,'prior_independent_disk_oracle_sha256':sha((REC/'oracle.json').read_bytes()),'producer_binary_sha256':sha(o.server.read_bytes()),'consumer_binary_sha256':sha(o.client.read_bytes()),'cases':[],'current_admission_allowed':False,'active_current_state_write_allowed':False,'public_network':False}
 shared=o.run_root/'shared-durable';shared.mkdir()
 for mode in ('full','cold-receive-again','earlybody','early'):
  if mode in ('full','cold-receive-again'):stores=(shared/'proof',shared/'state')
  else:
   dp=o.run_root/(mode+'-durable');dp.mkdir();stores=(dp/'proof',dp/'state')
  x=case(o,j,mode,check,expected,proof,states[1],whole,stores);result['cases'].append(x);print('actual native live archival state',mode,x['actual_events'],'frames',x['proof_files'],'proof files',x['state_files'],'state files',flush=True)
  if mode=='full':
   capture={'scope':result['scope'],'pins':prior['pins'],'protocol':11,'one_native_bidi_stream':True,'wire_and_state_same_running_native_process':True,'events':x['events'],'exact_independent_disk_bytes_verified':True,'state':x['archival_state'],'proof_file_hashes':x['proof_hashes'],'state_file_hashes':x['state_hashes'],'current_admission':False,'active_current_state_write_allowed':False};b=(json.dumps(capture,indent=2)+'\n').encode()
   if o.capture.exists():assert o.capture.read_bytes()==b
   else:o.capture.write_bytes(b)
   print('ACTUAL LIVE STATE CAPTURE READY',sha(b),flush=True)
 # No current status or wrong local state allowed even before connection.
 bad=o.run_root/'wrong-local';env=iso.isolated_env(bad);raw=bytearray((o.inputs/'local-complement.bin').read_bytes());raw[-1]^=1;(bad/'bad-local.bin').write_bytes(raw)
 pp=bad/'proof';sp=bad/'state'
 args=[str(o.client),'40999','full',*[str(o.inputs/n)for n in ('archive.bin','plan.bin','headers.bin','metadata.bin')],str(bad/'bad-local.bin'),str(pp),str(sp),'--archive-skip-pow-only']
 p=subprocess.run(args,cwd=bad,env=env,capture_output=True,timeout=60);assert p.returncode==2 and not p.stdout and b'local complement' in p.stderr and not tree(pp) and not tree(sp)
 result['wrong_local_refused_before_connect_and_any_write']=True
 check();result['isolation']['pid_namespace_init']=1;result['isolation']['reverified_after_children']=True;result['actual_capture_sha256']=sha(o.capture.read_bytes());o.receipt.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()

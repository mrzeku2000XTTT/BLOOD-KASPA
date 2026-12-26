#!/usr/bin/env python3
"""Actual separately launched native archival producer/consumer. Isolated network;
exact observed frames independently verified, no simulated historical peer."""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,subprocess,sys,time,runpy
H=Path(__file__).resolve().parent;P=H.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
helper=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='p602_ordinary_isolation_helpers')
iso=helper['iso'];envelope=helper['envelope'];listening=helper['listening'];stop=helper['stop']
sha=lambda x:hashlib.sha256(x).hexdigest();hx=bytes.fromhex;le=lambda n:int(n).to_bytes(8,'little')
FIX=json.load(open(H/'FIXTURES.json'));prior_path=P/'archive-p602-proof-state-loopback/ACTUAL-P602-BUNDLE.json';PR=json.load(open(prior_path));assert sha(prior_path.read_bytes())==FIX['prior_capture_sha']
S=json.load(open(P/'archive-continuous-pruning-advance/source-receipt.json'));assert S['states']['602']['root']==FIX['point_root'] and S['states']['657']['root']==FIX['high_root']
SD='6d39ca4f0abd2681b023f6eca1d5a8db7a33ae8698073a37d71db8a050f5afe0';IDENT=sha(b'KBP6STATE'+b''.join(hx(x)for x in [FIX['prior_snapshot_transcript'],FIX['plan_pin'],FIX['local_pin'],S['states']['602']['state_digest'],SD,S['context_digest'],S['states']['657']['state_digest'],FIX['high_root'],FIX['high_sequence']]))
SHARED=('archive.bin','smt-context.bin','headers.bin','metadata.bin');PRODUCER=SHARED+('producer.bin','producer-bodies.bin');CONSUMER=SHARED+('local602.bin',)
def expect(d,raw):
 f,req,res,_=envelope(raw);return dict(direction='recv'if d else 'send',field=f,request_id=req,response_id=res,wire_sha256=sha(raw),wire_bytes=len(raw))
def verify(o,mode,check):
 base=o.run_root/mode;base.mkdir();a=base/'producer';b=base/'consumer';es=iso.isolated_env(a);ec=iso.isolated_env(b)
 for r,files in ((a,PRODUCER),(b,CONSUMER)):
  for n in files:shutil.copyfile(o.inputs/n,r/n)
 assert sha((b/'headers.bin').read_bytes())==FIX['source_sha256'] and sha((b/'metadata.bin').read_bytes())==FIX['metadata_sha256'] and sha((b/'local602.bin').read_bytes())==FIX['local_pin']
 assert not (b/'producer.bin').exists() and not (b/'producer-bodies.bin').exists()
 if mode=='bad-local':
  z=bytearray((b/'local602.bin').read_bytes());z[-1]^=1;(b/'local602.bin').write_bytes(z)
 native_mode='full'if mode=='bad-local'else mode
 inp=[o.client.read_bytes()]+[(b/n).read_bytes()for n in CONSUMER];s=c=None;prefix=out=sout=cerr=serr=b''
 try:
  check();s=subprocess.Popen([str(o.server),'11',native_mode,str(a/'archive.bin'),str(a/'smt-context.bin'),str(a/'producer.bin'),str(a/'headers.bin'),str(a/'metadata.bin'),str(a/'producer-bodies.bin')],cwd=a,env=es,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+240
  while time.monotonic()<end and b'\n'not in prefix:
   check()
   if s.poll()is not None:raise RuntimeError('producer readiness '+s.stderr.read().decode(errors='replace'))
   if sel.select(.2):prefix+=os.read(s.stdout.fileno(),4096);assert len(prefix)<8192
  sel.close();m=re.fullmatch(r'READY P602 BUNDLE 127\.0\.0\.1 (\d+) PID (\d+) point=([0-9a-f]{64})',prefix.split(b'\n',1)[0].decode());assert m,prefix
  port=int(m[1]);assert int(m[2])==s.pid and m[3]==FIX['point'] and listening(port)
  check();c=subprocess.Popen([str(o.client),str(port),'11',native_mode,*[str(b/n)for n in CONSUMER]],cwd=b,env=ec,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  out,cerr=c.communicate(timeout=300);rest,serr=s.communicate(timeout=45);sout=prefix+rest;check()
  assert s.returncode==0 and not serr and ((c.returncode==0 and not cerr)if mode!='bad-local'else(c.returncode==1 and b'archive context refused: Local' in cerr)),(c.returncode,s.returncode,cerr,serr,sout[-1200:],out[-1200:])
  assert s.pid!=c.pid;cl=out.decode().splitlines();sl=sout.decode().splitlines();assert 'ARCHIVE HANDSHAKE protocol=11 matched_pong=true'in cl
  actual=[];sent=[];req=[];drains=[];pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
  for line in cl:
   if not line.startswith('EVENT '):continue
   _,direction,x=line.split(' ',2);raw=hx(x);f,ri,rs,body=envelope(raw)
   t=subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
   assert subprocess.check_output([pro,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=t)==raw
   d=int(direction=='recv');actual.append([d,raw.hex()])
   if not d:sent.append(raw)
   elif f in (64,25,60,61,41,57)and body:
    assert all(raw not in v and raw.hex().encode()not in v and body not in v for v in inp),(f,'complete response present in consumer input')
  for line in sl:
   if line.startswith('ACTUAL REQUEST '):
    _,_,i,x=line.split(' ',3);assert int(i)==len(req);req.append(hx(x))
   elif line.startswith('ACTUAL DRAIN '):drains.append(int(line.split()[-1]))
  assert sent==req
  if mode=='early':
   assert len(actual)==1 and expect(*[actual[0][0],hx(actual[0][1])])==FIX['app_frames'][0] and not drains and 'P602 EARLY ORDINARY REFUSED review=false'in cl
   assert not any(x.startswith('P602 ARCHIVE STATE')or x.startswith('P602 ORDINARY WIRE COMPLETE')for x in cl)
  else:
   assert len(actual)==333 and actual[:263]==PR['cases'][0]['actual'] and drains==[32]*7+[23] and len(sent)==11,(len(actual),drains,len(sent))
   assert [expect(d,hx(x))for d,x in actual[263:]]==FIX['app_frames']
   pin=sha(b'KBP6ORD1'+hx(FIX['prior_snapshot_transcript'])+hx(FIX['plan_pin'])+hx(FIX['point'])+hx(FIX['high'])+le(len(actual))+b''.join(bytes([d])+le(len(hx(x)))+hx(sha(hx(x)))for d,x in actual));assert pin==FIX['combined_pin']
   smt=json.load(open(P/'archive-p602-proof-state-loopback/FIXTURES.json'))['pins']['smt_root']
   marker=f'P602 ORDINARY WIRE COMPLETE transcript={pin} point={FIX["point"]} root={FIX["point_root"]} smt={smt} proofs=256 utxo=987 lanes=2 headers=55 bodies=55 events=333 current=false';assert marker in cl
   state=f'P602 ARCHIVE STATE identity={IDENT} local={FIX["local_pin"]} low={FIX["point_root"]} high={FIX["high_root"]} sequence={FIX["high_sequence"]} state={S["states"]["657"]["state_digest"]} suffix={SD} contexts={S["context_digest"]} count=1096 localBodies=602 bodies=55 accepted=155 own=55 fees=234 storage=224 compute=315580 transient=195920 archive=true trustedMissing=true current=false'
   if mode=='full':assert state in cl,(state,cl[-4:]);assert cl.index(marker)<cl.index(state)
   else:assert not any(x.startswith('P602 ARCHIVE STATE')for x in cl)
  if mode!='bad-local':assert f'P602 CLIENT CLOSED protocol=11 mode={native_mode} PID {c.pid}'in cl
  assert sorted(n.name for n in b.glob('*.bin'))==sorted(CONSUMER)
  d=dict(mode=mode,events=len(actual),requests=[x.hex()for x in req],native_producer_consumer=True,exact_protoc=True,observed_request_match=True,archive_state=mode=='full',no_review=mode=='early',local_authority_refused=mode=='bad-local',actual_direction_and_frame_digest=sha(json.dumps(actual,separators=(',',':')).encode()),drains=drains,actual=actual)
  if mode=='bad-local':d.pop('actual');d.update(actual_positive_wire_match=True,no_state=True)
  if mode=='full':d.update(archive_state_identity=IDENT,combined_pin=pin,point_root=FIX['point_root'],high_root=FIX['high_root'],high_state=S['states']['657']['state_digest'],ordinary_header_bodies=55,local_original_bodies=602,accepted_source_evaluations=155,ordinary_own=55,fees=234,masses=[224,315580,195920],current_admission=False)
  return d
 except BaseException:
  (base/'client-debug.txt').write_bytes(out+b'\n'+cerr);(base/'server-debug.txt').write_bytes(sout+b'\n'+serr)
  print('p602 actual failure',mode,'client',out[-1800:].decode(errors='replace'),'server',sout[-1800:].decode(errors='replace'),'stderr',cerr,serr,file=sys.stderr,flush=True);raise
 finally:stop(c);stop(s);check()
def main():
 a=argparse.ArgumentParser()
 for k in ('server','client','inputs','run-root','receipt','capture'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
 isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 r=[]
 for m in ('full','early','bad-local'):
  z=verify(o,m,check);r.append(z);print('actual native p602 ordinary',m,z['events'],'events',flush=True)
 check();isolation['pid_namespace_init']=1;isolation['reverified_after_children']=True
 cap=dict(scope='Actual native isolated p602 original compact proof/UTXO/SMT then ordinary original 55 block replay, mandatory independent local prepoint complement; not historical peer capture/current admission',point=FIX['point'],high=FIX['high'],combined_pin=FIX['combined_pin'],archive_state_identity=IDENT,cases=r,historical_peer_capture=False,current_admission=False)
 raw=(json.dumps(cap,separators=(',',':'))+'\n').encode()
 if o.capture.exists():assert o.capture.read_bytes()==raw
 else:o.capture.write_bytes(raw)
 v=dict(isolation=isolation,actual_capture_sha256=sha(raw),actual_capture_bytes=len(raw),case_count=3,wrong_local_received_events=333,actual_positive_events=333,early_wrong_phase_events=1,proof_frames=256,utxo_rows=987,smt_lanes=2,range_headers_bodies=55,local_original_bodies=602,high_state_rows=1096,high_root=FIX['high_root'],accepted_sources=155,own_ordinary=55,fees=234,masses=[224,315580,195920],identity=IDENT,combined_pin=FIX['combined_pin'],same_bidi_stream=True,consumer_binary_and_inputs_exclude_complete_response_payloads=True,public_network=False,current_admission=False,live_state_write=False,historical_peer_capture=False,missing_trusted_metadata_independent_local_history_required=True)
 o.receipt.write_text(json.dumps(v,indent=2)+'\n')
if __name__=='__main__':main()

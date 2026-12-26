#!/usr/bin/env python3
"""Actual independent native complete archived IBD on one local h2c stream."""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,subprocess,sys,time,runpy
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
h=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='complete_ibd_isolation');iso=h['iso'];envelope=h['envelope'];listening=h['listening'];stop=h['stop']
sha=lambda a:hashlib.sha256(a).hexdigest()
B=P/'archive-pruning-bundle-loopback';I=P/'archive-ibd-witness-loopback'
prior_bundle=json.loads((B/'ACTUAL-PRUNING-BUNDLE.json').read_text())['events'];prior_ordinary=json.loads((I/'ACTUAL-ARCHIVE-IBD.json').read_text())['events']
def case(a,j,mode,check):
 base=a.run_root/mode;base.mkdir();producer=base/'producer';consumer=base/'consumer';envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer)
 for role in (producer,consumer):
  for n in ('archive.bin','plan.bin','headers.bin','metadata.bin'):shutil.copyfile(a.inputs/n,role/n)
 for n in ('producer-trusted.bin','producer-utxo.bin','producer-bodies.bin'):shutil.copyfile(a.inputs/n,producer/n)
 s=c=None;prefix=out=sout=cerr=serr=b''
 try:
  check();s=subprocess.Popen([str(a.server),'11',mode,*[str(producer/n)for n in ('archive.bin','plan.bin','producer-trusted.bin','producer-utxo.bin','headers.bin','metadata.bin','producer-bodies.bin')]],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+300
  while time.monotonic()<end and b'\n' not in prefix:
   check()
   if s.poll() is not None:raise RuntimeError('server failed readiness '+s.stderr.read().decode(errors='replace'))
   if sel.select(timeout=.2):prefix+=os.read(s.stdout.fileno(),4096);assert len(prefix)<8192
  sel.close();line=prefix.split(b'\n',1)[0].decode();m=re.fullmatch(r'READY ARCHIVE COMPLETE IBD 127\.0\.0\.1 (\d+) PID (\d+) plan=([0-9a-f]{64})',line);assert m,(line,prefix);port=int(m[1]);assert int(m[2])==s.pid and m[3]==j['pins']['whole_pin'] and listening(port)
  check();c=subprocess.Popen([str(a.client),str(port),'11',mode,*[str(consumer/n)for n in ('archive.bin','plan.bin','headers.bin','metadata.bin')]],cwd=consumer,env=envc,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  out,cerr=c.communicate(timeout=540);rest,serr=s.communicate(timeout=45);sout=prefix+rest;check()
  assert s.returncode==0 and c.returncode==0 and not cerr and not serr,(s.returncode,c.returncode,cerr,serr,sout[-1000:])
  assert len(out)+len(sout)<4*1024*1024 and s.pid!=c.pid
  cl=out.decode().splitlines();sl=sout.decode().splitlines();assert 'ARCHIVE HANDSHAKE protocol=11 matched_pong=true' in cl and f'ARCHIVE CLIENT CLOSED protocol=11 mode={mode} PID {c.pid}' in cl
  actual=[];sent=[];req=[];counts={};pro=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert pro
  for line in cl:
   if not line.startswith('EVENT '):continue
   _,direction,x=line.split(' ',2);assert direction in ('send','recv');raw=bytes.fromhex(x);f,ri,rs,b=envelope(raw)
   subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
   actual.append(dict(direction=direction,field=f,request_id=ri,response_id=rs,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex()))
   if direction=='send':sent.append(raw)
   else:counts[f]=counts.get(f,0)+1
  for line in sl:
   if line.startswith('ACTUAL REQUEST '):
    _,_,idx,x=line.split(' ',3);assert int(idx)==len(req);req.append(bytes.fromhex(x))
  assert sent==req
  drains=[int(l.split()[-1]) for l in sl if l.startswith('ACTUAL DRAIN ')]
  expected=prior_bundle+prior_ordinary if mode=='full' else prior_bundle+prior_ordinary[:12]+[next(e for e in prior_ordinary if e['direction']=='send' and e['field']==58)] if mode=='earlybody' else [prior_ordinary[0]]
  assert len(actual)==len(expected),(len(actual),len(expected))
  assert all(all(x[k]==v for k,v in e.items())for x,e in zip(actual,expected))
  if mode=='early':
   assert 'ARCHIVE EARLY LOCATOR REFUSED review=false' in cl and counts=={} and drains==[]
   assert f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true proof=0 trusted=0 utxo=0 chunks=0 bodies=0 rejected=true PID {s.pid}' in sl
  else:
   assert counts.get(64)==255 and counts.get(65)==1 and counts.get(47)==1 and counts.get(66)==3 and counts.get(67)==1 and counts.get(51)==50 and counts.get(37)==1 and counts.get(25)==1 and counts.get(34)==1
   if mode=='full':
    assert counts.get(54)==5 and counts.get(41)==5 and counts.get(43)==1 and counts.get(57)==115
    assert drains==[32]*7+[24,32,32,3],drains
    assert f'ARCHIVE COMPLETE REVIEW transcript={j["pins"]["whole_pin"]} point={j["pins"]["point_pin"]} high={j["pins"]["high_pin"]} root={j["pins"]["root_pin"]} state={j["pins"]["state_pin"]} proof=256 trust=50 utxos=198 headers=115 bodies=115 events=456 current=false pmt_complete=false state_applied=false' in cl
    assert f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true proof=256 trusted=56 utxo=2 chunks=5 bodies=115 rejected=false PID {s.pid}' in sl
   else:
    assert counts.get(54)==5 and counts.get(41)==1 and 43 not in counts and 57 not in counts
    assert drains==[32]*7+[24],drains
    assert 'ARCHIVE EARLY ORDINARY BODY REFUSED pruning_root_review=true no_body=true full_review=false' in cl
    assert f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true proof=256 trusted=56 utxo=2 chunks=1 bodies=0 rejected=true PID {s.pid}' in sl
  assert sorted(x.name for x in consumer.glob('*.bin'))==['archive.bin','headers.bin','metadata.bin','plan.bin']
  return dict(protocol=11,mode=mode,producer_pid=s.pid,consumer_pid=c.pid,port=port,producer_rc=s.returncode,consumer_rc=c.returncode,matched_pong=True,one_native_bidi_stream=True,app_frames=len(actual),received_counts=counts,drains=drains,early_request_refused=mode!='full',exact_actual_requests_match=True,independent_protoc_and_source_hashes_match=True,current_admission=False,pmt_complete=False,full_consensus_validation=False,state_applied=False,events=actual)
 except BaseException:
  (base/'client-debug.txt').write_bytes(out+b'\n'+cerr);(base/'server-debug.txt').write_bytes(sout+b'\n'+serr);print('actual failure',mode,'client tail',out[-1600:].decode(errors='replace'),'server tail',sout[-1600:].decode(errors='replace'),'err',cerr,serr,file=sys.stderr,flush=True);raise
 finally:stop(c);stop(s);check()
def main():
 a=argparse.ArgumentParser()
 for k in ('server','client','inputs','run-root','receipt','capture'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
 isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 j=json.loads((D/'FIXTURES.json').read_text())
 for n,k in [('archive.bin','source_pin'),('plan.bin','trust_plan_pin'),('headers.bin','ordinary_source_pin'),('metadata.bin','ordinary_metadata_pin')]:assert sha((o.inputs/n).read_bytes())==j['pins'][k]
 result={'scope':'Actual isolated native ORIGINAL Custom450 skip-PoW complete same-stream pruning bundle and ordinary IBD wire witness; no current state or historical captured peer','isolation':isolation,'fixtures_sha256':sha((D/'FIXTURES.json').read_bytes()),'producer_binary_sha256':sha(o.server.read_bytes()),'consumer_binary_sha256':sha(o.client.read_bytes()),'cases':[],'current_admission':False,'pmt_complete':False,'full_consensus_validation':False,'state_applied':False,'public_network':False}
 for m in ('full','earlybody','early'):
  x=case(o,j,m,check);result['cases'].append(x);print('actual native complete archival IBD',m,x['app_frames'],'frames',x['received_counts'],flush=True)
  if m=='full':
   capture={'scope':result['scope'],'pins':j['pins'],'point':206,'high':320,'protocol':11,'route':91,'body_route':77,'one_native_bidi_stream':True,'pruning_app_events':317,'ordinary_app_events':139,'events':x['events'],'current_admission':False,'pmt_complete':False,'full_consensus_validation':False,'state_applied':False,'actual_source_and_requests_verified':True};b=(json.dumps(capture,indent=2)+'\n').encode()
   if o.capture.exists():assert o.capture.read_bytes()==b
   else:o.capture.write_bytes(b)
   print('ACTUAL COMPLETE IBD CAPTURE READY',sha(b),flush=True)
 check();result['isolation']['pid_namespace_init']=1;result['isolation']['reverified_after_children']=True;result['actual_capture_sha256']=sha(o.capture.read_bytes());o.receipt.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()

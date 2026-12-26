#!/usr/bin/env python3
"""Independent isolated actual trusted-pruning transport witness."""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,subprocess,sys,time,runpy
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto'
sys.dont_write_bytecode=True
h=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='archive_trusted_isolation_helpers');iso=h['iso'];envelope=h['envelope'];listening=h['listening'];stop=h['stop']
sha=lambda a:hashlib.sha256(a).hexdigest()
def case(a,j,p,mode,check):
 base=a.run_root/f'v{p}-{mode}';base.mkdir();producer=base/'producer';consumer=base/'consumer';envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer)
 for role in (producer,consumer):
  for n in ('archive.bin','plan.bin'):shutil.copyfile(a.inputs/n,role/n)
 shutil.copyfile(a.inputs/f'producer{p}.bin',producer/'producer.bin')
 s=c=None;prefix=out=sout=cerr=serr=b''
 try:
  check();s=subprocess.Popen([str(a.server),str(p),mode,str(producer/'archive.bin'),str(producer/'plan.bin'),str(producer/'producer.bin')],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+300
  while time.monotonic()<end and b'\n' not in prefix:
   check()
   if s.poll() is not None:raise RuntimeError('server failed readiness '+s.stderr.read().decode(errors='replace'))
   if sel.select(timeout=.2):prefix+=os.read(s.stdout.fileno(),4096);assert len(prefix)<8192
  sel.close();line=prefix.split(b'\n',1)[0].decode();m=re.fullmatch(r'READY ARCHIVE TRUSTED 127\.0\.0\.1 (\d+) PID (\d+) plan=([0-9a-f]{64})',line);assert m,(line,prefix);port=int(m[1]);assert int(m[2])==s.pid and m[3]==j['pins']['plan_sha'] and listening(port)
  check();c=subprocess.Popen([str(a.client),str(port),str(p),mode,str(consumer/'archive.bin'),str(consumer/'plan.bin')],cwd=consumer,env=envc,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  out,cerr=c.communicate(timeout=500);rest,serr=s.communicate(timeout=45);sout=prefix+rest;check()
  assert s.returncode==0 and c.returncode==0 and not cerr and not serr,(s.returncode,c.returncode,cerr,serr,sout[-1000:])
  assert len(out)+len(sout)<2*1024*1024 and s.pid!=c.pid
  cl=out.decode().splitlines();sl=sout.decode().splitlines();assert f'ARCHIVE HANDSHAKE protocol={p} matched_pong=true' in cl
  assert f'ARCHIVE CLIENT CLOSED protocol={p} mode={mode} PID {c.pid}' in cl
  actual=[];sent=[];req=[];entry_count=0;metadata_count=0
  pro=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert pro
  for l in cl:
   if not l.startswith('EVENT '):continue
   _,direction,x=l.split(' ',2);assert direction in ('send','recv');raw=bytes.fromhex(x);f,ri,rs,b=envelope(raw);assert ri==rs==0
   subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
   actual.append(dict(direction=direction,field=f,request_id=ri,response_id=rs,sha256=sha(raw),bytes=len(raw),wire_hex=raw.hex()))
   if direction=='send':sent.append(raw)
   if direction=='recv' and f==51:entry_count+=1
   if direction=='recv' and f in (66,52):metadata_count+=1
  for l in sl:
   if l.startswith('ACTUAL REQUEST '):
    _,_,idx,x=l.split(' ',3);assert int(idx)==len(req);req.append(bytes.fromhex(x))
  assert sent==req
  drains=[int(l.split()[-1]) for l in sl if l.startswith('ACTUAL DRAIN ')]
  extra=[dict(direction='send',field=56,request_id=0,response_id=0,sha256=sha(bytes([194,3,0])),bytes=3)]
  expected=(j['cases'][str(p)] if mode=='full' else j['cases'][str(p)]+extra if mode=='late' else extra)
  assert len(actual)==len(expected),(len(actual),len(expected))
  assert all(all(x[k]==v for k,v in e.items())for x,e in zip(actual,expected))
  if mode in ('full','late'):
   assert entry_count==50 and metadata_count==(3 if p==11 else 1)
   assert drains==[24 if p==11 else 21],drains
   assert f'ARCHIVE TRUSTED REVIEW cover={j["pins"]["cover_sha"]} descriptor={j["pins"]["descriptor_sha"]} metadata=77 full=7 tail=43 current=false pmt_complete=false' in cl
   assert f'ARCHIVE SERVER CLOSED protocol={p} matched_pong=true entries=50 rejected={str(mode=="late").lower()} PID {s.pid}' in sl
   if mode=='late':assert 'ARCHIVE LATE CONTINUATION REFUSED review=false' in cl
  else:
   assert 'ARCHIVE EARLY CONTINUATION REFUSED entries=0 review=false' in cl and entry_count==metadata_count==0 and not drains
   assert f'ARCHIVE SERVER CLOSED protocol={p} matched_pong=true entries=0 rejected=true PID {s.pid}' in sl
  assert sorted(x.name for x in consumer.glob('*.bin'))==['archive.bin','plan.bin']
  return dict(protocol=p,mode=mode,producer_pid=s.pid,consumer_pid=c.pid,port=port,producer_rc=s.returncode,consumer_rc=c.returncode,matched_pong=True,app_frames=len(actual),entries=entry_count,metadata_messages=metadata_count,full_bodies=7 if mode!='early' else 0,header_only_tail=43 if mode!='early' else 0,expected_continuation_requests=0,drains=drains,unexpected_continuation_refused=mode!='full',exact_actual_requests_match=True,independent_protoc_and_source_hashes_match=True,current_admission=False,pmt_complete=False,events=actual)
 except BaseException:
  (base/'client-debug.txt').write_bytes(out+b'\n'+cerr);(base/'server-debug.txt').write_bytes(sout+b'\n'+serr);print('actual failure',p,mode,'client tail',out[-1600:].decode(errors='replace'),'server tail',sout[-1600:].decode(errors='replace'),'err',cerr,serr,file=sys.stderr,flush=True);raise
 finally:stop(c);stop(s);check()
def main():
 a=argparse.ArgumentParser()
 for k in ('server','client','inputs','run-root','receipt','capture'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
 isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 j=json.loads((D/'FIXTURES.json').read_text());assert sha((o.inputs/'archive.bin').read_bytes())==j['pins']['archive_sha'] and sha((o.inputs/'plan.bin').read_bytes())==j['pins']['plan_sha']
 for p in (10,11):assert sha((o.inputs/f'producer{p}.bin').read_bytes())==j['pins'][f'producer{p}_sha']
 r={'scope':'actual isolated native archival trusted-data witness, original reconstructed Custom450 skip-PoW, no public/current state','isolation':isolation,'fixtures_sha256':sha((D/'FIXTURES.json').read_bytes()),'producer_binary_sha256':sha(o.server.read_bytes()),'consumer_binary_sha256':sha(o.client.read_bytes()),'cases':[],'current_admission':False,'pmt_complete':False,'public_network':False}
 for p,m in ((11,'full'),(10,'full'),(11,'early'),(11,'late')):
  x=case(o,j,p,m,check);r['cases'].append(x);print('actual native archive trusted',p,m,x['app_frames'],'frames',x['entries'],'entries',flush=True)
  if p==11 and m=='full':
   capture={'scope':r['scope'],'pins':j['pins'],'point':206,'relay':657,'protocol':11,'metadata_count':77,'full_rows':j['full_rows'],'tail_rows':j['tail_rows'],'events':x['events'],'current_admission':False,'pmt_complete':False,'actual_source_and_requests_verified':True};b=(json.dumps(capture,indent=2)+'\n').encode()
   if o.capture.exists():assert o.capture.read_bytes()==b
   else:o.capture.write_bytes(b)
   print('ACTUAL TRUSTED CAPTURE READY',sha(b),flush=True)
 check();r['isolation']['pid_namespace_init']=1;r['isolation']['reverified_after_children']=True;r['actual_capture_sha256']=sha(o.capture.read_bytes());o.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

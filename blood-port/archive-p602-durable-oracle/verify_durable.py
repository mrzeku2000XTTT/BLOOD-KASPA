#!/usr/bin/env python3
"""Independent actual native333 p602 archival checkpoint crash/recovery tests."""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,signal,subprocess,sys,time,runpy
from oracle import build
H=Path(__file__).resolve().parent;P=H.parent;CAP=P/'archive-p602-ordinary-replay';sys.dont_write_bytecode=True
X=runpy.run_path(str(CAP/'verify_live.py'),run_name='prior_actual333_reference')
iso=X['iso'];envelope=X['envelope'];listening=X['listening'];stop=X['stop'];FIX=X['FIX'];S=X['S'];IDENT=X['IDENT'];SCHEMA=X['SCHEMA'];PRODUCER=X['PRODUCER'];CONSUMER=X['CONSUMER'];sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex
KEYS=('scope','archiveScope','revision','row','id','root','sequence','count','previous','digest','proofReceipt','checkpointPin','verifiedDiskRoot','canonicalRows','imageDigests','archivalOnly','currentAdmissionAllowed','activeCurrentStateWriteAllowed')
def tree(prefix):
 d={}
 for x in prefix.parent.glob(prefix.name+'-*'):
  assert x.is_file() and not x.is_symlink();d[x.name[len(prefix.name)+1:]]=x.read_bytes()
 return d
def exact(prefix,want):
 got=tree(prefix);assert got==want,(set(got)-set(want),set(want)-set(got),[(n,sha(got[n]),sha(b))for n,b in want.items()if n in got and got[n]!=b][:5]);return {n:sha(b)for n,b in sorted(got.items())}
def main():
 p=argparse.ArgumentParser()
 for n in ('server','client','inputs','prior-scope4-prefix','run-root','receipt'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--outer-namespace',required=True);a=p.parse_args();assert os.getpid()==1
 isolation,check=iso.activate(a.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 doc,objects=build();assert json.loads((H/'oracle.json').read_text())==doc
 gen=doc['generations'];cap=json.loads((CAP/'ACTUAL-P602-ORDINARY.json').read_text());assert cap['archive_state_identity']==IDENT==doc['archive_state_identity'];prior=cap['cases'][0]['actual']
 assert len(prior)==333 and sha((CAP/'ACTUAL-P602-ORDINARY.json').read_bytes())==doc['actual_capture_sha256']
 a.run_root.mkdir();store=a.run_root/'durable';store.mkdir();sp=store/'state';acc={};states=[]
 for g in gen:
  for n in g['objects']:acc[n]=objects[n]
  n='manifest-'+g['digest'];acc[n]=objects[n];states.append(dict(acc,**{'active.manifest':acc[n]}))
 assert [len(x)for x in states]==[18,35,52]
 pending=dict(states[0]);pending.update({n:objects[n]for n in gen[1]['objects'][:2]});assert len(pending)==20
 expected=[{k:g[k]for k in KEYS}for g in gen]
 prior_scope4=tree(a.prior_scope4_prefix);old4=json.loads((P/'archive-live-intermediate-reorg-oracle/VERIFICATION.json').read_text());assert {n:sha(b)for n,b in sorted(prior_scope4.items())}==next(x['state_hashes']for x in old4['cases']if x['case']=='fresh-resume') and len(prior_scope4)==86
 for n,k in [('headers.bin','source_sha256'),('metadata.bin','metadata_sha256'),('local602.bin','local_pin')]:assert sha((a.inputs/n).read_bytes())==FIX[k]
 remote=[]
 for d,x in prior:
  r=hx(x);f,_,_,b=envelope(r)
  if d and f in (64,25,60,61,41,57)and b:remote.append((r,b))
 inp=[a.client.read_bytes()]+[(a.inputs/n).read_bytes()for n in CONSUMER]
 assert all(r not in z and r.hex().encode()not in z and b not in z for r,b in remote for z in inp)
 cases=[];t0=time.monotonic()
 def one(label,action,want,rev=None,prefix=sp,old=None,kill=False,negative=None,badlocal=False):
  base=a.run_root/label;base.mkdir();producer,consumer=base/'producer',base/'consumer';es=iso.isolated_env(producer);ec=iso.isolated_env(consumer)
  for role,files in ((producer,PRODUCER),(consumer,CONSUMER)):
   for n in files:shutil.copyfile(a.inputs/n,role/n)
  if badlocal:
   f=consumer/'local602.bin';b=f.read_bytes();f.write_bytes(b[:-1]+bytes([b[-1]^1]))
  assert not(consumer/'producer.bin').exists()and not(consumer/'producer-bodies.bin').exists();before=tree(prefix)
  if old is not None:assert before==old
  s=c=None;head=out=sout=cerr=serr=b'';started=time.monotonic()
  try:
   check();s=subprocess.Popen([str(a.server),'11','full',str(producer/'archive.bin'),str(producer/'smt-context.bin'),str(producer/'producer.bin'),str(producer/'headers.bin'),str(producer/'metadata.bin'),str(producer/'producer-bodies.bin')],cwd=producer,env=es,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   with selectors.DefaultSelector()as sel:
    sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+300
    while b'\n'not in head and time.monotonic()<end:
     check();assert s.poll()is None
     if sel.select(.2):head+=os.read(s.stdout.fileno(),4096);assert len(head)<8192
   m=re.fullmatch(r'READY P602 BUNDLE 127\.0\.0\.1 (\d+) PID (\d+) point=([0-9a-f]{64})',head.split(b'\n',1)[0].decode());assert m,head
   port=int(m[1]);assert int(m[2])==s.pid and m[3]==FIX['point']and listening(port)
   args=[str(a.client),str(port),'11',action,*[str(consumer/n)for n in CONSUMER],str(prefix),'--archive-skip-pow-only']
   check();c=subprocess.Popen(args,cwd=consumer,env=ec,stdin=subprocess.PIPE if kill else subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   if kill:
    with selectors.DefaultSelector()as sel:
     sel.register(c.stdout,selectors.EVENT_READ);end=time.monotonic()+600
     while b'\nP602 DURABLE BARRIER 'not in out or not out.endswith(b'\n'):
      check();assert time.monotonic()<end and c.poll()is None
      if sel.select(.2):out+=os.read(c.stdout.fileno(),65536);assert len(out)<4*1024*1024
    line=[l[len('P602 DURABLE BARRIER '):]for l in out.decode().splitlines()if l.startswith('P602 DURABLE BARRIER {')];assert len(line)==1 and json.loads(line[0])==expected[0]
    exact(prefix,pending);assert c.poll()is None;c.kill();tail,cerr=c.communicate(timeout=30);out+=tail;assert c.returncode==-signal.SIGKILL and not cerr
   else:out,cerr=c.communicate(timeout=600)
   tail,serr=s.communicate(timeout=45);sout=head+tail;check();assert s.returncode==0 and not serr
   assert len(out)+len(sout)<4*1024*1024 and c.pid!=s.pid
   cl=out.decode().splitlines();sl=sout.decode().splitlines();assert 'ARCHIVE HANDSHAKE protocol=11 matched_pong=true'in cl
   actual=[];sent=[];requests=[];drains=[];pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
   for l in cl:
    if not l.startswith('EVENT '):continue
    _,d,x=l.split(' ',2);assert d in ('send','recv');raw=hx(x);f,ri,rs,body=envelope(raw)
    proto=subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
    assert subprocess.check_output([pro,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=proto)==raw
    direction=int(d=='recv');actual.append([direction,raw.hex()]);
    if not direction:sent.append(raw)
   for l in sl:
    if l.startswith('ACTUAL REQUEST '):
     _,_,i,x=l.split(' ',3);assert int(i)==len(requests);requests.append(hx(x))
    elif l.startswith('ACTUAL DRAIN '):drains.append(int(l.split()[-1]))
   assert actual==prior and len(actual)==333 and sent==requests and len(sent)==11 and drains==[32]*7+[23]
   wire=f'P602 ORDINARY WIRE COMPLETE transcript={FIX["combined_pin"]} point={FIX["point"]} root={FIX["point_root"]} smt={json.loads((P/"archive-p602-proof-state-loopback/FIXTURES.json").read_text())["pins"]["smt_root"]} proofs=256 utxo=987 lanes=2 headers=55 bodies=55 events=333 current=false'
   marker=f'P602 ARCHIVE STATE identity={IDENT} local={FIX["local_pin"]} low={FIX["point_root"]} high={FIX["high_root"]} sequence={FIX["high_sequence"]} state={S["states"]["657"]["state_digest"]} suffix={X["SD"]} contexts={S["context_digest"]} count=1096 localBodies=602 bodies=55 accepted=155 own=55 fees=234 storage=224 compute=315580 transient=195920 archive=true trustedMissing=true current=false'
   assert wire in cl
   if badlocal:assert marker not in cl
   else:assert marker in cl and cl.index(wire)<cl.index(marker)
   lines=[json.loads(l[len('P602 DURABLE STATE '):])for l in cl if l.startswith('P602 DURABLE STATE {')]
   if kill:assert not lines and cl.index(marker)<next(i for i,l in enumerate(cl)if l.startswith('P602 DURABLE BARRIER {'))
   elif negative:
    assert c.returncode==1 and negative in cerr.decode()and not lines,(c.returncode,cerr,lines);assert tree(prefix)==before
   else:
    assert c.returncode==0 and not cerr and lines==[expected[rev]],(c.returncode,cerr,lines,expected[rev]);assert f'P602 CLIENT CLOSED protocol=11 mode={action} PID {c.pid}'in cl and cl.index(marker)<next(i for i,l in enumerate(cl)if l.startswith('P602 DURABLE STATE {'))
   hashes=exact(prefix,want)
   assert sorted(n.name for n in consumer.glob('*.bin'))==sorted(CONSUMER)
   (base/'client.log').write_bytes(out);(base/'server.log').write_bytes(sout)
   z=dict(case=label,action=action,consumer_pid=c.pid,producer_pid=s.pid,consumer_code=c.returncode,actual_events=333,actual_direction_and_frame_digest=sha(json.dumps(actual,separators=(',',':')).encode()),actual_producer_requests_match=True,actual_protoc_roundtrip=True,actual_sigkill=kill,archive_state_identity=IDENT if not badlocal else None,state_status=expected[0]if kill else(lines[0]if lines else None),state_files=len(hashes),state_hashes=hashes,bytes_unchanged=before==want,stderr=cerr.decode(errors='replace')[:1000],current_admission_allowed=False,active_current_state_write_allowed=False,elapsed_seconds=round(time.monotonic()-started,3));cases.append(z);print('PASS actual333',label,c.returncode,len(hashes),flush=True)
  except BaseException:
   (base/'client-debug.txt').write_bytes(out+b'\n'+cerr);(base/'server-debug.txt').write_bytes(sout+b'\n'+serr);print('FAIL',label,out[-2200:].decode(errors='replace'),cerr,sout[-1000:].decode(errors='replace'),serr,file=sys.stderr,flush=True);raise
  finally:stop(c);stop(s);check()
 one('kill-stage','seed-stage',pending,old={},kill=True)
 one('fresh-resume','run',states[1],1,old=pending)
 one('cold-high','status',states[1],1,old=states[1])
 one('inverse','reverse',states[2],2,old=states[1])
 one('cold-inverse','status',states[2],2,old=states[2])
 one('inverse-idempotent','reverse',states[2],2,old=states[2])
 one('stale-forward','run',states[2],negative='P602 durable forward stale',old=states[2])
 def clone(label,data):
  d=a.run_root/label;d.mkdir();pre=d/'state'
  for n,b in data.items():(d/(pre.name+'-'+n)).write_bytes(b)
  return pre
 damaged=dict(states[2]);n='manifest-'+gen[0]['digest'];b=damaged[n];damaged[n]=bytes([b[0]^1])+b[1:];p0=clone('damaged-old-copy',damaged)
 one('corrupt-old-manifest','status',damaged,prefix=p0,old=damaged,negative='P602 durable checkpoint refused')
 legacy=clone('actual-prior-scope4-copy',prior_scope4);one('valid-scope4-refused','run',prior_scope4,prefix=legacy,old=prior_scope4,negative='P602 durable checkpoint refused')
 empty=clone('wrong-local-empty',{});one('wrong-local-refused','run',{},prefix=empty,old={},negative='archive context refused: Local',badlocal=True)
 exact(sp,states[2]);assert tree(a.prior_scope4_prefix)==prior_scope4;check();isolation['pid_namespace_init']=1;isolation['reverified_after_children']=True
 result=dict(scope='actual native333 original archive scope5 durable p602 checkpoint inverse and crash/restart, no current',case_count=len(cases),cases=cases,actual_sigkill_count=1,original_route=doc['route'],generations=gen,actual_capture_sha256=doc['actual_capture_sha256'],source_oracle_sha256=sha((H/'oracle.json').read_bytes()),client_sha256=sha(a.client.read_bytes()),server_sha256=sha(a.server.read_bytes()),remote_response_absence_count=len(remote),final_exact_files=len(states[2]),prior_scope4_unchanged=True,public_network=False,active_current_state_write_allowed=False,current_admission_allowed=False,isolation=isolation,elapsed_seconds=round(time.monotonic()-t0,3))
 a.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS native scope5 p602 durable exact endpoints and crash/restart',len(cases),flush=True)
if __name__=='__main__':main()

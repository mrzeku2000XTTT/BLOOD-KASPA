"""Actual cold archive boot selection and typed native readiness, unchanged persisted stores and no new current authority."""
from pathlib import Path
import sys,os,json,hashlib,subprocess as sp,argparse,time,re,socket
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--configured-package',type=Path,required=True);a,rest=p.parse_known_args();C=a.configured_package.resolve();sha=lambda b:hashlib.sha256(b).hexdigest();assert sha((C/'SOURCE-SHA256.txt').read_bytes())=='71aa3138efcd383cb346257e6781588eb0c1f160eb257ec32b3f4e326352ca2a'
for line in (C/'SOURCE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha((C/n).read_bytes())==h,n
# Reuse existing exact previous real native store and official independent
# client/oracle setup only. It checks prior native acquisition/journal receipts,
# physical object hashes, real recorded candidate, and fresh net namespace.
argv=sys.argv;sys.argv=[str(C/'verify_live.py')]+rest;src=(C/'verify_live.py').read_text();assert src.count('\nfor rev in (1,2):\n')==1;src=src.split('\nfor rev in (1,2):\n')[0];j={'__file__':str(C/'verify_live.py')};exec(compile(src,str(C/'verify_live.py'),'exec'),j);sys.argv=argv
v=j['v'];W=j['W'];U=j['U'];args=j['args'];binary=j['binary'];g=j['g'];D=v['D'];copies=j['copies'];maps=j['maps'];want=j['want'];local=j['local'];extra=j['extra'];iso=j['iso'];check_all=j['check_all'];wait_line=j['wait_line'];custom_req=j['custom_req'];custom_reply=j['custom_reply'];rpc_call=j['rpc_call'];status_codes=j['status_codes'];rows=j['rows'];cg=j['cg'];listeners=j['listeners'];scope='custom450-cold-archive-v11';original=v['orig'];candidate=v['obs'];tests=[];processes=[]

def no_listeners():assert listeners(os.getpid())==set();check_all()
def snapshot(prefix):
 result={}
 for f in prefix.parent.glob(prefix.name+'-*'):
  if f.is_symlink():result[f.name]=('link',os.readlink(f))
  else:assert f.is_file();result[f.name]=('file',sha(f.read_bytes()))
 return result

def clone(name,rev=2,active=None,all_objects=False):
 d=W/name;d.mkdir();prefix=d/'joint';source=set(D['immutable_objects'])if all_objects else set(want[rev])-{'active.manifest'}
 for k in sorted(source):(d/('joint-'+k)).write_bytes(original[k])
 marker=g[rev]['jointGeneration']if active is None else g[active]['jointGeneration'];(d/'joint-active.manifest').write_bytes(original['joint-manifest-'+marker]);return prefix

def command(action,cp,joint,l=local,x=extra,scopearg='--scope='+scope,more=()):
 return [str(binary),action,str(cp),str(joint),str(l),str(x),'--archive-skip-pow-read-only-copy',scopearg,*more]
def expected_status(rev=None,reason=None):
 ready=rev is not None
 archive=None;genesis=None
 if ready:
  z=g[rev];genesis=rows[0]['header']['hash'];archive=dict(archiveScope=6,generationRevision=rev,generationDigest=z['jointGeneration'],sourcePin=D['source_pin'],checkpointPin=z['checkpointPin'],stateGeneration=z['digest'],target=z['id'],targetRow=z['row'],utxoRoot=z['root'],sequence=z['sequence'],selectedHeight=z['highest'],utxoRows=z['count'],archiveVerifiedRows=321,proofReceipt=D['archive_proof_identity'],pathPin=z['pathPin'],recordedCandidateGeneration=cg['digest'])
 return dict(event='state-readiness',mode='offline-cold-archive',origin='ReadOnly',scope=scope,phase='ArchiveReadyReadOnly'if ready else'ArchiveBlocked',archiveReady=ready,archiveGenesis=genesis,genesisVerified=ready,localKnownStatusRows=None,lifecycleDigest=None,epoch=None,cleanShutdown=None,intentReconciled=False,archive=archive,dependencyContext=None,localListenersOpened=False,blocker=reason,synced=False,currentAdmissionAllowed=False,currentActiveUtxo=False,networkStarted=False,historicalRoutesReplayOnly=True)
def invoke(name,cmd,cp,joint,rev=None,reason=None,changed_inputs=(),expect3=False):
 no_listeners();base=W/('call-'+name);base.mkdir();env=iso['isolated_env'](base/'env');before=snapshot(joint);co=snapshot(cp);extra_before=[(f,sha(f.read_bytes()))for f in changed_inputs]
 z=sp.run(cmd,cwd=base,env=env,capture_output=True,text=True,timeout=180)
 if expect3:assert z.returncode==3 and not z.stdout,(name,z.returncode,z.stdout,z.stderr);doc=None
 else:
  assert z.returncode==(0 if rev is not None else 2) and not z.stderr,(name,z.returncode,z.stdout,z.stderr);doc=json.loads(z.stdout);assert doc==expected_status(rev,reason),(name,doc,expected_status(rev,reason))
 assert snapshot(joint)==before and snapshot(cp)==co and all(sha(f.read_bytes())==h for f,h in extra_before);no_listeners();tests.append(dict(case=name,exit=z.returncode,archive_revision=rev,blocker=reason,exact_daemon_readonly_status=doc is not None,no_listener=True,unchanged=True,actual_report=doc));print('boot',name,'exit',z.returncode,'revision',rev,'blocker',reason,flush=True)

# Valid independently pinned active high and inverse. A high active marker
# with all later inverse immutable objects physically present still selects
# high: no directory scan, no optimistic newest-generation adoption.
invoke('high-status',command('boot-status',maps[1],copies[1]),maps[1],copies[1],rev=1)
invoke('inverse-status',command('boot-status',maps[2],copies[2]),maps[2],copies[2],rev=2)
orphans=clone('high-with-orphan-inverse',2,1,True);assert len(snapshot(orphans))==156
invoke('high-active-not-orphan-inverse',command('boot-status',maps[1],orphans),maps[1],orphans,rev=1)
# Deliberately incomplete/corrupt private copies; source origin still exact
# actual native data. Negative boot calls exercise the real serve entry,
# not only a preparatory status call, and must never open listeners.
def refuse(name,prefix,why,cp=maps[1],l=local,x=extra,changed=()):invoke(name,command('serve-stored-archive',cp,prefix,l,x,more=('1','--listen=127.0.0.1:0','--rpclisten=127.0.0.1:0')),cp,prefix,reason=why,changed_inputs=changed)
missing=clone('missing-pointer',1);(missing.parent/'joint-active.manifest').unlink();refuse('missing-active-pointer',missing,'MissingArchivePointer')
# Reconstruct exact previous measured 78-file partial forward stage: low
# marker still active, immutable future redo files only. No completion fallback.
partial=W/'prior-staged-partial';partial.mkdir();pj=partial/'joint';low=g[0];hi=g[1];names=set(low['stateObjects']+low['changedMapObjects']+['manifest-'+low['digest'],'joint-manifest-'+low['jointGeneration']]+hi['stateObjects']+['manifest-'+hi['digest'],hi['changedMapObjects'][0]])
for n in names:(partial/('joint-'+n)).write_bytes(original[n])
(partial/'joint-active.manifest').write_bytes(original['joint-manifest-'+low['jointGeneration']]);assert len(snapshot(pj))==78;refuse('verified-old-active-partial-forward',pj,'PartialArchiveGeneration')
missingobj=clone('missing-prior-object',1);(missingobj.parent/('joint-'+g[0]['stateObjects'][0])).unlink();refuse('missing-required-prior-object',missingobj,'MissingArchiveObject')
corruptobj=clone('corrupt-prior-object',1);f=corruptobj.parent/('joint-'+g[0]['stateObjects'][0]);b=f.read_bytes();f.write_bytes(b[:-1]+bytes([b[-1]^1]));refuse('corrupt-required-prior-object',corruptobj,'CorruptArchive')
corrupt=clone('corrupt-marker',1);f=corrupt.parent/'joint-active.manifest';b=f.read_bytes();f.write_bytes(b[:-1]+bytes([b[-1]^1]));refuse('corrupt-active-checksum',corrupt,'CorruptArchive')
forge=clone('forged-state-marker',1);f=forge.parent/'joint-active.manifest';b=bytearray(f.read_bytes());b[88]^=1;b[-32:]=hashlib.sha256(b[:-32]).digest();f.write_bytes(b);refuse('self-consistent-wrong-state-pin',forge,'ArchiveBinding')
foreign=clone('foreign-scope-marker',1);f=foreign.parent/'joint-active.manifest';b=bytearray(f.read_bytes());b[:8]=b'KBVJMAP1';b[-32:]=hashlib.sha256(b[:-32]).digest();f.write_bytes(b);refuse('foreign-archive-scope-marker',foreign,'CorruptArchive')
symlink=clone('symlink-active-pointer',1);f=symlink.parent/'joint-active.manifest';f.unlink();f.symlink_to('joint-joint-manifest-'+g[1]['jointGeneration']);refuse('same-byte-symlink-active-pointer',symlink,'MissingArchiveObject')
cd=W/'partial-candidate';cd.mkdir();cp=cd/'candidate';
for k,b in candidate.items():(cd/('candidate-'+k)).write_bytes(b)
(cd/'candidate-candidate-active').unlink();refuse('missing-recorded-candidate-marker',copies[1],'RecordedCandidate',cp)
bad_l=W/'bad-local.bin';b=local.read_bytes();bad_l.write_bytes(b[:-1]+bytes([b[-1]^1]));refuse('wrong-local-prefix',copies[1],'LocalSource',l=bad_l,changed=(bad_l,))
bad_x=W/'bad-companion.bin';b=extra.read_bytes();bad_x.write_bytes(b[:-1]+bytes([b[-1]^1]));refuse('wrong-local-only-companion',copies[1],'LocalCompanion',x=bad_x,changed=(bad_x,))
invoke('current-scope-refused',command('serve-stored-archive',maps[1],copies[1],scopearg='--scope=testnet-10',more=('1','--listen=127.0.0.1:0','--rpclisten=127.0.0.1:0')),maps[1],copies[1],expect3=True)
invoke('caller-generation-argument-refused',command('boot-status',maps[1],copies[1],more=(g[2]['jointGeneration'],)),maps[1],copies[1],expect3=True)

# Actual existing same-process peer/status service starts at each selected
# active archive without any supplied generation pin tape. The previous
# peer handshake is reused unchanged; no new negotiation or GetBlock tests.
services=[]
def launch(label,cp,prefix,rev):
 no_listeners();home=W/label;home.mkdir();out=home/'stdout';err=home/'stderr';env=iso['isolated_env'](home/'env');cmd=command('serve-stored-archive',cp,prefix,more=('1','--listen=127.0.0.1:0','--rpclisten=127.0.0.1:0'))
 with out.open('wb')as so,err.open('wb')as se:child=sp.Popen(cmd,cwd=home,env=env,stdout=so,stderr=se,stdin=sp.DEVNULL,start_new_session=True)
 processes.append(child);z=g[rev];pin=z['jointGeneration'];m=wait_line(child,out,rf'^CONFIGURED COLD READY 127\.0\.0\.1 P2P (\d+) RPC (\d+) PID {child.pid} REV {rev} JOINT {pin} SCOPE {scope} archivalOnly=true currentAdmission=false$');pp,rp=map(int,m.groups());assert pp!=rp and min(pp,rp)>1023 and listeners(child.pid)=={pp,rp}
 # Preflight readiness must have been emitted before actual socket readiness.
 lines=out.read_text().splitlines();assert json.loads(lines[0])==expected_status(rev) and lines[1].startswith('CONFIGURED COLD READY ');return child,home,out,err,pp,rp
try:
 for rev in (1,2):
  cp=maps[rev];prefix=copies[rev];before=snapshot(prefix);co=snapshot(cp);child,home,out,err,pp,rp=launch('serve-'+str(rev),cp,prefix,rev)
  pc=[sys.executable,str(C/'peer_client.py'),'--port',str(pp),'--upstream',str(U),'--protoc',str(args.protoc),'--case','hello_only','--root',str(home/'peer')];
  if args.grpc_site:pc+=['--grpc-site',str(args.grpc_site.resolve())]
  q=sp.run(pc,cwd=home,capture_output=True,text=True,timeout=90,env=dict(os.environ));assert q.returncode==0 and not q.stderr, (q.returncode,q.stdout,q.stderr);pr=json.loads(q.stdout);assert pr['matched_pong'] and pr['client_pid']!=child.pid
  wait_line(child,out,rf'^CONFIGURED COLD PEER CLOSED PID {child.pid} pong=true rejected=false archivalOnly=true currentAdmission=false$');pin=g[rev]['jointGeneration'];code,res=rpc_call(rp,'/blood.archive.v1.ColdChainArchive/ReadStatus_'+pin,[custom_req(pin,1)]);assert code==status_codes[0] and res==[custom_reply(rev,1)]
  wait_line(child,out,rf'^CONFIGURED COLD RPC CLOSED PID {child.pid} ROUND 1 archivalOnly=true currentAdmission=false$');assert child.wait(timeout=60)==0 and not err.read_text();assert snapshot(prefix)==before and snapshot(cp)==co;no_listeners();services.append(dict(case='boot-to-existing-service',revision=rev,server_pid=child.pid,exact_ready_before_listener=True,exact_existing_peer=pr,exact_rpc_status=sha(res[0]),no_caller_pin_tape=True,unchanged=True));print('actual boot selected',rev,'same existing native status service verified',flush=True)
 # Deliberate external test-only replacement of active marker on separate
 # high-with-orphans copy after boot readiness. Existing service must refuse
 # before peer handshake, never silently change active generation mid-run.
 changing=clone('changed-after-readiness-copy',2,1,True);child,home,out,err,pp,rp=launch('changed-after-ready',maps[1],changing,1);f=changing.parent/'joint-active.manifest';assert sha(f.read_bytes())==g[1]['jointGeneration'];f.write_bytes(original['joint-manifest-'+g[2]['jointGeneration']]);after=snapshot(changing)
 with socket.create_connection(('127.0.0.1',pp),timeout=10)as s:
  s.settimeout(60)
  try:b=s.recv(4096)
  except ConnectionResetError:b=b''
  assert not b
 assert child.wait(timeout=90)==2 and 'ColdArchiveBinding' in err.read_text() and 'CONFIGURED COLD PEER CLOSED'not in out.read_text() and snapshot(changing)==after;no_listeners();services.append(dict(case='changed-active-after-ready',initial_revision=1,actual_changed_pointer_revision=2,server_exit=2,no_peer_bytes=True,no_fallback=True,unchanged_after_external_test_mutation=True));print('boot-pinned active generation changed, refused before first peer bytes',flush=True)
finally:
 for c in processes:
  if c.poll()is None:c.kill();c.wait(timeout=20)
no_listeners();receipt=dict(scope='Actual cold archive active-pointer startup, previous native original daemon read-only readiness contract and unchanged configured status service; no current/public state',native_binary_sha256=sha(binary.read_bytes()),actual_native_status_checks=len(tests),valid_readonly_status=sum(r['archive_revision']is not None for r in tests),blocked_prelistener=sum(r['exit']!=0 for r in tests),services=services,tests=tests,live_service_starts=2,changed_after_ready_refused=True,no_caller_generation_tape=True,no_orphan_latest_fallback=True,original_state_unchanged=True,archive_and_candidate_copies_unchanged=True,current_authority=False,current_state_write=False,public_peer=False,peer_dialed=False,read_only=True)
(W/'boot-receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print('PASS',len(tests),'native readiness/preflight calls, two real existing configured startups, active generation change refused',flush=True)

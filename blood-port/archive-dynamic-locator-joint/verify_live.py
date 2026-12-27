"""Actual acquired archival proof -> unchanged scope6 durable owner; exact prior independent physical oracle."""
from pathlib import Path
import os,sys,json,hashlib,struct,subprocess as sp,time,signal,runpy,argparse,shutil
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--admission-package',required=True,type=Path);p.add_argument('--candidate-binary',type=Path);p.add_argument('--cold-binary',type=Path);a,rest=p.parse_known_args()
Q=a.admission_package.resolve();assert hashlib.sha256((Q/'SOURCE-SHA256.txt').read_bytes()).hexdigest()=='2f5871a6185cbc4777a36fe3c7ecd996d433e80b42bac6194c91ca2d4c0d2333'
sha=lambda b:hashlib.sha256(b).hexdigest()
for line in (Q/'SOURCE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha((Q/n).read_bytes())==h
# Use the verified exact reconstruction and isolated native independent peer,
# not the previous seven scenario execution. This also checks the new writer
# still does not contain the future remote transcript bytes.
argv=sys.argv;sys.argv=[str(Q/'verify_live.py')]+rest;src=(Q/'verify_live.py').read_text();assert src.count('\nrec=[]\n')==1;src=src.split('\nrec=[]\n')[0];g={'__file__':str(Q/'verify_live.py')};exec(compile(src,str(Q/'verify_live.py'),'exec'),g);sys.argv=argv
W=g['W'];M=g['M'];binary=g['a'].binary.resolve();archive=g['archive'];acquisition=g['acquisition'];base=g['events'];reset=g['restart'];prefix=g['prefix'];side=g['supp'];bad=g['bad'];iso=g['iso'];check=g['check_routes'];listen=g['listen'];hx=bytes.fromhex;le=lambda n,w=8:n.to_bytes(w,'little')
J=M/'archive-dynamic-joint-replay';assert sha((J/'oracle.json').read_bytes())=='adc1e6c23597398e2b0559f63194153e80d6acc86804c5753a8d8d9603180055'
D=J/'oracle.json';doc=json.loads(D.read_text());G=doc['generations'];oracle=doc['immutable_objects'];assert len(oracle)==155
keys=('scope','archiveScope','revision','row','id','root','sequence','count','previous','digest','proofReceipt','checkpointPin','verifiedDiskRoot','canonicalRows','imageDigests','jointGeneration','jointPrevious','stateGeneration','chainSource','pathPin','highest','mapImageDigests','mapRemoved','mapAdded','changedMapPages','removedIdsAbsent','common','removed','added','localExtraRow','localExtraSelected','archivalOnly','currentAdmissionAllowed','activeCurrentStateWriteAllowed');statuses=[{k:r[k]for k in keys}for r in G]
acc=set();expected=[]
for r in G:
 acc.update(r['stateObjects']+r['changedMapObjects']+['manifest-'+r['digest'],'joint-manifest-'+r['jointGeneration']]);expected.append(dict({n:oracle[n]for n in sorted(acc)},**{'active.manifest':r['jointGeneration']}))
assert [len(s)for s in expected]==[60,108,156]
pending=dict(expected[0]);pending.update({n:oracle[n]for n in G[1]['stateObjects']+['manifest-'+G[1]['digest'],G[1]['changedMapObjects'][0]]});assert len(pending)==78
physical_src=M/'archive-intermediate-joint-reader/physical_oracle.py';mu_src=M/'archive-ibd-durable-state/oracle.py';assert sha(physical_src.read_bytes())=='7df5610e263ce5c8555d5d8767f78e676eaede071023f9bc3156bc7be4d37bb5';assert sha(mu_src.read_bytes())=='4fb6b235eb23da2b11ee836308699c6f738855e35473ab37096e41ba5901bac5'
physical=runpy.run_path(str(physical_src),run_name='original_physical_decoder');mu=runpy.run_path(str(mu_src),run_name='original_muhash_decoder')
def tree(p):return physical['tree'](p)
def hashes(p):return {n:sha(b)for n,b in tree(p).items()}
def exact(p,want):
 act=hashes(p);assert act==want,(len(act),len(want),sorted(set(act)^set(want)),[(k,act[k],v)for k,v in want.items()if k in act and act[k]!=v][:4]);return act
store=W/'store';store.mkdir();joint=store/'joint';records=[];recorded=None

def run(name,action,sched,before,after,revision=None,kill=False,wrong=None,path=joint,companion=side):
 global recorded
 exact(path,before);server,executor,port,seen,errors=listen(sched);home=W/name;home.mkdir(exist_ok=False);env=iso['isolated_env'](home/'env');out=home/'stdout';err=home/'stderr'
 with out.open('wb')as so,err.open('wb')as se:
  q=sp.Popen([str(binary),str(port),str(prefix),'full',str(companion),action,str(path),'--archive-skip-pow-only'],cwd=home,env=env,stdin=sp.PIPE if kill else sp.DEVNULL,stdout=so,stderr=se,start_new_session=True)
  try:
   if kill:
    end=time.monotonic()+240
    while time.monotonic()<end and q.poll()is None:
     lines=out.read_text().splitlines();bar=[json.loads(l[len('DYNAMIC JOINT BARRIER '):])for l in lines if l.startswith('DYNAMIC JOINT BARRIER ') and l.endswith('}')]
     if bar:
      assert bar==[statuses[0]];break
     time.sleep(.05)
    else:raise AssertionError(('No stage barrier',q.poll(),out.read_text()[-1500:],err.read_text()))
    exact(path,after);q.kill();assert q.wait(timeout=30)==-signal.SIGKILL
   else:assert q.wait(timeout=240)==(1 if wrong else 0),(name,q.returncode,out.read_text()[-2000:],err.read_text())
  finally:
   if q.poll() is None:q.kill();q.wait(timeout=30)
   server.stop(grace=0).wait(5);executor.shutdown(wait=True)
 lines=out.read_text().splitlines();errors_text=err.read_text();assert not errors,(name,errors);wire=[(l.split()[1],hx(l.split()[2]))for l in lines if l.startswith('EVENT ')];assert wire==seen==sched,(name,len(wire),len(seen),len(sched))
 if sched==base and recorded is None:recorded=wire # raw actual native observed, not independent oracle bytes
 assert any('DYNAMIC HANDSHAKE 11 matched_pong=true' in l for l in lines) and any('DYNAMIC ACQUIRED '+acquisition in l for l in lines)
 assert any('LOCATOR SOURCE BOUND reset='+str(0 if sched==base else 1)+' zoom=4' in l for l in lines)
 if wrong=='Complement':assert archive not in lines
 else:assert archive in lines
 state=[json.loads(l[len('DYNAMIC JOINT STATE '):])for l in lines if l.startswith('DYNAMIC JOINT STATE ')]
 if kill:assert not errors_text and not state
 elif wrong:assert wrong in errors_text and not state,(name,wrong,errors_text)
 else:assert not errors_text and state==[statuses[revision]],(name,len(state),errors_text)
 exact(path,after);check();assert prefix.read_bytes()==g['local'] and side.read_bytes()==g['extra'];r=dict(case=name,action=action,native_process_exit=q.returncode,actual_sigkill=kill,restarts=0 if sched==base else 1,network_events=len(wire),exact_acquired_wire=True,original_archive_proof=wrong!='Complement',rows=None if revision is None else G[revision]['count'],joint_generation=None if revision is None else G[revision]['jointGeneration'],active_files=len(after),expected_bytes_exact=True,refused=wrong is not None,unchanged=before==after);records.append(r);print(name,q.returncode,'events',len(wire),'exact files',len(after),flush=True)
# Old pointer must remain active after a real kill at durable forward barrier.
run('kill-after-reset','seed-stage',reset,{},pending,0,True)
run('cold-old-requalified','status',base,pending,pending,0)
run('fresh-reset-resume','run',reset,pending,expected[1],1)
run('cold-high-requalified','status',base,expected[1],expected[1],1)
run('wrong-complement-no-write','run',reset,expected[1],expected[1],wrong='Complement',companion=bad)
# Prove every original redo and map object physically decodable, recompute
# independent original MuHash and selected-chain maps from preserved bytes.
def decode(p,upto):
 actual=tree(p);summ=[];all_rows=[];all_maps=[]
 for z in G[:upto+1]:
  rev=z['revision'];m=actual['manifest-'+z['digest']];j=actual['joint-manifest-'+z['jointGeneration']]
  assert m[:8]==b'KBBSH001' and m[16]==6 and len(m)==801 and sha(m)==z['digest'] and j[:8]==b'KBDJMAP1' and sha(j)==z['jointGeneration'] and j[24:56].hex()==doc['source_pin'] and j[56:88].hex()==doc['archive_proof_identity'] and j[88:120].hex()==z['digest'] and j[120:152].hex()==z['checkpointPin'] and j[152:184].hex()==z['pathPin']
  rows=[]
  for i,n in enumerate(z['stateObjects']):
   image,rs=physical['unpack_redo'](actual[n],rev);assert sha(image)==z['imageDigests'][i]
   for k,v in rs.items():
    assert 34<=len(k)<=37 and k[0]==27 and k[1]>>4==i and (len(k)==34 or k[-1]!=0)
    tx=k[1:33];ix=int.from_bytes(k[33:],'little');amt,sv,n=struct.unpack_from('<QHQ',v,0);script=v[18:18+n];daa,coin=struct.unpack_from('<QB',v,18+n);assert len(v)==28+n and v[-1]==0 and coin in (0,1)
    rows.append(tx+struct.pack('<IQQBHQ',ix,daa,amt,coin,sv,n)+script)
  canon=sorted(rows,key=lambda x:x[:36]);assert len(set(x[:36]for x in canon))==len(canon)==z['count'] and mu['muhash'](canon)==z['root'];all_rows.append(canon)
  fm={};rm={};tip=None
  for i,e in enumerate(z['mapPages']):
   image,rs=physical['unpack_redo'](actual['chain-page-'+e['digest']],e['revision']);assert sha(image)==e['image']==z['mapImageDigests'][i] and len(rs)==e['count']
   for k,v in rs.items():
    if k==b'\x16':assert i==0 and tip is None and len(v)==8;tip=int.from_bytes(v,'little')
    elif k[0]==20:assert i<40 and len(k)==9 and len(v)==32;n=int.from_bytes(k[1:],'little');assert n//128==i and n not in fm;fm[n]=v.hex()
    elif k[0]==21:assert i>=40 and len(k)==33 and len(v)==8 and 40+(k[1]>>2)==i;n=k[1:].hex();assert n not in rm;rm[n]=int.from_bytes(v,'little')
    else:raise AssertionError(k.hex())
  ids=z['selectedIDs'];assert tip==z['highest']==len(ids)-1 and fm==dict(enumerate(ids)) and rm=={v:i for i,v in enumerate(ids)} and g['ids'][319].hex() not in rm;all_maps.append((fm,rm));summ.append(dict(revision=rev,original_row=z['row'],canonical_utxos=len(canon),muhash=z['root'],selected_records=len(ids),physical_row_digest=sha(b''.join(le(len(x))+x for x in canon))))
 if upto==2:assert all_rows[0]==all_rows[2] and all_maps[0]==all_maps[2]
 assert tree(p)==actual;return summ
high_decode=decode(joint,1)
# Native no-network cold reader, using the previously existing recorded-only
# journal to capture actual normal fresh observed wire (not reset prefix).
# Distinct old recorded prefix type does NOT claim a new live observation.
cold=[]
if a.candidate_binary or a.cold_binary:
 assert a.candidate_binary and a.cold_binary and recorded is not None and recorded==base
 cb=a.candidate_binary.resolve();rb=a.cold_binary.resolve();C=M/'archive-dynamic-candidate-journal';R=M/'archive-dynamic-joint-cold-reader'
 assert sha((C/'oracle.json').read_bytes())=='ee2f266660eceb6de57231599d3209f97713f42f3804ea66dc7e681d3fc7c62a';assert sha((R/'make_query.py').read_bytes())=='30e0125b4f2d50f0209a1a07f8166f9003e15fda5100f74468fdab327046071f'
 co=json.loads((C/'oracle.json').read_text());stops=co['stops'];generations=co['generations'];assert stops==[0,1,3,10,12,18,24,25,28,33,60,87,114,146]
 root=W/'cold-work';root.mkdir();candidate=root/'observed';env=iso['isolated_env'](root/'env')
 # No native writer/peer sockets are active when running these local clients.
 def invoke(args):
  z=sp.run([str(cb)]+args,cwd=root,env=env,capture_output=True,timeout=180);assert z.returncode==0 and not z.stderr,(z.returncode,z.stderr,z.stdout[-800:]);return json.loads(z.stdout)
 q=invoke(['init',str(candidate),str(prefix),'--archive-candidate-only']);assert q['generation']==generations[0]
 for k in range(1,len(stops)):
  d=recorded[stops[k-1]:stops[k]];tape=root/'actual-observed-delta.bin';tape.write_bytes(b'KBDOBS01'+le(len(d),2)+b''.join(bytes([direction=='recv'])+le(len(b),4)+b for direction,b in d));q=invoke(['advance',str(candidate),str(prefix),generations[k-1]['digest'],str(tape),'--archive-candidate-only']);assert q['generation']==generations[k]
 assert hashes(candidate)==co['final_file_hashes'] and len(hashes(candidate))==157
 gen=generations[-1]['digest'];assert gen=='5b93c11b8e8a1271620254bb55d7b0d04be49321e9a28ee771e06d61302accce'
 def cold_read(rev,bad_side=False):
  query=root/'query.bin';qf=root/'queries.json';qf.write_text(json.dumps([['status'],['chainPage',0,128],['utxoPage',0,128]]));z=G[rev];old=hashes(joint);c_before=hashes(candidate)
  sp.check_call([sys.executable,str(R/'make_query.py'),'--candidate',gen,'--active',z['jointGeneration'],'--joint',z['jointGeneration'],'--state',z['digest'],'--checkpoint',z['checkpointPin'],'--revision',str(rev),'--queries',str(qf),'--out',str(query)],cwd=root,env=env)
  s=sp.run([str(rb),'query',str(candidate),str(joint),str(prefix),str(bad if bad_side else side),str(query),'--archive-skip-pow-only'],cwd=root,env=env,capture_output=True,text=True,timeout=240)
  assert hashes(joint)==old and hashes(candidate)==c_before;check()
  if bad_side:assert s.returncode!=0 and not s.stdout,(s.returncode,s.stdout[:1000],s.stderr);cold.append(dict(revision=rev,native_exit_code=s.returncode,refused_wrong_companion=True,unchanged=True));return
  assert s.returncode==0 and not s.stderr,(s.returncode,s.stdout[:1000],s.stderr)
  data=[json.loads(l)for l in s.stdout.splitlines()];assert len(data)==3 and [v['kind']for v in data]==['status','chainPage','utxoPage']
  for v in data:
   assert v['candidateGeneration']==gen and v['jointGeneration']==z['jointGeneration'] and v['stateGeneration']==z['digest'] and v['checkpointPin']==z['checkpointPin'] and v['root']==z['root'] and v['sequence']==z['sequence'] and v['utxoRows']==z['count'] and v['highest']==z['highest'] and v['archivalOnly'] and v['recordedCandidateOnly'] and not v['actualLiveReceiveClaim'] and not v['currentAdmissionAllowed'] and not v['activeCurrentStateWriteAllowed'] and not v['currentSpendabilityKnown']
  assert data[0]['proofReceipt']==doc['archive_proof_identity'] and data[0]['chainSource']==doc['source_pin'] and [v['jointGeneration']for v in data[0]['history']]==[r['jointGeneration']for r in G[:rev+1]]
  assert data[1]['entries']==[{'height':i,'id':x}for i,x in enumerate(z['selectedIDs'])] and data[1]['returned']==len(z['selectedIDs']) and data[1]['nextOffset'] is None
  # Compare cold native UTXO page against independent physical decoder, not
  # only root/status strings. The immutable bytes already matched all oracle
  # hashes; reconstruct the canonical records directly from actual redo images.
  rr=[];stored=tree(joint)
  for n in z['stateObjects']:
   _,rs=physical['unpack_redo'](stored[n],rev)
   for k,v in rs.items():
    amt,sv,l=struct.unpack_from('<QHQ',v,0);script=v[18:18+l];daa,coin=struct.unpack_from('<QB',v,18+l);ix=int.from_bytes(k[33:],'little');rr.append(k[1:33]+struct.pack('<IQQBHQ',ix,daa,amt,coin,sv,l)+script)
  rr.sort(key=lambda r:(r[:32],int.from_bytes(r[32:36],'little')));assert len(rr)==z['count'] and data[2]['total']==len(rr) and data[2]['nextOffset']==128 and data[2]['returned']==128 and data[2]['canonicalUtxos']==[r.hex()for r in rr[:128]]
  if rev==2:assert data[0]['inverseUtxoExact'] and data[0]['inverseMapExact']
  cold.append(dict(revision=rev,native_exit_code=s.returncode,actual_no_network=True,verified_original_archive_root=z['root'],joint_generation=z['jointGeneration'],unchanged=True,candidate_generation=gen,native_json_lines=len(data),exact_selected_records=len(z['selectedIDs']),exact_canonical_utxo_page=128,receipt_sha256=sha(s.stdout.encode())))
  print('Actual cold native reader after all peer sessions closed revision',rev,'exit',s.returncode,'exact archive root',z['root'],flush=True)
 cold_read(1);cold_read(1,True)
run('inverse-reset','reverse',reset,expected[1],expected[2],2)
run('cold-inverse-requalified','status',base,expected[2],expected[2],2)
run('stale-forward','run',reset,expected[2],expected[2],wrong='dynamic joint forward stale')
# Refuse old-lineage corruption on a fresh actual disk-copy, without mutating original.
copy=W/'corrupt-copy';copy.mkdir();damaged=copy/'joint';act=tree(joint)
for n,b in act.items():(copy/('joint-'+n)).write_bytes(b)
f=copy/('joint-joint-manifest-'+G[0]['jointGeneration']);b=f.read_bytes();f.write_bytes(bytes([b[0]^1])+b[1:]);wrong=hashes(damaged);run('corrupt-old-joint','status',reset,wrong,wrong,wrong='dynamic joint checkpoint refused',path=damaged)
if cold:cold_read(2)
exact(joint,expected[2]);decoded=decode(joint,2);assert decoded[:2]==high_decode
r=dict(scope='Original stable archival scope6 reset-aware acquisition -> exact prior durable state and selected-chain owner; real SIGKILL and restart; no current/public peer',native_binary_sha256=sha(binary.read_bytes()),actual_sigkills=1,old_scope6_owner_exact=True,physical_oracle_sha256=sha(D.read_bytes()),source_pin=doc['source_pin'],archive_proof_identity=doc['archive_proof_identity'],cases=records,physical_generations=decoded,cold_native=cold,recorded_candidate_native_calls=14 if cold else 0,recorded_candidate_files=157 if cold else 0,actual_network_events=sum(c['network_events']for c in records),final_files=156,final_immutable_object_hashes=hashes(joint),inverse_exact_rows_maps=True,current_authority=False,public_peer=False,current_state_write=False)
(W/'joint-receipt.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('PASS actual reset-aware durable archival scope6',len(records),'native network sessions;',len(cold),'separate offline native reads;',len(records) and r['actual_network_events'],'wire events',flush=True)

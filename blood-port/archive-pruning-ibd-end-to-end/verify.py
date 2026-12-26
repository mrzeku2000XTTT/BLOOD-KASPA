#!/usr/bin/env python3
"""One actual native archive proof/trusted/UTXO→retained+IBD→durable state.
Positive wire inputs only from actual independently checked native captures.
Exact physical bytes through two previous independent Python oracles."""
from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,gzip,os,runpy,subprocess,sys,time
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def le(n,w=8):return int(n).to_bytes(w,'little')
hx=bytes.fromhex
blob=lambda x:le(len(x))+x
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def tree(prefix):
 out={}
 for f in prefix.parent.glob(prefix.name+'-*'):
  assert f.is_file() and not f.is_symlink()
  out[f.name[len(prefix.name)+1:]]=f.read_bytes()
 return out
def exact_tree(prefix,want):
 got=tree(prefix);assert got.keys()==want.keys(),(set(got)-set(want),set(want)-set(got))
 for n,b in want.items():assert got[n]==b,(n,sha(got[n]),sha(b))
 return got
def clone(prefix,dest):
 dest.parent.mkdir(parents=True,exist_ok=True)
 for n,b in tree(prefix).items():(dest.parent/(dest.name+'-'+n)).write_bytes(b)
def independent_pins(sd):
 # Derive same seven original, coinbase-only canonical tx preimages directly
 # from pinned original archive (reuse independently verified tx serializer).
 a=P.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 assert sha(a.read_bytes())==sd.SHA_ARCHIVE
 tf=P/'cli-replay/replay_go_bodies.py';f=ast.parse(tf.read_text())
 nodes=[x for x in f.body if isinstance(x,ast.FunctionDef) and x.name=='tx'];assert len(nodes)==1
 ns={'q':le,'h':hx,'var':blob}
 exec(compile(ast.Module(body=nodes,type_ignores=[]),str(tf),'exec'),ns)
 with gzip.open(a,'rt') as x:
  cfg=json.loads(next(x));rows=[json.loads(next(x))for _ in range(321)]
 assert cfg['skip_proof_of_work']
 prior=json.loads((P/'archive-trusted-witness-loopback/FIXTURES.json').read_text())
 data=b'KBATBD01';assert prior['full_rows']==[206,204,205,207,208,210,209]
 for i,r in enumerate(prior['full_rows']):
  b=rows[r];t=b['transactions'];expected=prior['rows'][i]
  assert len(t)==1 and b['header']['hash']==expected['hash']
  c=ns['tx'](t[0]);h=hashlib.blake2b(c,key=b'TransactionHash',digest_size=32).hexdigest()
  assert h==b['header']['hashMerkleRoot']==expected['full_hashes'][0]
  # Original coinbase ID independent source receipt ties row metadata.
  ctx=json.loads((P/'archive-context-windows/source-receipt.json').read_text())['frames'][r-1]
  assert ctx['current_coinbase_id']==expected['ids'][0] and ctx['current_coinbase_full']==h
  data+=le(r)+hx(expected['hash'])+le(1)+blob(c)+hx(expected['ids'][0])+hx(h)
 gen=P/'archive-pruning-body-authority/generate.py';old=sys.argv;sys.argv=[str(gen),'--check']
 try:raw=runpy.run_path(str(gen))['rows']
 finally:sys.argv=old
 assert len(raw)==198
 raw.sort(key=lambda row:sd.physical(row)[1]);snap=b'KBATUT01'+le(len(raw))+b''.join(blob(z)for z in raw)
 return sha(data),sha(snap)
def main():
 p=argparse.ArgumentParser()
 for n in ('exe','bundle-capture','ordinary-capture','source','plan','local','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();exe,bcap,ocap,src,plan,local,out=[getattr(a,n.replace('-','_')).resolve()for n in ('exe','bundle-capture','ordinary-capture','source','plan','local','out')]
 assert not out.exists();out.mkdir(parents=True)
 # Actual raw wire bytes only. Previous independent oracles verify every
 # phase and envelope in the received transcript against immutable source.
 bd=load('bundle_disk_oracle',P/'archive-pruning-bundle-durable/oracle.py')
 sd=load('state_disk_oracle',P/'archive-ibd-durable-state/oracle.py')
 pk=load('ordinary_actual_pack',P/'archive-ibd-proof-backed-replay/pack_transcript.py')
 b,bo,stages,wrong=bd.build(bcap);o,ordinary_events,om=pk.pack(ocap)
 assert b['event_count']==317 and om['events']==139
 assert sha(bcap.read_bytes())=='67438b50d44892e614fa4be9e4dbf049041e890e49cc915f377f6c1df66aa1a5'
 original_inputs={str(f):sha(f.read_bytes())for f in (exe,bcap,ocap,src,plan,local)}
 assert om['actual_transport_receipt_sha256']=='3e5280881371b4432bbdd643cdaaf43d94f470595d72fb7dc644120ae1749502'
 state,so=sd.build();pr=json.loads((P/'archive-ibd-proof-backed-replay/VERIFICATION.json').read_text())['report']
 assert sha(src.read_bytes())==b['anchor']['source'] and sha(plan.read_bytes())==b['anchor']['trustPlan'] and sha(local.read_bytes())==state['local_pin'] and sha(o)==state['transcript_pin']
 assert json.loads((P/'archive-ibd-durable-state/oracle.json').read_text())==state
 assert json.loads((P/'archive-pruning-bundle-durable/oracle.json').read_text())==b
 tbpin,uspin=independent_pins(sd)
 sfiles=[]
 for i,v in enumerate(stages,1):
  f=out/f'stage{i}.bin';f.write_bytes(v);sfiles.append(f)
 wire=out/'actual-ordinary.bin';wire.write_bytes(o)
 wrongfile=out/'wrong-stage3.bin';wrongfile.write_bytes(wrong)
 mutated=out/'wrong-ordinary.bin';mut=bytearray(o);mut[-1]^=1;mutated.write_bytes(mut)
 # No complete significant observed trusted metadata/body or UTXO / ordinary
 # body envelope is compiled into the consumer.
 events=json.loads(bcap.read_text())['events'];raw=[hx(x['wire_hex'])for x in events if x['direction']=='recv' and x['field'] in (25,51,66)]
 raw += [w for d,f,req,res,w,pay in ordinary_events if d=='recv' and f==57]
 binary=exe.read_bytes();assert len(raw)==169 and all(len(x)>64 for x in raw)
 assert not any(w in binary or w.hex().encode() in binary for w in raw)
 # Independent expected reports and exact file bytes.
 bg=b['generations'];sg=state['generations']
 octx=json.loads((P/'archive-observed-trusted-retained-context/source-receipt.json').read_text())
 endjoin=sha(b'KBAEND01'+b''.join(hx(x)for x in [bg[3]['digest'],bg[3]['transcriptPin'],bg[3]['compactWire'],octx['capture_pin'],octx['retained_receipt'],pr['receipt'],pr['lowSnapshotPin'],pr['highCheckpointPin'],tbpin,uspin]))
 want=dict(scope='original Custom450 archival proof, trusted, UTXO, ordinary IBD and state journal only',identity=endjoin,proofGeneration=bg[3]['digest'],proofRevision=3,proofPhase=3,
  bundleTranscript=bg[3]['transcriptPin'],compactWire=bg[3]['compactWire'],descriptor=bg[3]['descriptor'],cover=bg[3]['cover'],
  trustedCapture=octx['capture_pin'],retainedReceipt=octx['retained_receipt'],bodyReceipt=pr['receipt'],bodyTranscript=pr['transcriptPin'],point=pr['lowId'],high=pr['highId'],
  pointRoot=pr['lowRoot'],highRoot=pr['highRoot'],pointSequence=pr['lowSequence'],highSequence=pr['highSequence'],trustedBodyPin=tbpin,trustedBodies=7,trustedTransactions=7,
  snapshotPin=uspin,exactSnapshotRows=198,proofEvents=317,ordinaryEvents=139,ordinaryBodies=115,metadataRows=77,minimalBlocked=211,baselinePmtSamples=7,supplement=134,repaired=109,
  verifiedArchiveOnly=True,currentAdmissionAllowed=False,activeCurrentStateWriteAllowed=False)
 skeys=['archiveScope','revision','row','id','root','sequence','count','previous','digest','proofReceipt','checkpointPin','verifiedDiskRoot','canonicalRows','imageDigests','archivalOnly','currentAdmissionAllowed','activeCurrentStateWriteAllowed']
 def expected_state(rev):
  d={}
  for j in range(rev+1):
   names=sg[j]['objects']+['manifest-'+sg[j]['digest']]
   d.update({n:so[n]for n in names})
  d['active.manifest']=so['manifest-'+sg[rev]['digest']]
  return d
 def expected_proof(phase):
  d={n:bo[n]for n in ['manifest-'+bg[j]['digest']for j in range(phase+1)]}
  d.update({n:bo[n]for n in ['stage-'+z for z in b['stage_digests'][:phase]]})
  d['active']=bd.pointer(bg[phase]['digest'])
  return d
 def expected_report(rev):
  return dict(**want,state={'scope':'archival skip-PoW journal only',**{k:sg[rev][k]for k in skeys}})
 root=out/'main';root.mkdir();pp=root/'proof';sp=root/'state'
 checks=[];t0=time.monotonic()
 def run(mode,pfx=pp,sfx=sp,want_rev=None,error=None,code=2,changed_wire=wire,stage_files=sfiles,unchanged=True,label=None,flag='--archive-skip-pow-only'):
  before=(tree(pfx),tree(sfx));start=time.monotonic()
  argv=[str(exe),mode,str(pfx),str(sfx),str(src),str(plan),str(local),str(changed_wire),flag]
  if mode=='run':argv+=list(map(str,stage_files))
  r=subprocess.run(argv,capture_output=True,text=True,timeout=600)
  if want_rev is not None:
   assert r.returncode==0 and not r.stderr,(mode,r.returncode,r.stdout,r.stderr)
   got=json.loads(r.stdout)
   exp=expected_report(want_rev)
   assert got==exp,[(k,got.get(k),v)for k,v in exp.items()if got.get(k)!=v]
   info={'code':0,'revision':want_rev,'root':got['state']['verifiedDiskRoot'],'identity':got['identity']}
  else:
   assert r.returncode==code and not r.stdout.strip() and (error is None or r.stderr.strip()==error),(mode,r.returncode,r.stdout,r.stderr)
   info={'code':r.returncode,'refusal':r.stderr.strip() or 'argument refusal'}
  if unchanged:assert (tree(pfx),tree(sfx))==before
  info.update(case=label or mode,elapsed_seconds=round(time.monotonic()-start,3),files_unchanged=unchanged)
  checks.append(info);print(info,flush=True)
 # Full positive one process with both actual separately observed streams.
 run('run',want_rev=1,unchanged=False)
 proof3=exact_tree(pp,expected_proof(3));state1=exact_tree(sp,expected_state(1))
 assert len(proof3)==8 and len(state1)==35
 run('status-high',want_rev=1)
 run('run',want_rev=1,label='idempotent both-store cold run')
 run('run',error='Binding',stage_files=[*sfiles[:2],wrongfile],label='wrong actual stage retry cannot replace complete proof')
 # Independently copied exact previous proof generation2, even if an archived
 # high state exists: full state status must refuse missing completed UTXO.
 bad=out/'partial';bad.mkdir();p2=bad/'proof';s2=bad/'state'
 clone(pp,p2);clone(sp,s2);(bad/'proof-active').write_bytes(bd.pointer(bg[2]['digest']))
 run('status-high',p2,s2,error='Bundle',label='proof phase2 cannot authorize historical high-state query')
 freshstate=bad/'fresh-state'
 run('run',p2,freshstate,error='Bundle',stage_files=[*sfiles[:2],wrongfile],label='wrong-point stage3 cannot complete proof or write state')
 assert not tree(freshstate)
 run('run',p2,freshstate,want_rev=1,unchanged=False,label='fresh process resumes authentic phase2 and completes both stores')
 exact_tree(p2,expected_proof(3));exact_tree(freshstate,expected_state(1));assert tree(s2)==state1
 # Same actual proof bundle complete, corrupted ordinary input must prevent
 # any state journal initialization in a distinct fresh state prefix.
 fresh=out/'fresh';fresh.mkdir()
 run('run',pp,fresh/'state',error='History',changed_wire=mutated,label='wrong observed IBD body transcript refuses before any state write')
 assert not tree(fresh/'state')
 run('run',error=None,code=3,flag='--current',label='current-mode refused')
 # Corrupted active stage object leaves state untouched.
 bad=out/'corrupt';bad.mkdir();pc=bad/'proof';sc=bad/'state';clone(pp,pc);clone(sp,sc)
 f=bad/('proof-stage-'+b['stage_digests'][1]);v=bytearray(f.read_bytes());v[-1]^=1;f.write_bytes(v)
 run('status-high',pc,sc,error='Bundle',label='corrupt retained trusted metadata cannot authorize status')
 assert tree(pp)==proof3 and tree(sp)==state1
 run('inverse',want_rev=2,unchanged=False)
 assert tree(pp)==proof3
 state2=exact_tree(sp,expected_state(2));assert len(state2)==52
 run('status-inverse',want_rev=2)
 run('run',error='Storage',label='stale original forward cannot overwrite inverse')
 assert {str(f):sha(f.read_bytes())for f in (exe,bcap,ocap,src,plan,local)}==original_inputs
 result=dict(scope=want['scope'],actual_same_stream_bundle_sha256=sha(bcap.read_bytes()),actual_ordinary_capture_sha256=sha(ocap.read_bytes()),bundle_transport_event_count=317,
  ordinary_transport_event_count=139,actual_bundle_transcript_pin=bg[3]['transcriptPin'],actual_ordinary_transcript_pin=pr['transcriptPin'],binary_sha256=sha(binary),
  embedded_complete_wire_responses=0,checked_absent_response_count=len(raw),receipt=want,forward_state=expected_report(1)['state'],inverse_state=expected_report(2)['state'],
  exact_complete_proof_files=len(proof3),exact_forward_state_files=len(state1),exact_inverse_state_files=len(state2),
  proof_files={n:sha(v)for n,v in sorted(proof3.items())},state_files={n:sha(v)for n,v in sorted(state2.items())},
  checks=checks,input_files_unchanged=True,case_count=len(checks),elapsed_seconds=round(time.monotonic()-t0,3),current_admission=False,active_current_state_write=False)
 (out/'verification.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('PASS actual archival end-to-end proof+retained+ordinary+typed durable state',len(checks),'native processes',flush=True)
if __name__=='__main__':main()

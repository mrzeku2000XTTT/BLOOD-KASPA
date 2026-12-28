#!/usr/bin/env python3
"""BK005 outer caller cleanup/publication review overlay. SOURCE ONLY.

Frozen original verify_live.py remains unchanged. This proposed outer entry
is disabled; it does not load dependencies or execute a native fixture on
import. A future reviewed version must explicitly authorize both outer and
inner gates and reconcile their exact source pins.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,re,runpy,shutil,stat,struct,subprocess,sys,tempfile,time

_OUTER_EXECUTION_ALLOWED = False
REVIEW_MAIN = "641fa30e5e6724e716503c0cb024d86acb820d20"
PR150_PRIOR_HEAD = "17688705ff67c0b51ae77c16fc2b51c3d22251c7"
DEPENDENCY_HEAD = "15b0559d9adaf61dab7cd998f84fc6442b7655fa"
INNER_DRIVER_SHA = "c9774ca9eba4816922319f4ac6762a79bda60069c5e06f64fb07be23d9f06a34"
INNER_CONTRACT_SHA = "623f56fe820cbfecacb8dd6faff8410fb0d88d57edc18b96eb0e7b1bd0e98976"
INNER_HELPER_SHA = "dd1bf355b32f4aac81cc17a474f0385bdf12f4ca3fb60e05c821dcd5d4a89e1b"
ORIGINAL_PINS = {
 "archive-live-on-demand-peer/verify_live.py": "4cb121ef160b0d049230d1623ae4f6a0d7823ea996abfdc542d09e24fd243489",
 "archive-live-dynamic-receiver/verify_live.py": "e17a3fb405a743ce92cff69a2a8dabbb0c211bb8075d7dbe13d4ab9c4bf718a8",
 "archive-live-state-rpc-loopback/verify_live.py": "01ab716d6195471e347532716d1a6433ba8dd150a6467b6b4c6985cde9d7320b",
 "archive-live-dynamic-receiver/FIXTURES.json": "21fa33b9491441eed01d374dc5b3c28c1d92f02b6f8f5188cc67a7c7e044a72c",
 "archive-ordinary-native-peer/PEER-SOURCE-RECEIPT.json": "54792dc76dfc67a73f4df9a96ade77c785c2255c59945150c334d96c8c9636bf",
 "historical-transaction-replay-later/source-receipt.json": "4e9fe9cb463c31e93ad651c150f523a7cdb58bc8c0aab03aa3165b121b6a2bec",
}
SETUP_STDERR = [
 "BK005 TEST-ONLY TYPED H2 SETUP INJECTED acceptIndex=1 actualOsFailure=false actualPrepareSocketCalled=false ownedFdConsumed=true",
 "archive peer reader h2 setup refused",
]

def sha(raw):return hashlib.sha256(raw).hexdigest()
def file_sha(path):
 with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def json_bytes(value):
 return (json.dumps(value,indent=2)+"\n").encode("utf-8")
def json_digest(value):
 return sha(json.dumps(value,sort_keys=True,separators=(",",":")).encode())
def valid_sha(value):
 return isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value) is not None

def fresh_target(path):
 # Resolve existing actual parents; refuse target aliases and every preexisting
 # target including broken symlinks. Promotion later remains exclusive.
 p=Path(path);parent=p.parent.resolve(strict=True)
 assert parent.is_dir() and p.name not in ("",".","..")
 target=parent/p.name
 if target.exists() or target.is_symlink():raise FileExistsError("accepted output target already exists")
 return target

def identity(path):
 info=Path(path).lstat()
 if not stat.S_ISREG(info.st_mode):raise RuntimeError("output is not a regular owned file")
 return info.st_dev,info.st_ino

def unlink_owned(path,want):
 if not _OUTER_EXECUTION_ALLOWED or not __debug__:
  raise RuntimeError("BK005 outer owned-output cleanup remains disabled")
 try:actual=identity(path)
 except FileNotFoundError:return
 if want is None or actual!=want:raise RuntimeError("refusing unlink without matching output ownership")
 Path(path).unlink()

def publish_complete_local_pair(capture_path,receipt_path,capture_bytes,receipt_bytes):
 # Called only after successful original body AND all outer cleanup/rechecks.
 # Stage complete bytes in exclusive owned temporary siblings, then promote
 # capture and finally receipt without overwriting any preexisting target.
 # The complete receipt is the local pair completion marker, not a GitHub
 # publication. Post-link unlink/readback failures trigger tracked rollback.
 # If rollback itself fails, an owned artifact may remain for manual review;
 # never return accepted success. No hostile-filesystem, two-file/crash or
 # power-loss atomicity claim.
 if not _OUTER_EXECUTION_ALLOWED or not __debug__:
  raise RuntimeError("BK005 outer output publication remains disabled")
 targets=[fresh_target(capture_path),fresh_target(receipt_path)]
 assert targets[0]!=targets[1]
 records=[dict(target=targets[0],raw=capture_bytes,fd=None,temp=None,inode=None,promoted=False),
          dict(target=targets[1],raw=receipt_bytes,fd=None,temp=None,inode=None,promoted=False)]
 try:
  for item in records:
   # Reserve record before file creation; assign returned fd/name immediately.
   item["fd"],item["temp"]=tempfile.mkstemp(prefix=".bk005-owned-stage-",dir=item["target"].parent)
   meta=os.fstat(item["fd"]);item["inode"]=(meta.st_dev,meta.st_ino)
   assert identity(item["temp"])==item["inode"]
   with os.fdopen(item["fd"],"wb") as f:
    item["fd"]=None  # fd ownership now belongs to the context manager
    assert f.write(item["raw"])==len(item["raw"])
    f.flush()
   assert identity(item["temp"])==item["inode"] and Path(item["temp"]).read_bytes()==item["raw"]
  for item in records:  # complete capture, then complete receipt last
   assert identity(item["temp"])==item["inode"]
   os.link(item["temp"],item["target"],follow_symlinks=False)
   item["promoted"]=True
   assert identity(item["target"])==item["inode"]
  for item in records:unlink_owned(item["temp"],item["inode"])
  for item in records:
   assert identity(item["target"])==item["inode"] and item["target"].read_bytes()==item["raw"]
 except BaseException as primary:
  rollback=[]
  # Never delete an existing collision target; only links this invocation
  # successfully created with a matching identity. Receipt rolls back first.
  for item in reversed(records):
   if item["promoted"]:
    try:unlink_owned(item["target"],item["inode"])
    except BaseException as exc:rollback.append(exc)
  for item in records:
   if item["fd"] is not None:
    try:os.close(item["fd"])
    except BaseException as exc:rollback.append(exc)
   if item["temp"] is not None:
    try:unlink_owned(item["temp"],item["inode"])
    except BaseException as exc:rollback.append(exc)
  if rollback:raise BaseExceptionGroup("BK005 local output and owned rollback failures",[primary,*rollback]) from None
  raise

def reviewed_inner(inner_root):
 if not _OUTER_EXECUTION_ALLOWED or not __debug__:
  raise RuntimeError("BK005 outer dependency loading remains disabled")
 # The future separate staging task materializes the corrected driver under the
 # original name next to the exact unchanged contract and local probe helper.
 # No alternate callable or prior driver is accepted.
 p=inner_root/"verify_h2_setup_cases_draft.py"
 c=inner_root/"DRIVER-EXPECTED-CONTRACT.json"
 h=inner_root/"h2_local_probes.py"
 assert file_sha(p)==INNER_DRIVER_SHA and file_sha(c)==INNER_CONTRACT_SHA and file_sha(h)==INNER_HELPER_SHA
 contract=json.loads(c.read_text())
 assert contract["dependency_head"]==DEPENDENCY_HEAD and contract["status"]=="SOURCE_ONLY_UNEXECUTED"
 # This exact draft never reaches here; importing a reviewed successor in an
 # authorized future version must reconcile both guards and exact pins.
 sys.dont_write_bytecode=True
 spec=importlib.util.spec_from_file_location("bk005_exact_corrected_inner",p)
 assert spec is not None and spec.loader is not None
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 if getattr(module,"_EXECUTION_ALLOWED",False) is not True:
  raise RuntimeError("corrected inner remains disabled; no fixture launch")
 return module,contract

def validate_fresh_builds(o,contract,executables,actual):
 # Verify five source-qualified future executable roles before any subprocess
 # launch, not past expected ELF hashes or reused artifacts.
 assert actual["review_base_main"]==contract["review_base_main"] and actual["dependency_head"]==DEPENDENCY_HEAD
 assert actual["fixture_only_provider"] is True and actual["newly_verified_source_bound_builds"] is True
 assert actual["no_retained_binary_substitution"] is True
 assert valid_sha(actual["actual_toolchain_provenance_sha256"]) and valid_sha(actual["actual_compiler_link_trace_sha256"])
 assert set(actual["roles"])==set(contract["future_build_roles"])==set(executables)
 for role,want in contract["future_build_roles"].items():
  row=actual["roles"][role];binary=executables[role].resolve(strict=True)
  assert row["source_ledger_sha256"]==want["source_ledger_sha256"] and row["entry"]==want["entry"]
  assert row["fresh_build"] is True and row["returncode"]==0 and row["postbuild_source_unchanged"] is True
  assert valid_sha(row["sha256"]) and row["bytes"]>0
  assert binary.is_file() and binary.stat().st_size==row["bytes"] and file_sha(binary)==row["sha256"]

def validate_case_receipt(result):
 assert result["assignment"]=="BK-IVY-RECONCILE-005"
 assert result["mode"]=="typed_setup_failure_actual_local_fixture"
 assert result["actual_socket_execution"] is True and result["actual_natural_os_setup_failure"] is False
 assert result["distinct_accepted_connections"]==13 and result["maximum_accounted_active"]==2
 assert result["successful_full_readers"]==2 and result["successful_archive_frames"]==292
 assert result["injected_setup_failures"]==1 and result["bookkeeping_pre_pong_refusals"]==10
 assert result["archive_proof_state_files_unchanged"]==43 and result["actual_disk_rechecks"]==15
 assert result["requester_terminal_order"]==[1,0]+list(range(2,13))
 assert result["live_current_authority"] is False and result["public_network"] is False

def main():
 # No executable dependencies, argument parsing, file I/O, or fixture process
 # launch can occur until this independently reviewed outer gate is enabled.
 if not _OUTER_EXECUTION_ALLOWED:
  raise RuntimeError("BK005 outer source-only review draft is disabled")
 if not __debug__:
  raise RuntimeError("BK005 reviewed runner requires assertions enabled")
 a=argparse.ArgumentParser()
 for n in ("producer","server","requester","reconnect-requester","negative","inputs","plans","run-root","receipt","capture","fixture-source","inner-root","reviewed-fresh-build-receipt"):
  a.add_argument("--"+n,type=Path,required=True)
 a.add_argument("--outer-namespace",required=True);o=a.parse_args()
 assert os.getpid()==1
 capture_target=fresh_target(o.capture);receipt_target=fresh_target(o.receipt)
 assert capture_target!=receipt_target
 source_root=o.fixture_source.resolve(strict=True);P=source_root/"blood-port"
 D=P/"archive-live-dynamic-receiver";SCHEMA=source_root/"protocol/p2p/proto"
 for rel,want in ORIGINAL_PINS.items():assert file_sha(P/rel)==want
 assert (P/"historical-transaction-replay-later/source-receipt.json").stat().st_size==22321689
 fixture_inputs=json.loads((P/"archive-ordinary-native-peer/PEER-SOURCE-RECEIPT.json").read_text())["fixtureInputs"]
 assert len(fixture_inputs)==11
 for rel,pin in fixture_inputs.items():
  base=o.inputs if rel.startswith("input-vtk/") else o.plans
  x=base/Path(rel).name
  assert x.stat().st_size==pin["bytes"] and file_sha(x)==pin["sha256"]
 # A guarded future version loads only the exact reviewed inner driver. The
 # present inner is still disabled, so even enabling only the outer guard
 # cannot launch the original harness or a fixture process.
 inner,contract=reviewed_inner(o.inner_root.resolve(strict=True))
 reviewed_fresh_build_receipt=json.loads(o.reviewed_fresh_build_receipt.read_text())
 executables={"producer":o.producer,"fixture_provider":o.server,"held_requester":o.requester,"reconnect_requester":o.reconnect_requester,"negative":o.negative}
 validate_fresh_builds(o,contract,executables,reviewed_fresh_build_receipt)
 h=runpy.run_path(str(P/"archive-live-state-rpc-loopback/verify_live.py"),run_name="prior_live_service_harness")
 iso=h["iso"];wait_line=h["wait_line"];envelope=h["envelope"];stop=h["stop"];listening=h["listening"];independent=h["independent"];exact_disk=h["exact_disk"];tree=h["tree"];STATE_KEYS=h["STATE_KEYS"]
 isolation,check=iso.activate(o.outer_namespace)
 L=P/"archive-live-smt-ibd-state-loopback";V=P/"archive-live-smt-depth-virtual";C=P/"archive-complete-ibd-loopback";REC=P/"archive-one-stream-checkpoint-recovery"
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 d,whole,proof,states,*_=independent.build(C/'ACTUAL-COMPLETE-IBD.json');state=states[1];assert json.loads((REC/'oracle.json').read_text())==d
 prior=json.loads((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());v=json.loads((V/'VERIFICATION.json').read_text());expected=dict(d['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:d['state_generations'][1][k]for k in STATE_KEYS}});assert v['archival_state']==prior['state']==expected
 depth=v['contextual_depth'];virt=v['archive_virtual'];j=json.loads((D/'FIXTURES.json').read_text())
 # The earlier reviewed native-dynamic wrapper uses this exact pinned fixture,
 # not the predecessor on-demand fixture's different metadata field.
 assert j['local_count']==211
 pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
 assert file_sha(pro)==contract["future_reference_protobuf_verifier"]["sha256"]
 producer=o.run_root/'producer';consumer=o.run_root/'consumer';stores=o.run_root/'durable';stores.mkdir();envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer)
 for role in (producer,consumer):
  for n in ('archive.bin','plan.bin','headers.bin','metadata.bin'):shutil.copyfile(o.inputs/n,role/n)
 for n in ('producer-trusted.bin','producer-utxo.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin'):shutil.copyfile(o.inputs/n,producer/n)
 shutil.copyfile(o.inputs/'local-complement.bin',consumer/'local-complement.bin');pp,sp=stores/'proof',stores/'state';assert tree(pp)==tree(sp)=={}
 sl=producer/'stdout';se=producer/'stderr';cl=consumer/'stdout';ce=consumer/'stderr';s=c=None
 # Outer ledger owns only these two process handles. The corrected inner owns
 # its requester/filler children; no child is stopped by both layers.
 owned=[dict(role="producer",proc=None),dict(role="provider",proc=None)]
 ph=sh=None
 pending=None
 primary_failure=None
 try:
  check()
  with sl.open("xb") as stdout,se.open("xb") as stderr:
   owned[0]["proc"]=subprocess.Popen([str(o.producer),'11','full',*[str(producer/n)for n in ('archive.bin','plan.bin','producer-trusted.bin','producer-utxo.bin','headers.bin','metadata.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin')]],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
  s=owned[0]["proc"]
  m=wait_line(s,sl,r'READY ARCHIVE SMT COMPLETE IBD 127\.0\.0\.1 (\d+) PID (\d+) plan=([0-9a-f]{64})',check);peer_port=int(m[1]);assert int(m[2])==s.pid and m[3]==prior['pins']['whole_pin'] and listening(peer_port)
  with cl.open("xb") as stdout,ce.open("xb") as stderr:
   owned[1]["proc"]=subprocess.Popen([str(o.server),str(peer_port),'full',*[str(consumer/n)for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')],str(pp),str(sp),'--archive-skip-pow-only'],cwd=consumer,env=envc,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
  c=owned[1]["proc"]
  assert c.pid!=s.pid
  m=wait_line(c,cl,r'ARCHIVE PEER READER READY 127\.0\.0\.1 (\d+) PID (\d+) rows=116 root=([0-9a-f]{64}) proof=([0-9a-f]{64}) state=([0-9a-f]{64}) depth=([0-9a-f]{64}) archivalOnly=true currentAdmission=false',check,300);port=int(m[1]);assert int(m[2])==c.pid and m[3]==expected['state']['root'] and m[4]==expected['proofGeneration'] and m[5]==expected['state']['digest'] and m[6]==depth['rangeDepthPin'] and listening(port)
  assert s.wait(timeout=45)==0 and se.read_bytes()==ce.read_bytes()==b'';check();lines=cl.read_text().splitlines();sline=sl.read_text().splitlines()
  assert f'LIVE STATE COMMITTED SAME PID {c.pid}' in lines and any(x==f'LIVE SMT WIRE COMPLETE actual_events=459 raw_bytes=342069 smt_root={prior["pins"]["smt_root_pin"]} shortcut={prior["pins"]["shortcut_pin"]} PID {c.pid}'for x in lines)
  for label,ex in [('LIVE DEPTH ',depth),('LIVE VIRTUAL ',virt),('LIVE STATE ',expected)]:assert [json.loads(l[len(label):])for l in lines if l.startswith(label+'{')]==[ex]
  events=[];sent=[];observed=[]
  def observed_event(line,expected_count=None):
   _,direction,x=line.split(' ',2);raw=bytes.fromhex(x);f,ri,rs,b=envelope(raw);subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
   e=dict(direction=direction,field=f,request_id=ri,response_id=rs,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex());return e,raw
  for line in lines:
   if line.startswith('EVENT '):
    e,raw=observed_event(line);events.append(e)
    if e['direction']=='send':sent.append(raw)
  for line in sline:
   if line.startswith('ACTUAL REQUEST '):_,_,i,x=line.split(' ',3);assert int(i)==len(observed);observed.append(bytes.fromhex(x))
  assert events==prior['events'] and sent==observed and len(events)==459
  assert f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true proof=256 trusted=56 utxo=2 smt=2 chunks=5 bodies=115 rejected=false PID {s.pid}' in sline
  # Qualify the two immutable archives separately; absence of either baseline
  # on early failure never becomes a claim of exact final state.
  proof_candidate=exact_disk(pp,proof);assert len(proof_candidate)==8
  ph=proof_candidate
  state_candidate=exact_disk(sp,state);assert len(state_candidate)==35
  sh=state_candidate
  # The original legacy requester loop is replaced by the independently
  # reviewed corrected inner's sole supported entry. Current frozen inner is
  # disabled. It owns all inner requesters and cleans them before return.
  ctx=dict(globals(),**locals())
  ctx.update(fixture_source=source_root,executables=executables,reviewed_fresh_build_receipt=reviewed_fresh_build_receipt)
  case_result=inner.run_cases(ctx)
  validate_case_receipt(case_result)
  assert case_result["proof_hash_manifest_digest"]==json_digest(ph)
  assert case_result["state_hash_manifest_digest"]==json_digest(sh)
  assert s.poll()==0 and c.poll()==0
  assert ce.read_text().splitlines()==SETUP_STDERR
  assert f'ARCHIVE PEER READER CLOSED PID {c.pid} archivalOnly=true currentAdmission=false' in cl.read_text().splitlines()
  check()
  assert exact_disk(pp,proof)==ph
  assert exact_disk(sp,state)==sh
  packed=b'KBAWHSM1'+struct.pack('<I',len(events))+b''.join(bytes([x['direction']=='recv'])+struct.pack('<I',x['wire_bytes'])+bytes.fromhex(x['wire_hex'])for x in events);assert sha(packed)==prior['pins']['packed_pin']
  # Prepare accepted-output bytes in memory only. Local runtime logs remain
  # separate; capture and receipt contain digest-only observed case records.
  capture=dict(scope="Actual isolated historical BK005 setup-injection fixture; no natural OS failure or current/public peer authority",original_peer_pack_sha256=sha(packed),archive_identity=expected["identity"],proof_generation=expected["proofGeneration"],state_generation=expected["state"]["digest"],depth_pin=depth["rangeDepthPin"],root=expected["state"]["root"],cases=case_result["cases"],current_admission=False)
  capture_bytes=json_bytes(capture)
  rec=dict(scope=capture["scope"],isolation=dict(pid_namespace_init=1,initial_record_digest=json_digest(isolation)),actual_upstream_events=459,actual_upstream_producer_requests_match=True,original_actual_peer_pack_sha256=sha(packed),exact_original_retained_and_virtual_gates=True,same_running_wire_depth_virtual_state_reader=True,archival_state_digest=json_digest(expected),contextual_depth_digest=json_digest(depth),archive_virtual_digest=json_digest(virt),independent_on_demand_fixture_sha256=file_sha(D/"FIXTURES.json"),actual_on_demand_capture_sha256=sha(capture_bytes),case_result=case_result,proof_hash_manifest_digest=json_digest(ph),state_hash_manifest_digest=json_digest(sh),proof_files_unchanged=8,state_files_unchanged=35,producer_binary_sha256=file_sha(o.producer),reader_binary_sha256=file_sha(o.server),requester_binary_sha256=file_sha(o.requester),historical_only=True,current_admission=False,public_network=False,current_state_write=False,outer_cleanup_review_main=REVIEW_MAIN,outer_cleanup_prior_head=PR150_PRIOR_HEAD)
  pending=(capture_bytes,rec)
 except BaseException as exc:
  primary_failure=exc
  raise
 finally:
  cleanup_failures=[]
  # Provider then producer, each independently. Even a failed stop does not
  # skip its post-poll observation, the sibling stop, or final state checks.
  for item in reversed(owned):
   proc=item["proc"]
   if proc is None:continue
   try:stop(proc)
   except BaseException as exc:cleanup_failures.append(exc)
   try:
    if proc.poll() is None:raise RuntimeError("owned outer child still running after stop")
   except BaseException as exc:cleanup_failures.append(exc)
  try:check()
  except BaseException as exc:cleanup_failures.append(exc)
  if ph is not None:
   try:assert exact_disk(pp,proof)==ph
   except BaseException as exc:cleanup_failures.append(exc)
  elif primary_failure is None:
   cleanup_failures.append(RuntimeError("proof baseline not established"))
  if sh is not None:
   try:assert exact_disk(sp,state)==sh
   except BaseException as exc:cleanup_failures.append(exc)
  elif primary_failure is None:
   cleanup_failures.append(RuntimeError("state baseline not established"))
  if cleanup_failures:
   if primary_failure is not None:
    raise BaseExceptionGroup("BK005 outer body and cleanup failures",[primary_failure,*cleanup_failures]) from None
   raise BaseExceptionGroup("BK005 outer cleanup failed",cleanup_failures)
 # No accepted file writes occur in the body/finally. On an early failure
 # before a baseline, that comparison was not established and no accepted
 # receipt can be created. Any primary/cleanup failure propagates above.
 assert pending is not None and ph is not None and sh is not None
 capture_bytes,rec=pending
 rec["isolation"]["reverified_after_children"]=True
 rec["outer_owned_children_cleanup_verified"]=True
 receipt_bytes=json_bytes(rec)
 assert rec["actual_on_demand_capture_sha256"]==sha(capture_bytes)
 publish_complete_local_pair(capture_target,receipt_target,capture_bytes,receipt_bytes)

if __name__=="__main__":
 raise SystemExit("Source-only outer caller review draft. No standalone fixture or socket execution.")

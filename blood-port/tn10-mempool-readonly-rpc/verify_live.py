#!/usr/bin/env python3
"""Actual read-only mempool RPC on the isolated existing unified native node."""
from pathlib import Path
import hashlib,importlib.util,json,os,subprocess,sys
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
iso=load("mempool_iso",P/"peer-rust-reference-loopback/isolation.py")
dual=load("mempool_dual",P/"node-genesis-dual-service/verify_live.py")
prior=load("mempool_prior",P/"tn10-native-loopback-node/verify_live.py")
probe=load("mempool_probe",P/"peer-grpc-independent-loopback/verify_independent.py")
node=Path(sys.argv[1]).resolve();outer=sys.argv[2];base=Path(sys.argv[3]).resolve();protoc=sys.argv[4]
assert os.getpid()==1,"fresh PID namespace required"
isolation,check=iso.activate(outer)
wire=json.loads((P/"node-genesis-dual-service/FIXTURES.json").read_text())
m=json.loads((P/"tn10-native-node/fixture-manifest.json").read_text())
f=json.loads((H/"fixture-manifest.json").read_text());q=f["cases"]
old=wire["rpc"][2]
by_address=next(x for x in json.loads((P/"tn10-wallet-index-rpc/rpc-fixture-manifest.json").read_text())["cases"]if x["name"]=="mempool_addr")
mining=json.loads((P/"tn10-mining-rpc-refusal/fixture-manifest.json").read_text())["cases"][0]
result=[]
def text_decode(raw):
 return subprocess.check_output([protoc,f"-I{R}/rpc/grpc/core/proto","--decode=protowire.KaspadResponse","messages.proto"],input=raw).decode()
def inspect_response(raw,req):
 assert raw.hex()==req["response"],req["name"]
 txt=text_decode(raw)
 assert req["route"]+"Response {" in txt and "error {" in txt and req["error"] in txt,txt
 for k in ("entry {","entries {","fee:","transaction {","isOrphan:"):assert k not in txt,txt
 return dict(case=req["name"],wire_hex=raw.hex(),sha256=hashlib.sha256(raw).hexdigest(),
             independent_protoc_decoded=True,error_only=True,no_current_mempool_success=True)
for progress in (False,True):
 name="partial"if progress else "genesis";root=base/name;root.mkdir();home=root/"home";env=iso.isolated_env(home);prefix=root/"state"/"node";server=peer=None
 try:
  check();initial=prior.prepare(node,env,home,prefix,m,progress);before=prior.checkpoint_files(prefix)
  server,sl,pp,rp,opened=prior.start(node,env,home,prefix,11,False,dual,m,progress);assert opened["epoch"]==initial["epoch"]+1
  peer=subprocess.Popen([str(node),"client",str(pp),"11","identity"],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  pl=dual.Lines(peer);sl.exact(f"PEER ACTIVE protocol=11 pong=1 PID {server.pid}",15);pl.exact(f"CLIENT DATA PASS protocol=11 PID {peer.pid}",12)
  check();assert dual.listening([pp,rp]);during=prior.checkpoint_files(prefix)
  pid,answers,_=dual.query(env,home,rp,"active",[x["request"]for x in q]+[old["request"],by_address["request"],mining["request"]],0)
  assert pid not in (server.pid,peer.pid) and len(answers)==16
  rows=[inspect_response(a,x)for a,x in zip(answers,q)]
  assert answers[len(q):]==[bytes.fromhex(x)for x in (old["response"],by_address["response"],mining[name])]
  assert prior.checkpoint_files(prefix)==during
  sl.exact(f"RPC FIRST CLOSED PID {server.pid}");pl.exact(f"CLIENT CLOSED PID {peer.pid}");pl.end(probe)
  sl.exact(f"PEER CLOSED protocol=11 pong=1 PID {server.pid}")
  # After disconnect still explicit unavailable, then malformed request.
  pid2,post,_=dual.query(env,home,rp,"after",[q[0]["request"],f["malformed_envelope"]],3)
  assert pid2 not in (pid,server.pid,peer.pid) and len(post)==1
  after_row=inspect_response(post[0],q[0]);assert prior.same_non_lifecycle(during,prior.checkpoint_files(prefix))
  sl.exact(f"NODE CLOSED unchanged_checkpoint=true PID {server.pid}");stopped=json.loads(sl.line(180));assert stopped["event"]=="loopback-stopped";sl.end(probe)
  closed=prior.check_state(stopped,m,prefix,True,progress);assert closed["epoch"]==opened["epoch"]
  after=prior.checkpoint_files(prefix);assert prior.same_non_lifecycle(before,after)
  assert dual.listening([]);check()
  step=prior.command(node,env,home,["--offline-node","status",prefix])[0];assert prior.check_state(step,m,prefix,True,progress)==closed
  assert prior.checkpoint_files(prefix)==after
  result.append(dict(actual_unified_node_state=name,configured_genesis=m["genesis"],generation=m["generation6"]if progress else None,
      read_only_state_unchanged=True,clean_shutdown=True,actual_matching_pong=True,no_external_routes=True,current_mempool_authority=False,
      unchanged_prior_rpc=3,cases=rows,post_disconnect_refusal=after_row,malformed_grpc_status=3))
 finally:
  if peer is not None:probe.terminate(peer)
  if server is not None:probe.terminate(server)
  check()
print(json.dumps(dict(current_native_node_cases=result,official_protobuf_checks=sum(len(x["cases"])+1 for x in result),
      retained_rpc_checks=6,malformed_stream_checks=2,all_checkpoint_files_unchanged_except_lifecycle=True,isolated_loopback_only=True,
      no_external_peers=True,no_current_authority=True,no_transaction_submit=True,node_sha256=hashlib.sha256(node.read_bytes()).hexdigest()),indent=2))

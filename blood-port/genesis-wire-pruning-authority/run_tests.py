"""Stage source-only workspace, eliminate byte-identical copied namespaces."""
from pathlib import Path
import hashlib,os,shutil,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
NAMES=[
 "utxo-state","utxo-commitment","block-work","sequence-commit",
 "peer-block-body-transport/body","peer-block-body-transport/deps/transaction-codec",
 "peer-block-body-transport/deps/merkle","peer-block-body-transport/deps/peer-header/transport",
 "peer-block-body-transport/deps/peer-header/deps/header-parser",
 "coinbase-reward","genesis-bootstrap","tn10-header-bundle-context",
 "pruning-trusted-history-gate","pruning-proof-authentication","peer-pruning-wire-sync/core",
 "pruning-utxo-import","storage-codec","storage-value","utxo-persistence","pruning-trusted-data-transport",
 "peer-message-stream/deps/grpc-record", "peer-message-stream/stream",
]
engine=sys.argv[2];exe=str(Path(sys.argv[1]).resolve());assert engine in ("check","vm","native","privacy")
with tempfile.TemporaryDirectory(prefix="blood-genesis-wire-authority-",dir=os.environ.get("TMPDIR") or HERE.parent.parent.parent) as d:
 dst=Path(d);tmp=dst/"tmp";tmp.mkdir();env=dict(os.environ,TMPDIR=str(tmp),BLOOD_OFFLINE="1",BLOOD_TOOLCHAIN_AUTO="0",BLOOD_NO_VERDICT_CACHE="1")
 members=[]
 for name in NAMES:
  sub=dst/name;sub.mkdir(parents=True);members.append(name)
  for p in sorted((HERE.parent/name).glob("*.blood")):
   if p.name.endswith("_tests.blood") or p.name in ("tests.blood","fixtures.blood","protoc_vectors.blood","vectors.blood","fixture_small.blood"):continue
   if name=="peer-message-stream/stream" and p.name not in ("package.blood","envelope.blood"):continue
   shutil.copyfile(p,sub/p.name);assert p.read_bytes()==(sub/p.name).read_bytes()
 # Deduplicate only byte-identical copies, with manifest-only changes in staging.
 hp=NAMES[8]
 for name,files in [("tn10-header-bundle-context",{"header":hp,"hash":hp,"parse":hp,"work":"block-work"}),
                    ("pruning-proof-authentication",{"header":hp,"work":"block-work","target":"tn10-header-bundle-context","daa":"tn10-header-bundle-context","candidate":"tn10-header-bundle-context","check":"tn10-header-bundle-context","pow":"tn10-header-bundle-context"})]:
  ds=set()
  for stem,source in files.items():
   orig=dst/name/(stem+".blood");other=dst/source/(stem+".blood")
   assert orig.read_bytes()==other.read_bytes(),(orig,other)
   orig.unlink();ds.add(source)
  p=dst/name/"package.blood";s=p.read_text()
  names={"block-work":"kaspa_block_work",hp:"kaspa_header_parser","tn10-header-bundle-context":"kaspa_tn10_header_bundle_context"}
  p.write_text(s[:s.rfind("}")]+ " deps:["+ ",".join('Dep {name:"'+names[k]+'"}' for k in sorted(ds))+"]\n}\n")
 (dst/"peer-message-stream/stream/package.blood").write_text('Package {name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
 p=dst/"sequence-commit/package.blood";s=p.read_text();assert s.count('  toolchain: "0.0.22"\n')==1
 p.write_text(s.replace('  toolchain: "0.0.22"\n',''))
 sub=dst/"adapter";sub.mkdir();members.append("adapter")
 for p in HERE.glob("*.blood"):
  if engine in ("vm","privacy") and p.name=="native_full_tests.blood":print("VM omits two additional native full-stream negative cases",flush=True);continue
  shutil.copyfile(p,sub/p.name)
 if engine=="privacy":
  rogue=dst/"untrusted-consumer";rogue.mkdir();members.append("untrusted-consumer")
  (rogue/"package.blood").write_text('Package {name:"untrusted_consumer", src:".", caps:[.Fs], deps:[Dep {name:"kaspa_genesis_wire_pruning_authority",caps:[.Fs]}]}\n')
  attempts=[
   ('raw bind','namespace unrelated.forgery\npub fn fake(s:kaspa.genesis_bootstrap.Bootstrap,g:kaspa.pruning_history.GenesisState,p:kaspa.pruningwire.ProofReview,u:kaspa.pruningwire.UtxoReview)->Result<kaspa.genesis_wire_pruning.Root,kaspa.genesis_wire_pruning.Error>{kaspa.genesis_wire_pruning.bind_reviews(s,g,p,u,[],[])}\n','unbound_name: kaspa.genesis_wire_pruning.bind_reviews'),
   ('raw root','namespace unrelated.forgery\npub fn fake(g:kaspa.pruning_history.GenesisState,r:kaspa.genesis_wire_pruning.Report)->kaspa.genesis_wire_pruning.Root{kaspa.genesis_wire_pruning.Root{local:g,receipt:r}}\n','privacy_violation'),
   ('root mutation','namespace unrelated.forgery\npub fn fake(mut r:kaspa.genesis_wire_pruning.Root,x:kaspa.genesis_wire_pruning.Report){r.receipt=x}\n','sealed_field_write: receipt'),
   ('probe bypass','namespace unrelated.forgery\npub fn fake(c:kaspa.genesis_wire_pruning.Capture)->bool{kaspa.genesis_wire_pruning.exact_reject(c.smt_probe_frames[0],[])}\n','unbound_name: kaspa.genesis_wire_pruning.exact_reject'),
  ]
 (dst/"workspace.blood").write_text("Workspace {members: ["+",".join('"'+x+'"' for x in members)+"] , toolchain: \"0.0.22\"}\n")
 if engine=="privacy":
  for kind,code,witness in attempts:
   (rogue/"forgery.blood").write_text(code)
   result=subprocess.run([exe,"check"],cwd=dst,env=env,capture_output=True,text=True)
   out=result.stdout+result.stderr
   print(out)
   assert result.returncode!=0 and witness in out,(kind,out)
  print("verified",len(attempts),"external privacy refusals")
  sys.exit(0)
 subprocess.run([exe,"check"],cwd=dst,env=env,check=True)
 subprocess.run([exe,"lint","adapter"],cwd=dst,env=env,check=True)
 if engine!="check":subprocess.run([exe,"test","adapter","--engine",engine,"--timeout","180"],cwd=dst,env=env,check=True)

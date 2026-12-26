"""Stage exact prior proof and wire bridge sources in one isolated Blood workspace."""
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
 "genesis-wire-pruning-authority","kip21-smt-proof-stream/core","pow-validation",
]
engine=sys.argv[2];exe=str(Path(sys.argv[1]).resolve());assert engine in ("check","vm","native","privacy")
with tempfile.TemporaryDirectory(prefix="blood-archive-compact-wire-",dir=os.environ.get("TMPDIR") or HERE.parent.parent.parent) as d:
 dst=Path(d);tmp=dst/"tmp";tmp.mkdir();env=dict(os.environ,TMPDIR=str(tmp),BLOOD_OFFLINE="1",BLOOD_TOOLCHAIN_AUTO="0",BLOOD_NO_VERDICT_CACHE="1")
 members=[]
 for name in NAMES:
  sub=dst/name;sub.mkdir(parents=True);members.append(name)
  for p in sorted((HERE.parent/name).glob("*.blood")):
   if p.name.endswith("_tests.blood") or p.name in ("tests.blood","fixtures.blood","protoc_vectors.blood","vectors.blood","fixture_small.blood","fixture.blood"):continue
   if name=="peer-message-stream/stream" and p.name not in ("package.blood","envelope.blood"):continue
   shutil.copyfile(p,sub/p.name);assert p.read_bytes()==(sub/p.name).read_bytes()
 # Deduplicate only byte-identical copies, with manifest-only changes in staging.
 hp=NAMES[8]
 for name,files in [("tn10-header-bundle-context",{"header":hp,"hash":hp,"parse":hp,"work":"block-work","pow":"pow-validation","target":"pow-validation"}),
                    ("pow-validation",{"header":hp}),
                    ("pruning-proof-authentication",{"header":hp,"work":"block-work","target":"pow-validation","daa":"tn10-header-bundle-context","candidate":"tn10-header-bundle-context","check":"tn10-header-bundle-context","pow":"pow-validation"})]:
  ds=set()
  for stem,source in files.items():
   orig=dst/name/(stem+".blood");other=dst/source/(stem+".blood")
   assert orig.read_bytes()==other.read_bytes(),(orig,other)
   orig.unlink();ds.add(source)
  p=dst/name/"package.blood";s=p.read_text()
  names={"block-work":"kaspa_block_work",hp:"kaspa_header_parser","tn10-header-bundle-context":"kaspa_tn10_header_bundle_context","pow-validation":"kaspa_public_pow_validation"}
  p.write_text(s[:s.rfind("}")]+ " deps:["+ ",".join('Dep {name:"'+names[k]+'"}' for k in sorted(ds))+"]\n}\n")
 (dst/"peer-message-stream/stream/package.blood").write_text('Package {name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
 p=dst/"sequence-commit/package.blood";s=p.read_text();assert s.count('  toolchain: "0.0.22"\n')==1
 p.write_text(s.replace('  toolchain: "0.0.22"\n',''))
 sub=dst/"adapter";sub.mkdir();members.append("adapter")
 prior=HERE.parent/"scalable-pruning-proof-context"
 pins={"context.blood":"6cf53a389bfcdc191abd29260bd95497347b11d78da8689fa4b4a6063764158e","apply.blood":"73bcbf772d6981992e781701ee3002b29a70363d44100b987dc523f736919913","coloring.blood":"935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8"}
 for f,expected in pins.items():
  raw=(prior/f).read_bytes();assert hashlib.sha256(raw).hexdigest()==expected
  (sub/f).write_bytes(raw)
 if engine=="native":
  subprocess.run([sys.executable,str(prior/"materialize.py")],cwd=prior,check=True)
  shutil.copyfile(prior/"archive-source.bin",dst/"archive-source.bin")
 gate=HERE.parent/"current-mls-state-gate"
 receipt=__import__("json").load(open(HERE/"source-receipt.json"))
 for name,digest in receipt["dependency_pins"].items():
  assert hashlib.sha256((HERE.parent/name).read_bytes()).hexdigest()==digest,name
 for f in ("package.blood","mls_gate.blood","state_gate.blood"):
  shutil.copyfile(gate/f,sub/f)
 # Original historical source authority, sharing exact verified parser/work.
 prune=dst/"prune";prune.mkdir();members.append("prune")
 prior_auth=HERE.parent/"archive-pruning-finality-authority"
 for f in ("authority.blood","source.blood"):shutil.copyfile(prior_auth/f,prune/f)
 for f in ("header.blood","hash.blood","parse.blood"):assert (prior_auth/f).read_bytes()==(dst/hp/f).read_bytes()
 (prune/"package.blood").write_text('Package{name:"kaspa_archive_pruning_finality_authority",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_block_work"}]}\n')
 # Archive observer is the previously checked explicit 255-level clone;
 # unaltered current observer already staged from its full original module.
 observer=dst/"archive-observer";observer.mkdir();members.append("archive-observer")
 raw=(HERE.parent/"peer-pruning-wire-sync/core/wire.blood").read_bytes()
 assert hashlib.sha256(raw).hexdigest()=="59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc"
 src=raw.decode();end="pub fn proof_import_allowed(r:ProofReview)->bool{false}"
 prefix=src[:src.index(end)+len(end)]+"\n"
 start=src.index("// Snapshot stream of actual protobuf UTXO rows.")
 end="pub fn utxo_import_allowed(r:UtxoReview)->bool{false}"
 suffix=src[start:src.index(end)+len(end)]+"\n"
 (observer/"archive.blood").write_text(prefix.replace("namespace kaspa.pruningwire","namespace kaspa.archive_pruningwire").replace("LEVELS:u64=251","LEVELS:u64=255")+suffix)
 (observer/"package.blood").write_text('Package{name:"kaspa_archive_proof_wire_observers",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_pruning_utxo_import",caps:[.Fs]},Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_utxo_commitment"}]}\n')
 hist=dst/"wire-history";hist.mkdir();members.append("wire-history")
 h=HERE.parent/"archive-pruning-wire-history"
 for f in ("authority.blood","expected.blood"):shutil.copyfile(h/f,hist/f)
 pkg=(h/"package.blood").read_text().replace("caps:[]","caps:[.Fs]").replace("deps:[","deps:[Dep{name:\"kaspa_peer_pruning_wire_sync\",caps:[.Fs]},",1).replace('Dep{name:"kaspa_archive_proof_wire_observers"}','Dep{name:"kaspa_archive_proof_wire_observers",caps:[.Fs]}')
 (hist/"package.blood").write_text(pkg)
 utxo=dst/"wire-utxo";utxo.mkdir();members.append("wire-utxo")
 u=HERE.parent/"archive-pruning-wire-utxo-state"
 for f in ("snapshot.blood","expected.blood"):shutil.copyfile(u/f,utxo/f)
 pkg=(u/"package.blood").read_text().replace("caps:[]","caps:[.Fs]").replace('Dep{name:"kaspa_pruning_utxo_chunk"}','Dep{name:"kaspa_pruning_utxo_import",caps:[.Fs]}').replace('Dep{name:"kaspa_archive_pruning_wire_history"}','Dep{name:"kaspa_archive_pruning_wire_history",caps:[.Fs]}').replace('Dep{name:"kaspa_archive_proof_wire_observers"}','Dep{name:"kaspa_archive_proof_wire_observers",caps:[.Fs]}')
 (utxo/"package.blood").write_text(pkg)
 # Extend exact scalable package in staging; no previous source mutation.
 builder=HERE.parent/"archive-pruning-proof-descriptor-builder"/"builder.blood"
 assert hashlib.sha256(builder.read_bytes()).hexdigest()=="5ab1e7f84cf5f34153407b4e03c91e604e8dfd46eaad1ddec73fdc4851b5a218"
 shutil.copyfile(builder,sub/"builder.blood")
 for f in ("compact.blood","controls_tests.blood","expected_tests.blood"):shutil.copyfile(HERE/f,sub/f)
 p=sub/"package.blood";t=p.read_text()
 t=t.replace("deps:[",'deps:[Dep{name:"kaspa_archive_proof_wire_observers",caps:[.Fs]},Dep{name:"kaspa_archive_pruning_wire_history",caps:[.Fs]},Dep{name:"kaspa_archive_pruning_wire_utxo_state",caps:[.Fs]},Dep{name:"kaspa_archive_pruning_finality_authority"},',1)
 p.write_text(t)
 if engine=="native":
  subprocess.run([sys.executable,str(prior_auth/"materialize.py")],check=True)
  subprocess.run([sys.executable,str(h/"materialize.py")],check=True)
  v=(prior_auth/"native_full_tests.blood").read_text()
  assert hashlib.sha256(v.encode()).hexdigest()=="145b1d8f71a65a37e0692210cde8f077e9a202bb21a2d8bac00a0da8c36a0f08"
  v=v[v.index("fn full_chunk0"):v.index('test "native actual non-genesis pruning history"')].replace("fn full_source()","pub fn full_source()")
  (prune/"fixture_support.blood").write_text("namespace kaspa.archive_pruning\n"+v)
  v=(h/"native-fixture.blood.source").read_bytes()
  assert hashlib.sha256(v).hexdigest()=="abc3bb4c249d839bd1d7fcc7d524acfa9d488a3316352d874e0accfb211bd8e9"
  (sub/"history_fixture_tests.blood").write_text(v.decode().replace("namespace kaspa.archive_pruning_wire_history","namespace kaspa.scalable_proof"))
  v=(u/"utxo-fixture.blood.source").read_bytes()
  assert hashlib.sha256(v).hexdigest()=="0de1b92c9638255c8d14f6991268b85b09b3af6c15bef65284a7ecac83c18df0"
  (sub/"utxo_fixture_tests.blood").write_text(v.decode().replace("namespace kaspa.archive_pruning_wire_utxo","namespace kaspa.scalable_proof"))
  shutil.copyfile(HERE/"native_tests.blood",sub/"native_tests.blood")
 if engine=="privacy":
  rogue=dst/"untrusted-consumer";rogue.mkdir();members.append("untrusted-consumer")
  (rogue/"package.blood").write_text('Package {name:"untrusted_consumer", src:".", caps:[.Fs], deps:[Dep {name:"kaspa_scalable_pruning_proof_context",caps:[.Fs]}]}\n')
  attempts=[
   ("wire literal","namespace unrelated.forgery\npub fn fake(r:kaspa.scalable_proof.CompactProducedReport)->kaspa.scalable_proof.CompactWire{kaspa.scalable_proof.CompactWire{report:r,frames:[]}}\n","privacy_violation"),
   ("review literal","namespace unrelated.forgery\npub fn fake(r:kaspa.scalable_proof.CompactReviewReport)->kaspa.scalable_proof.CompactReview{kaspa.scalable_proof.CompactReview{report:r,headers:[],levels:[]}}\n","privacy_violation"),
   ("snapshot literal","namespace unrelated.forgery\npub fn fake(r:kaspa.scalable_proof.CompactSnapshotReport)->kaspa.scalable_proof.CompactSnapshotLink{kaspa.scalable_proof.CompactSnapshotLink{report:r}}\n","privacy_violation"),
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
 if engine!="check":subprocess.run([exe,"test","adapter","--engine",engine,"--timeout","600"],cwd=dst,env=env,check=True)

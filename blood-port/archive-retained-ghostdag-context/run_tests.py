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
 "genesis-wire-pruning-authority","kip21-smt-proof-stream/core","pow-validation",
 "tn10-window-history-bootstrap","ghostdag-bounded-archive",
]
engine=sys.argv[2];exe=str(Path(sys.argv[1]).resolve());assert engine in ("check","vm","native","privacy")
with tempfile.TemporaryDirectory(prefix="blood-retained-ghostdag-",dir=os.environ.get("TMPDIR") or HERE.parent.parent.parent) as d:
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
 for name,file,expect in [
  ("trusted-pruning-window-cover","cover.blood","71eca7d1d4ac8bb03862e23cf10476a9951d5a0a3bc1a984f196c8c7e4ef84cd"),
  ("archive-pruning-proof-descriptor-builder","builder.blood","5ab1e7f84cf5f34153407b4e03c91e604e8dfd46eaad1ddec73fdc4851b5a218"),
  ("archive-retained-header-context","retained.blood","9a3d42cfceac1b4371fc5546a4c554c7a77f852ecfc7ed327dd99bc8444e5936"),
  ("archive-observed-trusted-retained-context","observed.blood","176ecd2a35cca42f72def846a137e287757dbf2a3e304283336bfce71ce343c8"),
 ]:
  raw=(HERE.parent/name/file).read_bytes();assert hashlib.sha256(raw).hexdigest()==expect
  (sub/file).write_bytes(raw)
 # Reuse the exact known window math without its earlier 320-row graph wrapper.
 windows=HERE.parent/"archive-context-windows/windows.blood"
 assert hashlib.sha256(windows.read_bytes()).hexdigest()=="bc29bf134f276d3b8159060f1226a2eac67c590eab599ec7ea7dc1b0498414f7"
 shutil.copyfile(windows,sub/"windows.blood")
 if engine=="native":
  subprocess.run([sys.executable,str(prior/"materialize.py")],cwd=prior,check=True)
  shutil.copyfile(prior/"archive-source.bin",dst/"archive-source.bin")
  fixture=HERE.parent/"archive-observed-trusted-retained-context/observed_fixture.blood"
  assert hashlib.sha256(fixture.read_bytes()).hexdigest()=="d95a5b2240f46595e823e1132ee9ab31c72a03f151c6fa4e0e8b9056e48e9e27"
  shutil.copyfile(fixture,sub/"actual-trusted-wire.blood")
 for p in HERE.glob("*.blood"):
  if engine in ("vm","privacy") and p.name in ("native_full_tests.blood","native_fixture.blood"):print("VM omits native-scale real archive comparison and snapshot",flush=True);continue
  shutil.copyfile(p,sub/p.name)
 if engine=="privacy":
  rogue=dst/"untrusted-consumer";rogue.mkdir();members.append("untrusted-consumer")
  (rogue/"package.blood").write_text('Package {name:"untrusted_consumer", src:".", caps:[.Fs], deps:[Dep {name:"kaspa_scalable_pruning_proof_context",caps:[.Fs]}]}\n')
  attempts=[
   ('literal','namespace unrelated.forgery\npub fn fake(r:kaspa.scalable_proof.GdReport)->kaspa.scalable_proof.GdReview{kaspa.scalable_proof.GdReview{report:r}}\n','privacy_violation'),
   ('internal graph','namespace unrelated.forgery\npub fn fake(_r:kaspa.scalable_proof.GdReview,a:[u8],b:[u8])->Option<Vec<u8>>{kaspa.scalable_proof.plus_checked(a,b)}\n','unbound_name: kaspa.scalable_proof'),
   ('report write','namespace unrelated.forgery\npub fn fake(mut w:kaspa.scalable_proof.GdReview,r:kaspa.scalable_proof.GdReport){w.report=r}\n','sealed_field_write: report'),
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

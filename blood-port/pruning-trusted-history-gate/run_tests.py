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
]
engine=sys.argv[2];exe=str(Path(sys.argv[1]).resolve());assert engine in ("check","vm","native","privacy")
with tempfile.TemporaryDirectory(prefix="blood-pruning-history-",dir=os.environ.get("TMPDIR") or HERE.parent.parent.parent) as d:
 dst=Path(d);tmp=dst/"tmp";tmp.mkdir();env=dict(os.environ,TMPDIR=str(tmp),BLOOD_OFFLINE="1",BLOOD_TOOLCHAIN_AUTO="0",BLOOD_NO_VERDICT_CACHE="1")
 members=[]
 for name in NAMES:
  sub=dst/name;sub.mkdir(parents=True);members.append(name)
  for p in sorted((HERE.parent/name).glob("*.blood")):
   if p.name.endswith("_tests.blood") or p.name in ("tests.blood","fixtures.blood","protoc_vectors.blood"):continue
   shutil.copyfile(p,sub/p.name);assert p.read_bytes()==(sub/p.name).read_bytes()
 # Deduplicate only byte-identical copies, with manifest-only changes in staging.
 hp=NAMES[8]
 for name,files in [("tn10-header-bundle-context",{"header":hp,"hash":hp,"parse":hp,"work":"block-work"})]:
  ds=set()
  for stem,source in files.items():
   orig=dst/name/(stem+".blood");other=dst/source/(stem+".blood")
   assert orig.read_bytes()==other.read_bytes(),(orig,other)
   orig.unlink();ds.add(source)
  p=dst/name/"package.blood";s=p.read_text()
  names={"block-work":"kaspa_block_work",hp:"kaspa_header_parser","tn10-header-bundle-context":"kaspa_tn10_header_bundle_context"}
  p.write_text(s[:s.rfind("}")]+ " deps:["+ ",".join('Dep {name:"'+names[k]+'"}' for k in sorted(ds))+"]\n}\n")
 p=dst/"sequence-commit/package.blood";s=p.read_text();assert s.count('  toolchain: "0.0.22"\n')==1
 p.write_text(s.replace('  toolchain: "0.0.22"\n',''))
 sub=dst/"adapter";sub.mkdir();members.append("adapter")
 for p in HERE.glob("*.blood"):
  if engine in ("vm","privacy") and p.name=="native_full_tests.blood":print("VM omits native-only full current capture",flush=True);continue
  shutil.copyfile(p,sub/p.name)
 if engine=="privacy":
  rogue=dst/"untrusted-consumer";rogue.mkdir();members.append("untrusted-consumer")
  (rogue/"package.blood").write_text('Package {name:"untrusted_consumer", src:".", caps:[], deps:[Dep {name:"kaspa_pruning_trusted_history_gate"}]}\n')
  attempts=[
   ('raw parse','namespace unrelated.forgery\npub fn bypass(x:kaspa.pruning_history.Raw)->Result<kaspa.header.Header,kaspa.pruning_history.Error>{kaspa.pruning_history.raw_header(.PinnedTn10,x)}\n','unbound_name: kaspa.pruning_history.raw_header'),
   ('private genesis fields','namespace unrelated.forgery\npub fn bypass()->kaspa.pruning_history.GenesisState{kaspa.pruning_history.GenesisState{point:[],root:[],header:[],pin:[]}}\n','privacy_violation'),
   ('private shape helper','namespace unrelated.forgery\npub fn bypass(x:kaspa.pruning_history.Request)->Result<kaspa.pruning_history.ProofShape,kaspa.pruning_history.Error>{kaspa.pruning_history.proof_shape(x,[],[],0u8)}\n','unbound_name: kaspa.pruning_history.proof_shape'),
   ('private segment fields','namespace unrelated.forgery\npub fn bypass(mut s:kaspa.pruning_history.Segment){s.complete=true}\n','sealed_field_write: complete'),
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

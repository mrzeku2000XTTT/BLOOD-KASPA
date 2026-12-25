"""Stage unchanged sibling package sources in an offline declared workspace."""
from pathlib import Path
import hashlib,os,shutil,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
NAMES=[
 "utxo-state","utxo-commitment","block-work","sequence-commit",
 "peer-block-body-transport/body","peer-block-body-transport/deps/transaction-codec",
 "peer-block-body-transport/deps/merkle","peer-block-body-transport/deps/peer-header/transport",
 "peer-block-body-transport/deps/peer-header/deps/header-parser",
 "coinbase-context-validation","genesis-bootstrap","genesis-to-first-child","pow-validation","ghostdag-bounded-archive",
]
exe=str(Path(sys.argv[1]).resolve())
engine=sys.argv[2] if len(sys.argv)>2 else "vm"
assert engine in ("vm","native","check","privacy")
with tempfile.TemporaryDirectory(prefix="blood-genesis-prefix-",dir=os.environ.get("TMPDIR") or HERE.parent.parent.parent) as name:
    dest=Path(name)
    tmp=dest/"tmp";tmp.mkdir()
    env=dict(os.environ,TMPDIR=str(tmp),BLOOD_PKG_CACHE=str(dest/"pkg-cache"),BLOOD_OFFLINE="1",BLOOD_TOOLCHAIN_AUTO="0",BLOOD_NO_VERDICT_CACHE="1")
    members=[]
    for dirname in NAMES:
        target=dest/dirname;target.mkdir(parents=True);members.append(dirname)
        for file in sorted((HERE.parent/dirname).glob("*.blood")):
            if file.name.endswith("_tests.blood") or file.name in ("tests.blood","fixtures.blood","protoc_vectors.blood"):continue
            shutil.copyfile(file,target/file.name)
            assert (target/file.name).read_bytes()==file.read_bytes()
            print(dirname+"/"+file.name+" sha256="+hashlib.sha256(file.read_bytes()).hexdigest(),flush=True)
    # The sequence-commit source manifest's toolchain is root-only. Move
    # that setting to the newly declared workspace, no source-code changes.
    staged_manifest=dest/"sequence-commit"/"package.blood"
    original=staged_manifest.read_text()
    assert original.count('  toolchain: "0.0.22"\n')==1
    staged_manifest.write_text(original.replace('  toolchain: "0.0.22"\n',''))
    print("staged sequence-commit manifest toolchain relocated to root; source bytes unchanged",flush=True)
    # Context-validation contains byte-identical reward source. Share it
    # instead of staging duplicate namespaces from coinbase-reward.
    gp=dest/"genesis-bootstrap"/"package.blood"
    gp.write_text(gp.read_text().replace('kaspa_coinbase_reward','kaspa_coinbase_context_validation'))
    print("staged genesis-bootstrap manifest uses shared coinbase-context package; sources unchanged",flush=True)
    for f in ("coinbase.blood","params.blood","genesis.blood","subsidies.blood"):
        assert (HERE.parent/"coinbase-reward"/f).read_bytes()==(HERE.parent/"coinbase-context-validation"/f).read_bytes()
    # Pow standalone package carries the exact same header source as
    # header-parser. Share that definition, not a duplicate namespace.
    pow_h=dest/"pow-validation"/"header.blood"
    assert pow_h.read_bytes()==(dest/"peer-block-body-transport"/"deps"/"peer-header"/"deps"/"header-parser"/"header.blood").read_bytes()
    pow_h.unlink()
    pow_m=dest/"pow-validation"/"package.blood"
    pm=pow_m.read_text()
    assert 'caps: []' in pm
    pow_m.write_text(pm.replace('caps: []','caps: []\n    deps: [Dep {name:"kaspa_header_parser"}]'))
    print("staged pow manifest shares byte-identical header definition; sources unchanged",flush=True)
    adapter=dest/"adapter";adapter.mkdir();members.append("adapter")
    for file in HERE.glob("*.blood"):
        if not file.is_file():continue
        if engine in ("vm","privacy") and file.name=="native_full_tests.blood":
            print("VM excludes only 212-header monolithic replay: separate proof and sampled arithmetic tests plus an extended prefix state test",flush=True)
            continue
        shutil.copyfile(file,adapter/file.name)
    if engine=="privacy":
        rogue=dest/"untrusted-consumer";rogue.mkdir();members.append("untrusted-consumer")
        (rogue/"package.blood").write_text('Package {name:"untrusted_history", src:".", caps:[], deps:[Dep {name:"kaspa_genesis_coinbase_archive_extended"},Dep {name:"kaspa_genesis_bootstrap"}]}\n')
        attempts=[('oracle', 'namespace untrusted.history\npub fn inject_oracle(s:kaspa.genesis_bootstrap.Bootstrap,a:Vec<kaspa.genesis_coinbase_archive.SourceBlock>)->Result<kaspa.genesis_coinbase_archive.Prefix,kaspa.genesis_coinbase_archive.Error>{\n    kaspa.genesis_coinbase_archive.replay_internal(s,a,[],false)\n}\n', 'unbound_name: kaspa.genesis_coinbase_archive.replay_internal'), ('fixture', 'namespace untrusted.history\npub fn forge_digest()->kaspa.genesis_coinbase_archive.ProofFixture{\n    kaspa.genesis_coinbase_archive.ProofFixture{digest:[],target_pass:true}\n}\n', 'privacy_violation: priv struct literal')]
    (dest/"workspace.blood").write_text("Workspace { members: ["+",".join('"'+p+'"' for p in members)+"] , toolchain: \"0.0.22\" }\n")
    if engine=="privacy":
        for kind,code,witness in attempts:
            (rogue/"forgery.blood").write_text(code)
            r=subprocess.run([exe,"check"],cwd=dest,env=env,capture_output=True,text=True)
            out=r.stdout+r.stderr;print(out)
            assert r.returncode!=0 and witness in out,(kind,out)
        print("verified",len(attempts),"external privacy refusals")
        sys.exit(0)
    subprocess.run([exe,"check"],cwd=dest,env=env,check=True)
    subprocess.run([exe,"lint","adapter"],cwd=dest,env=env,check=True)
    if engine!="check":
        subprocess.run([exe,"test","adapter","--engine",engine,"--timeout","180"],cwd=dest,env=env,check=True)

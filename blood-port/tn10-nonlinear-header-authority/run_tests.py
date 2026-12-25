"""Stage unchanged sibling package sources in an offline declared workspace."""
from pathlib import Path
import hashlib,os,shutil,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
NAMES=[
 "utxo-state","utxo-commitment","block-work","sequence-commit",
 "peer-block-body-transport/body","peer-block-body-transport/deps/transaction-codec",
 "peer-block-body-transport/deps/merkle","peer-block-body-transport/deps/peer-header/transport",
 "peer-block-body-transport/deps/peer-header/deps/header-parser",
 "coinbase-context-validation","genesis-bootstrap","genesis-to-first-child","pow-validation","ghostdag-bounded-archive","archive-context-windows","tn10-header-bundle-context","full-window-history-authority","archive-header-context","consensus-params-activation","transaction-validation","consensus-profile-context",
]
exe=str(Path(sys.argv[1]).resolve())
engine=sys.argv[2] if len(sys.argv)>2 else "vm"
assert engine in ("vm","native","check","privacy")
if engine=="native":subprocess.run([sys.executable,str(HERE/"materialize.py")],cwd=HERE,check=True)
with tempfile.TemporaryDirectory(prefix="blood-nonlinear-",dir=os.environ.get("TMPDIR") or HERE.parent.parent.parent) as name:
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
    # Reuse the same canonical header, PoW and work code; eliminate only
    # byte-identical copies in the temporarily staged TN10 bundle package.
    hp=dest/"peer-block-body-transport/deps/peer-header/deps/header-parser"
    for stem,canonical in [("header",hp),("hash",hp),("parse",hp),("pow",dest/"pow-validation"),("target",dest/"pow-validation"),("work",dest/"block-work")]:
        candidate=dest/"tn10-header-bundle-context"/(stem+".blood")
        assert candidate.read_bytes()==(canonical/(stem+".blood")).read_bytes()
        candidate.unlink()
    manifest=dest/"tn10-header-bundle-context/package.blood";t=manifest.read_text()
    manifest.write_text(t[:t.rfind("}")]+ ' deps:[Dep {name:"kaspa_header_parser"},Dep {name:"kaspa_public_pow_validation"},Dep {name:"kaspa_block_work"}]\n}\n')
    # Share exact byte-identical standalone code across the additional
    # profile-authority dependencies. Only workspace copies are adjusted.
    ac=dest/"archive-header-context"
    for stem,canonical in [("coloring",dest/"ghostdag-bounded-archive"),("hash",hp),("header",hp),("parse",hp),("isolation",dest/"tn10-header-bundle-context"),("pow",dest/"pow-validation"),("target",dest/"pow-validation"),("windows",dest/"archive-context-windows"),("work",dest/"block-work")]:
        candidate=ac/(stem+".blood")
        assert candidate.read_bytes()==(canonical/(stem+".blood")).read_bytes()
        candidate.unlink()
    am=ac/"package.blood";t=am.read_text()
    am.write_text(t[:t.rfind("}")]+ ' deps:[Dep {name:"kaspa_ghostdag_bounded_archive"},Dep {name:"kaspa_header_parser"},Dep {name:"kaspa_public_pow_validation"},Dep {name:"kaspa_block_work"},Dep {name:"kaspa_archive_context_windows"},Dep {name:"kaspa_tn10_header_bundle_context"}]\n}\n')
    # Exact consensus table source duplicates. Keep shared implementation.
    cp=dest/"consensus-params-activation"
    for n in ("params.blood","genesis.blood"):
        assert (cp/n).read_bytes()==(dest/"coinbase-context-validation"/n).read_bytes()
        (cp/n).unlink()
    # Instead of a source-empty package, resolve the existing profile
    # dependency directly to the exact same shared parameters.
    members.remove("consensus-params-activation")
    pm=dest/"consensus-profile-context"/"package.blood"
    pm.write_text(pm.read_text().replace("kaspa_consensus_params_activation","kaspa_coinbase_context_validation"))
    adapter=dest/"adapter";adapter.mkdir();members.append("adapter")
    for file in HERE.glob("*.blood"):
        if not file.is_file():continue
        if engine in ("vm","privacy") and file.name in ("native_full_tests.blood","native_fixture_tests.blood"):
            print("VM omits explicitly native-scale fixture if present",flush=True)
            continue
        shutil.copyfile(file,adapter/file.name)
    if engine=="privacy":
        # This deliberately invalid consumer exists only in temporary test
        # workspace; the production package never exports these issuers.
        rogue=dest/"untrusted-consumer";rogue.mkdir();members.append("untrusted-consumer")
        (rogue/"package.blood").write_text('Package {name:"untrusted_consumer", src:".", caps:[], deps:[Dep {name:"kaspa_tn10_nonlinear_header_authority"},Dep {name:"kaspa_genesis_bootstrap"},Dep {name:"kaspa_full_window_history_authority"}]}\n')
        forgery=rogue/"forgery.blood"
        attempts=[
            ("authority", """namespace unrelated.nonlin_consumer
pub fn fabricate(mut a:kaspa.nonlinear_header.Authority){
    a.scope=kaspa.nonlinear_header.Scope.Tn10PinnedService
}
"""),
            ("token", """namespace unrelated.nonlin_consumer
pub fn fabricate(e:kaspa.nonlinear_header.Evidence)->kaspa.nonlinear_header.CurrentHeaderContext{
    kaspa.nonlinear_header.CurrentHeaderContext{e:e.clone(),context_pin:[],source_pin:[],root_proof_pin:[]}
}
"""),
            ("build", """namespace unrelated.nonlin_consumer
pub fn expose(g:kaspa.genesis_bootstrap.Bootstrap,p:kaspa.full_window_authority.FullWindowProof){
    let ignored=kaspa.nonlinear_header.build(.Tn10PinnedService,g,p,[],[],0,.None)
}
"""),
            ("same_namespace", """namespace kaspa.nonlinear_header
pub fn impersonate(e:Evidence)->CurrentHeaderContext{
    CurrentHeaderContext{e:e.clone(),context_pin:[],source_pin:[],root_proof_pin:[]}
}
""")]
    (dest/"workspace.blood").write_text("Workspace { members: ["+",".join('"'+p+'"' for p in members)+"] , toolchain: \"0.0.22\" }\n")
    if engine=="privacy":
        for kind,code in attempts:
            forgery.write_text(code)
            r=subprocess.run([exe,"check"],cwd=dest,env=env,capture_output=True,text=True)
            out=r.stdout+r.stderr;print(out)
            assert r.returncode!=0,"private authority unexpectedly forgeable"
            if kind=="build":assert "unbound_name: kaspa.nonlinear_header.build" in out
            elif kind=="authority":assert "sealed_field_write: scope" in out
            else:assert "privacy_violation: priv struct literal" in out
        print("verified all four external nonlinear authority forgery attempts refused")
        sys.exit(0)
    subprocess.run([exe,"check"],cwd=dest,env=env,check=True)
    subprocess.run([exe,"lint","adapter"],cwd=dest,env=env,check=True)
    if engine!="check":
        subprocess.run([exe,"test","adapter","--engine",engine,"--timeout","180"],cwd=dest,env=env,check=True)

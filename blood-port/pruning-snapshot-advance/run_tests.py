"""Run this adapter against byte-identical previous package source copies.

Blood .Path dependencies require a common declared workspace. This harness
assembles one in TMPDIR (dedicated workspace scratch recommended) without
altering any source packages. It never retrieves network dependencies.
"""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

def main():
    exe = str(Path(sys.argv[1]).resolve())
    engine = sys.argv[2] if len(sys.argv) > 2 else "vm"
    if engine not in ("vm", "native"):
        raise SystemExit("Expected vm or native")
    here = Path(__file__).resolve().parent
    names = ["pruning-snapshot-evidence","block-state-commitment","committed-utxo-replay","block-validation","block-body-validation","contextual-header-validation","reachability","selected-parent-order","core-workspace/pow","core-workspace/body","accepted-tx-state","storage-revision-replay","storage-journal","journal-state-replay","storage-mass","transaction-validation","pruning-trusted-staging","pruning-point-ibd-coordinator","pruning-trusted-data-transport","pruning-proof-comparison","pruning-utxo-stream-state","pruning-utxo-import","storage-codec","storage-value","utxo-state","utxo-persistence","utxo-commitment","peer-ibd-session/session","peer-ibd-session/deps/block-transport/body","peer-ibd-session/deps/block-transport/deps/transaction-codec","peer-ibd-session/deps/block-transport/deps/merkle","peer-ibd-session/deps/block-transport/deps/peer-header/transport","peer-ibd-session/deps/block-transport/deps/peer-header/deps/header-parser","peer-message-stream/stream","peer-message-stream/deps/peer-handshake","peer-message-stream/deps/p2p-codec","peer-message-stream/deps/grpc-record"]
    with tempfile.TemporaryDirectory(prefix="blood-pruning-snapshot-advance-", dir=os.environ.get("TMPDIR") or here.parent.parent.parent) as folder:
        dest = Path(folder)
        child_tmp = dest / "tmp"
        child_tmp.mkdir(parents=True)
        env = dict(os.environ, TMPDIR=str(child_tmp), BLOOD_PKG_CACHE=str(dest / "pkg-cache"), BLOOD_OFFLINE="1", BLOOD_TOOLCHAIN_AUTO="0")
        paths = []
        for name in names:
            p = dest / name
            p.mkdir(parents=True)
            paths.append(name)
            source = here.parent / name
            for file in sorted(source.glob("*.blood")):
                if file.name.endswith("_tests.blood") or file.name == "protoc_fixtures.blood":
                    continue
                if name in ("pruning-snapshot-evidence","block-state-commitment","committed-utxo-replay","pruning-trusted-staging","pruning-point-ibd-coordinator","pruning-trusted-data-transport","accepted-tx-state") and file.name in ("tests.blood","fixtures.blood"):
                    continue
                if name=="pruning-proof-comparison" and file.name in ("pow.blood","target.blood"):
                    assert file.read_bytes() == (here.parent/"core-workspace/pow"/file.name).read_bytes()
                    continue
                if name=="pruning-proof-comparison" and file.name=="header.blood":
                    assert file.read_bytes() == (here.parent/"peer-ibd-session/deps/block-transport/deps/peer-header/deps/header-parser/header.blood").read_bytes()
                    continue
                shutil.copyfile(file,p / file.name)
                assert (p / file.name).read_bytes() == file.read_bytes()
                print(name + "/" + file.name + " sha256=" + hashlib.sha256(file.read_bytes()).hexdigest(),flush=True)
        # Peer IBD has exact source snapshots of the earlier body/header
        # decoder. Use that one declared dependency family for both IBD and
        # the pruning importer: no duplicated namespaces or altered sources.
        ibd=here.parent/"peer-ibd-session/deps/block-transport"
        original=here.parent/"peer-block-body-transport"
        for file in sorted(ibd.rglob("*.blood")):
            assert file.read_bytes() == (original/file.relative_to(ibd)).read_bytes()
        # One exact canonical header definition, same bytes in both prior
        # modules. Amend only the temporary standalone proof manifest.
        manifest=dest/"pruning-proof-comparison"/"package.blood"
        content=manifest.read_text()
        assert "caps: []" in content
        manifest.write_text(content.replace("caps: []","caps: []\n    deps: [Dep {name:\"kaspa_header_parser\"}]"))
        for f in ("tx.blood","blake2.blood","blake3.blood"):
            assert (here.parent/"core-workspace/txcodec"/f).read_bytes() == (here.parent/"peer-block-body-transport/deps/transaction-codec"/f).read_bytes()
        for f in ("header.blood","hash.blood","parse.blood"):
            assert (here.parent/"core-workspace/header"/f).read_bytes() == (here.parent/"peer-block-body-transport/deps/peer-header/deps/header-parser"/f).read_bytes()
        for f in ("tree.blood","branch.blood"):
            assert (here.parent/"core-workspace/merkle"/f).read_bytes() == (here.parent/"peer-block-body-transport/deps/merkle"/f).read_bytes()
        for name in ("core-workspace/body","block-body-validation"):
            m=dest/name/"package.blood"
            m.write_text(m.read_text().replace("kaspa_txcodec","blood_kaspa_tx_hash_lab"))
        for name,line in (("contextual-header-validation","test_deps:"),("reachability","toolchain:")):
            m=dest/name/"package.blood"
            m.write_text("\n".join(x for x in m.read_text().splitlines() if line not in x)+"\n")
        adapter = dest / "adapter"
        adapter.mkdir()
        for file in sorted(here.glob("*.blood")):
            shutil.copyfile(file,adapter / file.name)
        paths.append("adapter")
        (dest / "workspace.blood").write_text("Workspace { members: [" + ",".join(f'"{p}"' for p in paths) + "] }\n")
        subprocess.run([exe,"check"],cwd=dest,env=env,check=True)
        test = [exe,"test","adapter","--engine",engine,"--timeout","120"]
        if engine == "vm":
            test += ["-k","pure"]
        else:
            test += ["--show-output"]
        subprocess.run(test,cwd=dest,env=env,check=True)
        subprocess.run([exe,"lint","adapter"],cwd=dest,env=env,check=True)

if __name__ == "__main__":
    main()

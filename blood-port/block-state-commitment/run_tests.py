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
    names = ["committed-utxo-replay","block-validation","block-body-validation","contextual-header-validation","reachability","selected-parent-order","core-workspace/pow","core-workspace/body","utxo-state","utxo-commitment","accepted-tx-state","storage-codec","storage-value","utxo-persistence","storage-revision-replay","storage-journal","journal-state-replay","storage-mass","transaction-validation","peer-block-body-transport/body","peer-block-body-transport/deps/transaction-codec","peer-block-body-transport/deps/merkle","peer-block-body-transport/deps/peer-header/transport","peer-block-body-transport/deps/peer-header/deps/header-parser"]
    with tempfile.TemporaryDirectory(prefix="blood-block-state-", dir=os.environ.get("TMPDIR") or here.parent.parent.parent) as folder:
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
                if file.name.endswith("_tests.blood") or file.name == "protoc_vectors.blood":
                    continue
                shutil.copyfile(file,p / file.name)
                assert (p / file.name).read_bytes() == file.read_bytes()
                print(name + "/" + file.name + " sha256=" + hashlib.sha256(file.read_bytes()).hexdigest(),flush=True)
        # Byte-identical prior canonical tx sources appear under two package
        # names; use one implementation, not duplicate namespace definitions.
        for f in ("tx.blood","blake2.blood","blake3.blood"):
            assert (here.parent/"core-workspace/txcodec"/f).read_bytes() == (here.parent/"peer-block-body-transport/deps/transaction-codec"/f).read_bytes()
        for f in ("header.blood","hash.blood","parse.blood"):
            assert (here.parent/"core-workspace/header"/f).read_bytes() == (here.parent/"peer-block-body-transport/deps/peer-header/deps/header-parser"/f).read_bytes()
        for f in ("tree.blood","branch.blood"):
            assert (here.parent/"core-workspace/merkle"/f).read_bytes() == (here.parent/"peer-block-body-transport/deps/merkle"/f).read_bytes()
        # Temporary manifest-only adaptations, analogous to prior isolation
        # workspace harnesses. Do not touch any original package.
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

"""Independent projection digest check and staged Blood test runner.

The staged workspace copies the existing header-parser sources unchanged so
Blood can see one workspace member. It does not fork the hash implementation.
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HEADER = HERE.parent / "header-parser"
POINT_LOCK = "c40a62c0421c0824c37df28727144316a15b563adf5b716ce6828c56f7e55de5"
PARENT_LOCK = "e6e444b9e79842a9448b0004c42749503bf2f1e91fdd8a86ef52edf6a6793f99"

def q(n):
    return int(n).to_bytes(8, "little")

def work_bytes(header):
    text = header["blueWork"] or ""
    if len(text) % 2 == 1:
        text = "0" + text
    return bytes.fromhex(text).lstrip(b"\x00")

def digest_of(header):
    levels = header["parents"]
    raw = int(header["version"]).to_bytes(2, "little") + q(len(levels))
    for level in levels:
        hashes = level["parentHashes"]
        raw += q(len(hashes)) + b"".join(bytes.fromhex(item) for item in hashes)
    for key in ("hashMerkleRoot", "acceptedIdMerkleRoot", "utxoCommitment"):
        raw += bytes.fromhex(header[key])
    raw += q(header["timestamp"]) + int(header["bits"]).to_bytes(4, "little")
    raw += q(header["nonce"]) + q(header["daaScore"]) + q(header["blueScore"])
    work = work_bytes(header)
    raw += q(len(work)) + work + bytes.fromhex(header["pruningPoint"])
    return hashlib.blake2b(raw, key=b"BlockHash", digest_size=32).hexdigest()

def encode(header, claimed):
    levels = header["parents"]
    parts = ["KHPV1", "claimed=" + claimed, "version=" + str(int(header["version"])), "levels=" + str(len(levels))]
    for level in levels:
        hashes = level["parentHashes"]
        parts.append("L=" + str(len(hashes)) + ":" + ",".join(hashes))
    parts.extend([
        "merkle=" + header["hashMerkleRoot"],
        "accepted=" + header["acceptedIdMerkleRoot"],
        "utxo=" + header["utxoCommitment"],
        "timestamp=" + str(int(header["timestamp"])),
        "bits=" + str(int(header["bits"])),
        "nonce=" + str(int(header["nonce"])),
        "daa=" + str(int(header["daaScore"])),
        "blue=" + str(int(header["blueScore"])),
        "work=" + work_bytes(header).hex(),
        "pruning=" + header["pruningPoint"],
    ])
    return "|".join(parts) + "|"

def load(name):
    return json.loads((HERE / "fixtures" / name).read_bytes())

def prove():
    point = load("point.json")
    parent = load("parent.json")
    control = load("control-tip.json")
    corpus = load("corpus-header.json")
    tests = (HERE / "tests.blood").read_bytes()
    assert b"\r" not in tests
    cases = {
        "point": point,
        "parent": parent,
        "control": control,
        "corpus": corpus,
    }
    for name, body in cases.items():
        claimed = body["verboseData"]["hash"]
        got = digest_of(body["header"])
        document = encode(body["header"], claimed)
        marker = ('fn ' + name + '_doc()->str{"' + document + '"}').encode()
        assert marker in tests, name
        if name == "point":
            assert got == POINT_LOCK and got != claimed
        elif name == "parent":
            assert got == PARENT_LOCK and got != claimed
        else:
            assert got == claimed
        assert got.encode() in tests
        print("PASS", name, "levels", len(body["header"]["parents"]), "digest", got)
    assert b"parents_inferred==false" in tests
    assert b"current_adoption_allowed" in tests
    print("PASS embedded projection documents and digest locks")

def blood_executable():
    chosen = os.environ.get("BLOOD_EXE", "").strip()
    if chosen:
        return chosen
    found = shutil.which("blood")
    if not found:
        raise SystemExit("blood executable not found; set BLOOD_EXE or put blood on PATH")
    return found

def stage(engine):
    exe = blood_executable()
    with tempfile.TemporaryDirectory(prefix="khpv-") as name:
        dest = Path(name)
        parser = dest / "header-parser"
        parser.mkdir()
        for filename in ("package.blood", "header.blood", "hash.blood", "parse.blood"):
            source = HEADER / filename
            target = parser / filename
            shutil.copyfile(source, target)
            assert target.read_bytes() == source.read_bytes()
            print("PASS header-parser", filename, hashlib.sha256(source.read_bytes()).hexdigest())
        adapter = dest / "adapter"
        adapter.mkdir()
        for source in sorted(HERE.glob("*.blood")):
            shutil.copyfile(source, adapter / source.name)
        (dest / "workspace.blood").write_bytes(
            b'Workspace { members: ["header-parser", "adapter"], toolchain: "0.0.22" }\n'
        )
        env = dict(os.environ)
        env["BLOOD_TOOLCHAIN_AUTO"] = "0"
        env["BLOOD_OFFLINE"] = "1"
        env["BLOOD_NO_VERDICT_CACHE"] = "1"
        subprocess.run([exe, "check"], cwd=dest, env=env, check=True)
        lint = subprocess.run([exe, "lint", "adapter"], cwd=dest, env=env, check=True, capture_output=True)
        lint_text = lint.stdout.decode("utf-8", "replace") + lint.stderr.decode("utf-8", "replace")
        print(lint_text.strip())
        if "lint findings" in lint_text and "0 lint findings" not in lint_text:
            raise SystemExit("lint findings")
        command = [exe, "test", "adapter", "--engine", engine, "--timeout", "180"]
        if engine == "native":
            command.append("--release")
        subprocess.run(command, cwd=dest, env=env, check=True)
        print("PASS blood", engine)

def main():
    prove()
    if "--engine" in sys.argv:
        engine = sys.argv[sys.argv.index("--engine") + 1]
        if engine not in ("vm", "native"):
            raise SystemExit("engine must be vm or native")
        stage(engine)
    print("PASS verify")

if __name__ == "__main__":
    main()

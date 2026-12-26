"""Independent evidence checklist and staged Blood runner.

Header digests use the standard library BLAKE2b, not the Blood package.
Proof, SMT, and authority fields in the negative tests are shape witnesses.
They are not a pruning proof. This file does not contact a network.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADER = HERE.parent / "header-parser"
POINT_ID = "640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5"
PARENT_ID = "1d2aa58b52950f8e2acdeff85bb70abf9deadd8781d67d53bf9cb4b8408ccbe3"
POINT_LOCK = "c40a62c0421c0824c37df28727144316a15b563adf5b716ce6828c56f7e55de5"
PARENT_LOCK = "e6e444b9e79842a9448b0004c42749503bf2f1e91fdd8a86ef52edf6a6793f99"
CONTROL_ID = "395c91a24e3c8257fc0486093d3e79df60ccb7d52d61857723fc24791b140687"
PROOF = "22" * 32
SMT = "33" * 32
OTHER = "44" * 32
TN10 = "kaspa-testnet-10"
ARCHIVE = "kaspa-custom450-archive"

def q(n):
    return int(n).to_bytes(8, "little")

def work_bytes(text):
    if len(text) % 2 == 1:
        text = "0" + text
    return bytes.fromhex(text).lstrip(b"\x00")

def preimage_of(header):
    levels = header["parents"]
    raw = int(header["version"]).to_bytes(2, "little") + q(len(levels))
    for level in levels:
        hashes = level["parentHashes"]
        raw += q(len(hashes)) + b"".join(bytes.fromhex(item) for item in hashes)
    for key in ("hashMerkleRoot", "acceptedIdMerkleRoot", "utxoCommitment"):
        raw += bytes.fromhex(header[key])
    raw += q(header["timestamp"]) + int(header["bits"]).to_bytes(4, "little")
    raw += q(header["nonce"]) + q(header["daaScore"]) + q(header["blueScore"])
    work = work_bytes(header["blueWork"])
    raw += q(len(work)) + work + bytes.fromhex(header["pruningPoint"])
    return raw

def digest_of(header):
    return hashlib.blake2b(preimage_of(header), key=b"BlockHash", digest_size=32).hexdigest()

def load_record(name):
    return json.loads((HERE / "fixtures" / name).read_text(encoding="utf-8"))

def direct_count(header):
    return len(header["parents"][0]["parentHashes"])

def evidence(header, claimed, profile, links, proof, smt, network, authority):
    return (
        "KPEV1|claimed=%s|profile=%s|links=%s|proof=%s|smt=%s|network=%s|authority=%s|header=%s|"
        % (claimed, profile, links, proof, smt, network, authority, preimage_of(header).hex())
    )

def blood_executable():
    chosen = os.environ.get("BLOOD_EXE", "").strip()
    if chosen:
        return chosen
    found = shutil.which("blood")
    if not found:
        raise SystemExit("blood executable not found; set BLOOD_EXE or put blood on PATH")
    return found

def emit_tests():
    point = load_record("point.json")
    parent = load_record("parent.json")
    control = load_record("control.json")
    docs = {
        "point_doc": evidence(point["header"], POINT_ID, "tn10", direct_count(point["header"]), PROOF, SMT, TN10, SMT),
        "parent_doc": evidence(parent["header"], PARENT_ID, "tn10", direct_count(parent["header"]), PROOF, SMT, TN10, SMT),
        "point_recomputed_doc": evidence(point["header"], POINT_LOCK, "tn10", direct_count(point["header"]), "-", "-", TN10, "-"),
        "control_incomplete_doc": evidence(control["header"], CONTROL_ID, "tn10", direct_count(control["header"]), "-", SMT, TN10, SMT),
        "control_links_doc": evidence(control["header"], CONTROL_ID, "tn10", 1, PROOF, SMT, TN10, SMT),
        "control_commitment_doc": evidence(control["header"], CONTROL_ID, "tn10", direct_count(control["header"]), PROOF, SMT, TN10, OTHER),
        "control_archive_doc": evidence(control["header"], CONTROL_ID, "archive", direct_count(control["header"]), PROOF, SMT, ARCHIVE, SMT),
        "control_present_doc": evidence(control["header"], CONTROL_ID, "tn10", direct_count(control["header"]), PROOF, SMT, TN10, SMT),
        "control_profile_doc": evidence(control["header"], CONTROL_ID, "tn10", direct_count(control["header"]), PROOF, SMT, ARCHIVE, SMT),
        "archive_partial_doc": evidence(control["header"], CONTROL_ID, "archive", direct_count(control["header"]), "-", SMT, ARCHIVE, SMT),
        "control_wrong_claim_doc": evidence(control["header"], POINT_ID, "tn10", direct_count(control["header"]), PROOF, SMT, TN10, SMT),
        "odd_header_doc": "KPEV1|claimed=%s|profile=tn10|links=1|proof=-|smt=-|network=%s|authority=-|header=0|" % (CONTROL_ID, TN10),
        "short_header_doc": "KPEV1|claimed=%s|profile=tn10|links=1|proof=-|smt=-|network=%s|authority=-|header=00|" % (CONTROL_ID, TN10),
        "upper_doc": "KPEV1|claimed=%s|profile=tn10|links=1|proof=-|smt=-|network=%s|authority=-|header=00|" % (CONTROL_ID.upper(), TN10),
    }
    lines = ["namespace kaspa.pruning_evidence_readiness", ""]
    lines.append("fn eq(a:[u8],b:[u8])->bool{if a.len()!=b.len(){return false};for i in 0..a.len(){if a[i]!=b[i]{return false}};true}")
    lines.append("fn unhex(s:str)->Vec<u8>{let out:Vec<u8>=[];let n=s.len()/2;for i in 0..n{let a=s.byte(2*i);let c=s.byte(2*i+1);let h=if a>=48&&a<=57{a-48}else{a-87};let l=if c>=48&&c<=57{c-48}else{c-87};out.push(h*16+l)};move out}")
    lines.append("")
    for name, doc in docs.items():
        if any(ch in doc for ch in "\"\\\n"):
            raise SystemExit("unsafe document " + name)
        lines.append("fn %s()->str{\"%s\"}" % (name, doc))
        lines.append("")
    def flags(extra):
        return "\n".join([
            "    assert report.parents_inferred==false",
            "    assert report.higher_levels_added==0",
            "    assert report.current_import_allowed==false",
            "    assert report.archive_is_current==false",
            "    assert !current_adoption_allowed()",
        ] + extra)
    cases = [
        ("point capture", "point_doc()", ".HeaderMismatch", "assert eq(report.recomputed,unhex(\"%s\"))" % POINT_LOCK, "assert report.direct_parents==3", ".HeaderNotEvidence"),
        ("parent capture", "parent_doc()", ".HeaderMismatch", "assert eq(report.recomputed,unhex(\"%s\"))" % PARENT_LOCK, "assert report.direct_parents==3", ".HeaderNotEvidence"),
        ("point recomputed still incomplete", "point_recomputed_doc()", ".Incomplete", "assert eq(report.recomputed,unhex(\"%s\"))" % POINT_LOCK, "assert report.direct_parents==3", ".IncompleteEvidence"),
        ("control missing proof", "control_incomplete_doc()", ".Incomplete", "assert eq(report.recomputed,unhex(\"%s\"))" % CONTROL_ID, "assert report.direct_parents==2", ".IncompleteEvidence"),
        ("control link mismatch", "control_links_doc()", ".LinkMismatch", "assert eq(report.recomputed,unhex(\"%s\"))" % CONTROL_ID, "assert report.direct_parents==2", ".HeaderNotEvidence"),
        ("control commitment mismatch", "control_commitment_doc()", ".CommitmentMismatch", "assert eq(report.recomputed,unhex(\"%s\"))" % CONTROL_ID, "assert report.direct_parents==2", ".HeaderNotEvidence"),
        ("archive stays separate", "control_archive_doc()", ".ArchiveSeparate", "assert eq(report.recomputed,unhex(\"%s\"))" % CONTROL_ID, "assert report.direct_parents==2", ".ArchiveScope"),
        ("fields present still refuse import", "control_present_doc()", ".FieldsPresent", "assert eq(report.recomputed,unhex(\"%s\"))" % CONTROL_ID, "assert report.direct_parents==2", ".MissingCurrentPredecessorAuthority"),
        ("profile network mismatch", "control_profile_doc()", ".InvalidProfile", "assert eq(report.recomputed,unhex(\"%s\"))" % CONTROL_ID, "assert report.direct_parents==2", ".HeaderNotEvidence"),
        ("archive partial", "archive_partial_doc()", ".Incomplete", "assert report.recomputed.len()==32", "assert report.direct_parents==2", ".IncompleteEvidence"),
        ("wrong claim on full header", "control_wrong_claim_doc()", ".HeaderMismatch", "assert eq(report.recomputed,unhex(\"%s\"))" % CONTROL_ID, "assert report.direct_parents==2", ".HeaderNotEvidence"),
        ("odd header", "odd_header_doc()", ".InvalidHex", "assert report.recomputed.len()==0", "assert report.direct_parents==0", ".HeaderNotEvidence"),
        ("short header", "short_header_doc()", ".RejectedByHeaderCore", "assert report.recomputed.len()==0", "assert report.direct_parents==0", ".HeaderNotEvidence"),
        ("uppercase claim", "upper_doc()", ".InvalidHex", "assert report.recomputed.len()==0", "assert report.direct_parents==0", ".HeaderNotEvidence"),
    ]
    for title, call, kind, digest_assert, direct_assert, import_error in cases:
        lines.append("test \"%s\" {" % title)
        lines.append("    let report=review(%s)" % call)
        lines.append("    assert report.kind is %s" % kind)
        lines.append("    " + digest_assert)
        lines.append("    " + direct_assert)
        lines.append(flags([]))
        lines.append("    let step=request_current_import(%s)" % call)
        lines.append("    assert step is .Err(%s)" % import_error)
        lines.append("}")
        lines.append("")
    lines.append("test \"empty document\" {let report=review(\"\");assert report.kind is .Malformed;assert report.current_import_allowed==false;assert !current_adoption_allowed()}")
    lines.append("test \"missing pipe\" {let report=review(\"KPEV1\");assert report.kind is .Truncated;assert report.recomputed.len()==0;assert !current_adoption_allowed()}")
    lines.append("test \"field boundary\" {let report=review(\"KPEV1" + ("|" * 9) + "\");assert report.kind is .Malformed;assert !current_adoption_allowed()}")
    lines.append("test \"excessive delimiters\" {let report=review(\"KPEV1" + ("|" * 10) + "\");assert report.kind is .Bounds;assert report.recomputed.len()==0;assert !current_adoption_allowed()}")
    text = ("\n".join(lines) + "\n").encode("ascii")
    (HERE / "tests.blood").write_bytes(text)
    print("emitted", text.count(b"\ntest \""), "tests", len(text), "bytes")

def prove():
    point = load_record("point.json")
    parent = load_record("parent.json")
    control = load_record("control.json")
    assert digest_of(point["header"]) == POINT_LOCK
    assert digest_of(parent["header"]) == PARENT_LOCK
    assert digest_of(control["header"]) == CONTROL_ID
    assert direct_count(point["header"]) == 3
    assert direct_count(parent["header"]) == 3
    assert direct_count(control["header"]) == 2
    assert len(control["header"]["parents"]) == 61
    tests = (HERE / "tests.blood").read_bytes()
    for name, header, claimed in (
        ("point_doc", point["header"], POINT_ID),
        ("parent_doc", parent["header"], PARENT_ID),
        ("control_present_doc", control["header"], CONTROL_ID),
    ):
        raw = preimage_of(header)
        marker = ("fn %s()->str{\"" % name).encode("ascii")
        assert marker in tests
        assert raw.hex().encode("ascii") in tests
        assert claimed.encode("ascii") in tests
        print("PASS", name, "preimage", len(raw), "digest", digest_of(header))
    assert b"current_adoption_allowed" in tests
    assert b"MissingCurrentPredecessorAuthority" in tests
    assert b"ArchiveScope" in tests
    print("PASS independent preimage locks")

def stage(engine):
    exe = blood_executable()
    with tempfile.TemporaryDirectory(prefix="kpev-") as name:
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
    if "--emit" in sys.argv:
        emit_tests()
    prove()
    if "--engine" in sys.argv:
        engine = sys.argv[sys.argv.index("--engine") + 1]
        if engine not in ("vm", "native"):
            raise SystemExit("engine must be vm or native")
        stage(engine)
    print("PASS verify")

if __name__ == "__main__":
    main()

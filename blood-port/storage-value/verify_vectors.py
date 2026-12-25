"""Create independent synthetic bincode fixtures and run the compiled codec.

Reference: Kaspa v2.3.0 UtxoEntry Serialize + frozen source fixtures. Python
standard library pack, not Blood output or a live Rust process. The bounded
malformed-input policy is tested separately in value_tests.blood.
Usage: python3 verify_vectors.py /absolute/path/to/blood [vm|native]
"""
from pathlib import Path
import random
import shutil
import struct
import subprocess
import sys
import tempfile

def lit(data):
    return "[" + ",".join(map(str, data)) + "]"

def main():
    exe = str(Path(sys.argv[1]).resolve())
    engine = sys.argv[2] if len(sys.argv) > 2 else "vm"
    if engine not in ("vm", "native"):
        raise SystemExit("Expected vm or native.")
    source = Path(__file__).resolve().parent
    rng = random.Random(230_007)
    sizes = [0, 1, 2, 6, 31, 32, 33, 75, 127, 128, 255, 256, 257, 511, 512, 1024]
    lines = ["namespace kaspa.utxovalue"]
    for n in range(48):
        mode = n % 3
        legacy = mode == 0
        some = mode == 2
        amount = rng.getrandbits(64)
        score = rng.getrandbits(64)
        version = rng.getrandbits(16)
        script = rng.randbytes(sizes[n // 3])
        cid = rng.randbytes(32) if some else b""
        coinbase = bool(n % 2)
        wire = struct.pack("<QHQ", amount, version, len(script))
        wire += script + struct.pack("<QB", score, coinbase)
        if not legacy:
            wire += (b"\x01" + cid) if some else b"\x00"
        cov = ".Some(" + lit(cid) + ")" if some else ".None"
        boolean = lambda val: "true" if val else "false"
        lines.extend([
            f'test "independent storage value {n}" {{',
            f"    let e = Entry {{ amount: {amount}, version: {version}, script: {lit(script)}, block_daa_score: {score}, is_coinbase: {boolean(coinbase)}, covenant_id: {cov} }}",
            f"    let expected: Vec<u8> = {lit(wire)}",
            f"    let .Some(encoded) = encode_entry(e,{boolean(legacy)}) else {{ assert false; return }}",
            "    assert encoded == expected",
            f"    let .Some(d) = decode_entry(expected,{boolean(legacy)}) else {{ assert false; return }}",
            f"    assert d.legacy == {boolean(legacy)}",
            "    assert d.entry.amount == e.amount",
            "    assert d.entry.version == e.version",
            "    assert d.entry.script == e.script",
            "    assert d.entry.block_daa_score == e.block_daa_score",
            "    assert d.entry.is_coinbase == e.is_coinbase",
            "    assert d.entry.covenant_id == e.covenant_id",
            "}"
        ])
    with tempfile.TemporaryDirectory(prefix="blood-utxo-value-") as folder:
        dest = Path(folder)
        for name in ("package.blood", "value.blood"):
            shutil.copyfile(source / name, dest / name)
        (dest / "oracle_tests.blood").write_text("\n".join(lines) + "\n")
        subprocess.run([exe, "test", "--engine", engine, "--timeout", "90"], cwd=dest, check=True)
    print("48 deterministic independent fixtures; 16 legacy, 16 current None, 16 current Some.")

if __name__ == "__main__":
    main()

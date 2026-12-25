"""Independent fixture byte generation, not Kaspa RocksDB or consensus validation."""
from pathlib import Path
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

def literal(data):
    return "[" + ",".join(map(str, data)) + "]"

def row(key, value):
    return f"Row {{ key: {literal(key)}, value: {literal(value)} }}"

def main():
    binary = str(Path(sys.argv[1]).resolve())
    engine = sys.argv[2] if len(sys.argv) > 2 else "vm"
    if engine not in ("vm", "native"):
        raise SystemExit("Expected vm or native")
    rng = random.Random(230_010)
    local = Path(__file__).resolve().parent
    lines = ["namespace kaspa.persist"]
    for trial in range(24):
        tx_id = rng.randbytes(32)
        index = (0, 255, 256, 4294967295)[trial % 4]
        suffix = index.to_bytes(4, "little").rstrip(b"\0") or b"\0"
        utxo_key = b"\x1b" + tx_id + suffix
        script = rng.randbytes(trial)
        cid = rng.randbytes(32) if trial % 2 else b""
        utxo_value = struct.pack("<QHQ", rng.getrandbits(64), rng.getrandbits(16), len(script))
        utxo_value += script + struct.pack("<QB", rng.getrandbits(64), trial % 2)
        utxo_value += b"\x01" + cid if cid else b"\x00"
        # Only physical key shape/value widths; the virtual-state row is an
        # opaque fixture sentinel, not a complete Kaspa VirtualState value.
        chain_index = rng.getrandbits(64)
        chain_hash = rng.randbytes(32)
        rows = [
            (utxo_key, utxo_value),
            (b"\x14"+chain_index.to_bytes(8,"little"), chain_hash),
            (b"\x15"+chain_hash, struct.pack("<Q",chain_index)),
            (b"\x16", struct.pack("<Q",chain_index)),
            (b"\x1c\x01", rng.randbytes(1+trial)),
        ]
        epoch = rng.getrandbits(64)
        data = struct.pack("<8sBQI", b"KBP10DB!", 1, epoch, len(rows))
        for key,value in sorted(rows):
            data += struct.pack("<HI",len(key),len(value)) + key + value
        data += struct.pack("<I",zlib.crc32(data))
        rng.shuffle(rows)
        lines += [f'test "independent snapshot bytes {trial}" {{',
                  f"    let rows = [{','.join(row(k,v) for k,v in rows)}]",
                  f"    let .Ok(image) = canonical(rows,{epoch}) else {{ assert false; return }}",
                  f"    let oracle: Vec<u8> = {literal(data)}",
                  "    assert encode(image) == oracle",
                  "    let .Ok(parsed) = decode(oracle) else { assert false; return }",
                  f"    assert revision(parsed) == {epoch}",
                  "    assert count(parsed) == 5",
                  "    assert encode(parsed) == oracle",
                  "}"]
    with tempfile.TemporaryDirectory(prefix="blood-snapshot-oracle-") as folder:
        dest = Path(folder)
        for name in ("package.blood", "codec.blood"):
            shutil.copyfile(local / name, dest / name)
        (dest / "oracle_tests.blood").write_text("\n".join(lines) + "\n")
        subprocess.run([binary, "test", "--engine", engine, "--timeout", "90"], cwd=dest, check=True)
    print("24 deterministic independent whole-image byte fixtures: struct.pack, zlib.crc32, sorted binary keys.")

if __name__ == "__main__":
    main()
